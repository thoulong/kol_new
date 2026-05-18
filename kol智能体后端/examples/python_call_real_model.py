import json
import os
from urllib import request


BASE_URL = "http://127.0.0.1:8000"


def post_json(path: str, payload: dict) -> dict:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = request.Request(
        BASE_URL + path,
        data=body,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    with request.urlopen(req, timeout=120) as response:
        return json.loads(response.read().decode("utf-8"))


def main() -> None:
    provider = os.getenv("KOL_PROVIDER", "deepseek")
    api_key = os.getenv("DEEPSEEK_API_KEY") if provider == "deepseek" else os.getenv("DOUBAO_API_KEY")
    if not api_key:
        raise SystemExit("请先设置 DEEPSEEK_API_KEY 或 DOUBAO_API_KEY 环境变量")

    model_config = {
        "provider": provider,
        "api_key": api_key,
    }

    if provider == "doubao":
        model_config["model"] = os.getenv("DOUBAO_MODEL", "doubao-seed-1-6-250615")

    storyboard = post_json(
        "/api/workflows/storyboard",
        {
            "video_script": "很多新手拍视频不知道手放哪。今天教你三个万能手势。学会了吗？",
            "model_config": model_config,
        },
    )
    print("storyboard:")
    print(json.dumps(storyboard, ensure_ascii=False, indent=2))

    voice_tags = post_json(
        "/api/workflows/voice-tags",
        {
            "script_with_dialogue": "分镜1：人物走进咖啡店，面带微笑，充满期待\n口播文案：今天天气真好，今天太适合出去玩了！",
            "model_config": model_config,
        },
    )
    print("voice tags:")
    print(json.dumps(voice_tags, ensure_ascii=False, indent=2))


if __name__ == "__main__":
    main()
