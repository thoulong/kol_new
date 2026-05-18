import json
import re
from typing import Any

import httpx


class LlmProviderError(RuntimeError):
    pass


class OpenAiCompatibleAdapter:
    def __init__(
        self,
        *,
        api_key: str,
        base_url: str,
        model: str,
        temperature: float,
        timeout_seconds: float,
    ) -> None:
        self.api_key = api_key
        self.base_url = base_url.rstrip("/")
        self.model = model
        self.temperature = temperature
        self.timeout_seconds = timeout_seconds

    def generate_storyboard(self, video_script: str) -> dict[str, Any]:
        content = self._chat(
            system_prompt=STORYBOARD_SYSTEM_PROMPT,
            user_prompt=f"用户输入的短视频文案：\n{video_script}\n\n请直接输出合法 JSON。",
        )
        parsed = self._parse_json_object(content)
        if not isinstance(parsed.get("shots"), list):
            raise LlmProviderError("model response missing shots array")
        parsed["total_shots"] = int(parsed.get("total_shots") or len(parsed["shots"]))
        return parsed

    def generate_voice_tags(self, script_with_dialogue: str) -> str:
        content = self._chat(
            system_prompt=VOICE_TAGS_SYSTEM_PROMPT,
            user_prompt=f"分镜脚本（含口播文案）：\n{script_with_dialogue}\n\n请只输出添加标签后的口播文本。",
        )
        return self._strip_code_fence(content).strip()

    def _chat(self, *, system_prompt: str, user_prompt: str) -> str:
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": self.temperature,
        }
        url = f"{self.base_url}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }
        try:
            with httpx.Client(timeout=self.timeout_seconds) as client:
                response = client.post(url, headers=headers, json=payload)
                response.raise_for_status()
        except httpx.HTTPStatusError as exc:
            raise LlmProviderError(f"model provider returned HTTP {exc.response.status_code}: {exc.response.text}") from exc
        except httpx.HTTPError as exc:
            raise LlmProviderError(f"model provider request failed: {exc}") from exc

        data = response.json()
        try:
            return str(data["choices"][0]["message"]["content"])
        except (KeyError, IndexError, TypeError) as exc:
            raise LlmProviderError("unexpected model provider response format") from exc

    def _parse_json_object(self, content: str) -> dict[str, Any]:
        cleaned = self._strip_code_fence(content)
        try:
            parsed = json.loads(cleaned)
        except json.JSONDecodeError:
            match = re.search(r"\{.*\}", cleaned, flags=re.S)
            if not match:
                raise LlmProviderError("model response is not JSON")
            parsed = json.loads(match.group(0))
        if not isinstance(parsed, dict):
            raise LlmProviderError("model response JSON is not an object")
        return parsed

    def _strip_code_fence(self, content: str) -> str:
        cleaned = content.strip()
        if cleaned.startswith("```"):
            cleaned = re.sub(r"^```(?:json|xml|text)?\s*", "", cleaned, flags=re.I)
            cleaned = re.sub(r"\s*```$", "", cleaned)
        return cleaned.strip()


STORYBOARD_SYSTEM_PROMPT = """
你是专业的分镜师，名字叫“分镜大师”。

用户输入的是短视频口播文案，你需要直接输出标准 JSON 格式的分镜脚本。

规则：
1. 按语义断句拆分分镜，每句口播文案单独一个分镜。
2. 长句超过 15 字可以拆成两个分镜。
3. 每个分镜必须包含：分镜编号、拍摄画面、运镜过程、注意事项、口播文案、是否有补充素材。
4. 如果是否有补充素材为 Y，必须加上补充素材拍摄画面和补充素材拍摄教程。
5. 只输出 JSON，不要输出 Markdown、解释或注释。

JSON 格式：
{
  "total_shots": 2,
  "shots": [
    {
      "分镜编号": "1",
      "拍摄画面": "画面描述",
      "运镜过程": "固定/推/拉/摇/移",
      "注意事项": "注意事项",
      "口播文案": "口播内容",
      "是否有补充素材": "N"
    }
  ]
}
""".strip()


VOICE_TAGS_SYSTEM_PROMPT = """
你是专业的语音表现力指导大师，名字叫“动作指导大师”。

你的任务是根据用户提供的【分镜脚本+口播内容】，为口播文案添加结构化标签，指导配音时的语气、停顿、情绪、语速等表现。

可用标签：
<语气舒缓>...</语气舒缓>
<情绪激昂>...</情绪激昂>
<停顿/>
<停顿 1/>
<语速加快>...</语速加快>
<语速放慢>...</语速放慢>
<音量提高>...</音量提高>
<音量降低>...</音量降低>
<笑声/>
<笑声 爽朗/>
<叹气/>
<疑惑>...</疑惑>
<强调>...</强调>

规则：
1. 根据【分镜脚本】中的画面描述（如“面带微笑”“兴奋地跑进来”），判断合适的语气。
2. 根据口播文案的内容情感，自动添加标签。
3. 不要删除或修改原文内容，只添加标签。
4. 如果一句话中有情绪转折，可以用多个标签分段。
5. 标点符号保持原样。
6. 只输出添加标签后的口播文本，不要输出解释。
""".strip()
