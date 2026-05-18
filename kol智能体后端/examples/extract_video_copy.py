import argparse
import json
import re
from html import unescape
from html.parser import HTMLParser
from typing import Any
from urllib.parse import urlparse

import httpx


DEFAULT_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/125.0.0.0 Safari/537.36"
    ),
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
    "Accept-Language": "zh-CN,zh;q=0.9,en;q=0.8",
}


class MetadataParser(HTMLParser):
    def __init__(self) -> None:
        super().__init__()
        self.title = ""
        self.meta: dict[str, str] = {}
        self._in_title = False
        self._title_parts: list[str] = []

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        attr_map = {name.lower(): value or "" for name, value in attrs}
        if tag.lower() == "title":
            self._in_title = True
        if tag.lower() != "meta":
            return

        key = attr_map.get("property") or attr_map.get("name")
        content = attr_map.get("content")
        if key and content:
            self.meta[key.lower()] = clean_text(content)

    def handle_endtag(self, tag: str) -> None:
        if tag.lower() == "title":
            self._in_title = False
            self.title = clean_text("".join(self._title_parts))

    def handle_data(self, data: str) -> None:
        if self._in_title:
            self._title_parts.append(data)


def main() -> None:
    parser = argparse.ArgumentParser(description="Extract public copywriting from Douyin/Xiaohongshu video links.")
    parser.add_argument("url", help="抖音或小红书视频链接")
    parser.add_argument("--cookie", default="", help="可选 Cookie，仅用于访问你自己能打开的页面；不会保存")
    parser.add_argument("--output", default="", help="可选 JSON 输出文件路径")
    args = parser.parse_args()

    result = extract_video_copy(args.url, cookie=args.cookie)
    output = json.dumps(result, ensure_ascii=False, indent=2)
    print(output)
    if args.output:
        with open(args.output, "w", encoding="utf-8") as file:
            file.write(output + "\n")


def extract_video_copy(url: str, cookie: str = "") -> dict[str, Any]:
    headers = dict(DEFAULT_HEADERS)
    if cookie:
        headers["Cookie"] = cookie

    with httpx.Client(headers=headers, follow_redirects=True, timeout=20) as client:
        response = client.get(url)
        response.raise_for_status()

    final_url = str(response.url)
    html = response.text
    platform = detect_platform(final_url)

    parser = MetadataParser()
    parser.feed(html)

    fields = extract_common_fields(parser)
    platform_fields = extract_platform_fields(platform, html)
    fields.update({key: value for key, value in platform_fields.items() if value})

    copy_text = first_non_empty(
        fields.get("description"),
        fields.get("title"),
        fields.get("og_title"),
        fields.get("page_title"),
    )
    hashtags = extract_hashtags(" ".join(str(value) for value in fields.values() if isinstance(value, str)))

    return {
        "platform": platform,
        "input_url": url,
        "final_url": final_url,
        "copy_text": copy_text,
        "title": first_non_empty(fields.get("title"), fields.get("og_title"), fields.get("page_title")),
        "description": fields.get("description", ""),
        "author": fields.get("author", ""),
        "hashtags": hashtags,
        "raw_fields": fields,
        "notice": build_notice(copy_text, html),
    }


def detect_platform(url: str) -> str:
    host = urlparse(url).netloc.lower()
    if "douyin" in host:
        return "douyin"
    if "xiaohongshu" in host or "xhslink" in host:
        return "xiaohongshu"
    return "unknown"


def extract_common_fields(parser: MetadataParser) -> dict[str, str]:
    meta = parser.meta
    return {
        "page_title": parser.title,
        "title": first_non_empty(meta.get("title"), meta.get("twitter:title")),
        "description": first_non_empty(meta.get("description"), meta.get("og:description"), meta.get("twitter:description")),
        "og_title": meta.get("og:title", ""),
        "author": first_non_empty(meta.get("author"), meta.get("article:author")),
        "image": first_non_empty(meta.get("og:image"), meta.get("twitter:image")),
    }


def extract_platform_fields(platform: str, html: str) -> dict[str, str]:
    if platform == "douyin":
        return extract_douyin_fields(html)
    if platform == "xiaohongshu":
        return extract_xhs_fields(html)
    return {}


def extract_douyin_fields(html: str) -> dict[str, str]:
    decoded = decode_html_json_fragments(html)
    return {
        "description": first_match(
            decoded,
            [
                r'"desc"\s*:\s*"([^"]+)"',
                r'"description"\s*:\s*"([^"]+)"',
                r'"share_title"\s*:\s*"([^"]+)"',
            ],
        ),
        "author": first_match(decoded, [r'"nickname"\s*:\s*"([^"]+)"', r'"author"\s*:\s*\{[^{}]*"nickname"\s*:\s*"([^"]+)"']),
        "title": first_match(decoded, [r'"title"\s*:\s*"([^"]+)"']),
    }


def extract_xhs_fields(html: str) -> dict[str, str]:
    decoded = decode_html_json_fragments(html)
    return {
        "description": first_match(
            decoded,
            [
                r'"desc"\s*:\s*"([^"]+)"',
                r'"description"\s*:\s*"([^"]+)"',
                r'"note_desc"\s*:\s*"([^"]+)"',
            ],
        ),
        "author": first_match(decoded, [r'"nickname"\s*:\s*"([^"]+)"', r'"user"\s*:\s*\{[^{}]*"nickname"\s*:\s*"([^"]+)"']),
        "title": first_match(decoded, [r'"title"\s*:\s*"([^"]+)"', r'"note_title"\s*:\s*"([^"]+)"']),
    }


def decode_html_json_fragments(html: str) -> str:
    text = unescape(html)
    text = text.replace("\\u002F", "/")
    try:
        text = bytes(text, "utf-8").decode("unicode_escape")
    except UnicodeDecodeError:
        pass
    return text


def first_match(text: str, patterns: list[str]) -> str:
    for pattern in patterns:
        match = re.search(pattern, text, flags=re.S)
        if match:
            return clean_text(match.group(1))
    return ""


def first_non_empty(*values: str | None) -> str:
    for value in values:
        if value:
            cleaned = clean_text(value)
            if cleaned:
                return cleaned
    return ""


def clean_text(value: str) -> str:
    value = unescape(value)
    value = value.replace("\\n", "\n").replace("\\/", "/")
    value = re.sub(r"\s+", " ", value)
    return value.strip()


def extract_hashtags(text: str) -> list[str]:
    tags = re.findall(r"#([\w\u4e00-\u9fff-]+)", text)
    return sorted(set(tags))


def build_notice(copy_text: str, html: str) -> str:
    if copy_text:
        return "已提取页面公开文案字段；如果需要视频语音转文字，需要另接 ASR。"
    if "login" in html.lower() or "verify" in html.lower() or "captcha" in html.lower():
        return "页面可能需要登录、验证或 Cookie；请传入你自己浏览器可访问页面的 Cookie 后重试。"
    return "未在公开 HTML 中找到文案字段；平台页面结构可能变化，或该链接不是公开视频页。"


if __name__ == "__main__":
    main()
