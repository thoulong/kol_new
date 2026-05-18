import argparse
import json
import os
import subprocess
import tempfile
from pathlib import Path
from typing import Any
from urllib.parse import urlparse

import httpx
import imageio_ffmpeg


DEFAULT_ASR_BASE_URL = "https://api.openai.com/v1"
DEFAULT_ASR_MODEL = "whisper-1"
DEFAULT_LLM_BASE_URLS = {
    "deepseek": "https://api.deepseek.com",
    "doubao": "https://ark.cn-beijing.volces.com/api/v3",
}
DEFAULT_LLM_MODELS = {
    "deepseek": "deepseek-chat",
    "doubao": "doubao-seed-1-6-250615",
}


def main() -> None:
    parser = argparse.ArgumentParser(description="Step 1: video to transcript. Step 2: transcript to copywriting.")
    parser.add_argument("video", help="本地视频路径或可直接下载的视频 URL")
    parser.add_argument("--asr-api-key", default=os.getenv("ASR_API_KEY", ""), help="ASR API Key，也可用 ASR_API_KEY 环境变量")
    parser.add_argument("--asr-base-url", default=os.getenv("ASR_BASE_URL", DEFAULT_ASR_BASE_URL), help="ASR OpenAI-compatible base URL")
    parser.add_argument("--asr-model", default=os.getenv("ASR_MODEL", DEFAULT_ASR_MODEL), help="ASR 模型名")
    parser.add_argument("--language", default=os.getenv("ASR_LANGUAGE", "zh"), help="语音语言，默认 zh")
    parser.add_argument("--llm-provider", choices=["deepseek", "doubao"], default=os.getenv("KOL_PROVIDER", "deepseek"), help="文案整理模型供应商")
    parser.add_argument("--llm-api-key", default="", help="LLM API Key；默认读取 DEEPSEEK_API_KEY 或 DOUBAO_API_KEY")
    parser.add_argument("--llm-base-url", default=os.getenv("LLM_BASE_URL", ""), help="LLM OpenAI-compatible base URL")
    parser.add_argument("--llm-model", default=os.getenv("LLM_MODEL", ""), help="LLM 模型名")
    parser.add_argument("--style", default="短视频口播文案", help="文案风格，例如：短视频口播文案、种草文案、教学文案")
    parser.add_argument("--output", default="", help="可选输出 JSON 文件")
    args = parser.parse_args()

    if not args.asr_api_key:
        raise SystemExit("请通过 --api-key 或 ASR_API_KEY 环境变量提供真实 ASR API Key")

    llm_api_key = resolve_llm_api_key(args.llm_provider, args.llm_api_key)
    if not llm_api_key:
        raise SystemExit("请通过 --llm-api-key、DEEPSEEK_API_KEY 或 DOUBAO_API_KEY 提供真实 LLM API Key")

    with tempfile.TemporaryDirectory(prefix="video_to_copy_") as temp_dir:
        video_path = prepare_video(args.video, Path(temp_dir))
        audio_path = Path(temp_dir) / "audio.mp3"
        extract_audio(video_path, audio_path)
        transcript = transcribe_audio(
            audio_path=audio_path,
            api_key=args.asr_api_key,
            base_url=args.asr_base_url,
            model=args.asr_model,
            language=args.language,
        )
        copy_text = rewrite_transcript_to_copy(
            transcript=transcript,
            provider=args.llm_provider,
            api_key=llm_api_key,
            base_url=args.llm_base_url or DEFAULT_LLM_BASE_URLS[args.llm_provider],
            model=args.llm_model or DEFAULT_LLM_MODELS[args.llm_provider],
            style=args.style,
        )

    result = {
        "source": args.video,
        "asr_model": args.asr_model,
        "llm_provider": args.llm_provider,
        "llm_model": args.llm_model or DEFAULT_LLM_MODELS[args.llm_provider],
        "language": args.language,
        "transcript": transcript,
        "copy_text": copy_text,
    }
    output = json.dumps(result, ensure_ascii=False, indent=2)
    print(output)
    if args.output:
        Path(args.output).write_text(output + "\n", encoding="utf-8")


def prepare_video(video: str, temp_dir: Path) -> Path:
    parsed = urlparse(video)
    if parsed.scheme in {"http", "https"}:
        target = temp_dir / "input_video"
        with httpx.stream("GET", video, follow_redirects=True, timeout=60) as response:
            response.raise_for_status()
            with target.open("wb") as file:
                for chunk in response.iter_bytes():
                    file.write(chunk)
        return target

    path = Path(video)
    if not path.exists():
        raise FileNotFoundError(f"视频文件不存在：{video}")
    return path


def extract_audio(video_path: Path, audio_path: Path) -> None:
    ffmpeg = imageio_ffmpeg.get_ffmpeg_exe()
    command = [
        ffmpeg,
        "-y",
        "-i",
        str(video_path),
        "-vn",
        "-ac",
        "1",
        "-ar",
        "16000",
        "-b:a",
        "64k",
        str(audio_path),
    ]
    result = subprocess.run(command, capture_output=True, text=True)
    if result.returncode != 0:
        raise RuntimeError(f"音频提取失败：{result.stderr[-1000:]}")


def transcribe_audio(audio_path: Path, api_key: str, base_url: str, model: str, language: str) -> str:
    url = base_url.rstrip("/") + "/audio/transcriptions"
    headers = {"Authorization": f"Bearer {api_key}"}
    data: dict[str, Any] = {
        "model": model,
        "language": language,
        "response_format": "json",
    }
    with audio_path.open("rb") as file:
        files = {"file": (audio_path.name, file, "audio/mpeg")}
        response = httpx.post(url, headers=headers, data=data, files=files, timeout=300)

    try:
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        raise RuntimeError(f"ASR 接口调用失败 HTTP {response.status_code}: {response.text}") from exc

    payload = response.json()
    text = payload.get("text")
    if not isinstance(text, str) or not text.strip():
        raise RuntimeError(f"ASR 返回中没有 text 字段：{payload}")
    return text.strip()


def resolve_llm_api_key(provider: str, explicit_key: str) -> str:
    if explicit_key:
        return explicit_key
    if provider == "deepseek":
        return os.getenv("DEEPSEEK_API_KEY", "")
    if provider == "doubao":
        return os.getenv("DOUBAO_API_KEY", "")
    return ""


def rewrite_transcript_to_copy(
    *,
    transcript: str,
    provider: str,
    api_key: str,
    base_url: str,
    model: str,
    style: str,
) -> str:
    url = base_url.rstrip("/") + "/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "temperature": 0.4,
        "messages": [
            {
                "role": "system",
                "content": (
                    "你是专业短视频文案整理师。用户会给你一段视频 ASR 逐字稿。"
                    "你要保留原意，去掉口头禅、重复词和识别噪声，整理成自然、清晰、适合发布的中文文案。"
                    "不要添加不存在的信息，不要输出解释，只输出最终文案。"
                ),
            },
            {
                "role": "user",
                "content": f"目标风格：{style}\n\n视频逐字稿：\n{transcript}",
            },
        ],
    }
    response = httpx.post(url, headers=headers, json=payload, timeout=120)
    try:
        response.raise_for_status()
    except httpx.HTTPStatusError as exc:
        raise RuntimeError(f"LLM 文案整理失败 HTTP {response.status_code}: {response.text}") from exc

    data = response.json()
    try:
        return str(data["choices"][0]["message"]["content"]).strip()
    except (KeyError, IndexError, TypeError) as exc:
        raise RuntimeError(f"LLM 返回格式异常：{data}") from exc


if __name__ == "__main__":
    main()
