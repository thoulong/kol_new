import asyncio
import json
import os
import time
from urllib import request


BASE_URL = "http://127.0.0.1:8000"


def post_json(path: str, payload: dict) -> int:
    body = json.dumps(payload, ensure_ascii=False).encode("utf-8")
    req = request.Request(
        BASE_URL + path,
        data=body,
        headers={"Content-Type": "application/json", "Accept": "application/json"},
        method="POST",
    )
    with request.urlopen(req, timeout=30) as response:
        response.read()
        return response.status


async def main() -> None:
    api_key = os.getenv("DEEPSEEK_API_KEY")
    if not api_key:
        raise SystemExit("请先设置 DEEPSEEK_API_KEY 环境变量")

    total_requests = 200
    payload = {
        "video_script": "很多新手拍视频不知道手放哪。今天教你三个万能手势。学会了吗？",
        "model_config": {"provider": "deepseek", "api_key": api_key, "model": os.getenv("DEEPSEEK_MODEL", "deepseek-chat")},
    }
    started = time.perf_counter()

    tasks = [
        asyncio.to_thread(post_json, "/api/workflows/storyboard", payload)
        for _ in range(total_requests)
    ]
    statuses = await asyncio.gather(*tasks)

    elapsed = time.perf_counter() - started
    ok_count = sum(1 for status in statuses if status == 200)
    print(f"requests={total_requests}")
    print(f"ok={ok_count}")
    print(f"elapsed_seconds={elapsed:.2f}")
    print(f"requests_per_second={total_requests / elapsed:.2f}")


if __name__ == "__main__":
    asyncio.run(main())
