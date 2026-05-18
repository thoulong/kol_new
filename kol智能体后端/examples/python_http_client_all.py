import json
import os
from typing import Any
from urllib import request


BASE_URL = os.getenv("KOL_API_BASE_URL", "http://127.0.0.1:8000")


def get_json(path: str) -> Any:
    req = request.Request(
        BASE_URL + path,
        headers={"Accept": "application/json"},
        method="GET",
    )
    with request.urlopen(req, timeout=60) as response:
        return json.loads(response.read().decode("utf-8"))


def post_json(path: str, payload: dict[str, Any]) -> Any:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = request.Request(
        BASE_URL + path,
        data=body,
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json",
        },
        method="POST",
    )
    with request.urlopen(req, timeout=120) as response:
        return json.loads(response.read().decode("utf-8"))


def print_response(title: str, data: Any) -> None:
    print(f"\n===== {title} =====")
    print(json.dumps(data, ensure_ascii=False, indent=2))


def build_model_config() -> dict[str, Any]:
    provider = os.getenv("KOL_PROVIDER", "deepseek")
    model_config: dict[str, Any] = {"provider": provider}

    if provider == "deepseek":
        api_key = os.getenv("DEEPSEEK_API_KEY")
        if api_key:
            model_config["api_key"] = api_key
        model_config["model"] = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")
    elif provider == "doubao":
        api_key = os.getenv("DOUBAO_API_KEY")
        if api_key:
            model_config["api_key"] = api_key
        model_config["model"] = os.getenv("DOUBAO_MODEL", "doubao-seed-1-6-250615")

    return model_config


def main() -> None:
    video_script = os.getenv(
        "KOL_VIDEO_SCRIPT",
        "很多新手拍视频不知道手放哪。今天教你三个万能手势。学会了吗？",
    )
    script_with_dialogue = os.getenv(
        "KOL_SCRIPT_WITH_DIALOGUE",
        "分镜1：人物走进咖啡店，面带微笑，充满期待\n口播文案：今天天气真好，今天太适合出去玩了！",
    )
    model_config = build_model_config()

    print_response("GET /health", get_json("/health"))
    print_response("GET /api/models", get_json("/api/models"))

    storyboard_payload = {
        "video_script": video_script,
        "model_config": model_config,
    }
    storyboard = post_json("/api/workflows/storyboard", storyboard_payload)
    print_response("POST /api/workflows/storyboard", storyboard)

    voice_tags_payload = {
        "script_with_dialogue": script_with_dialogue,
        "model_config": model_config,
    }
    voice_tags = post_json("/api/workflows/voice-tags", voice_tags_payload)
    print_response("POST /api/workflows/voice-tags", voice_tags)


if __name__ == "__main__":
    main()
