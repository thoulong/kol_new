import json
import os
import sys
from datetime import datetime
from pathlib import Path
from typing import Any

from fastapi.testclient import TestClient
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

PROJECT_ROOT = Path(__file__).resolve().parents[1]
OUTPUT_DIR = PROJECT_ROOT / "test-results"
OUTPUT_FILE = OUTPUT_DIR / "workflow_test_cases.xlsx"

sys.path.insert(0, str(PROJECT_ROOT))

from app.main import app


client = TestClient(app)


DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")
if not DEEPSEEK_API_KEY:
    raise SystemExit("请先设置 DEEPSEEK_API_KEY 环境变量后再生成真实模型测试 Excel")

REAL_MODEL_CONFIG = {
    "provider": "deepseek",
    "api_key": DEEPSEEK_API_KEY,
    "model": os.getenv("DEEPSEEK_MODEL", "deepseek-chat"),
}


TEST_CASES: list[dict[str, Any]] = [
    {
        "case_id": "SB-001",
        "module": "分镜大师",
        "endpoint": "/api/workflows/storyboard",
        "payload": {"video_script": "很多新手拍视频不知道手放哪。今天教你三个万能手势。", "model_config": REAL_MODEL_CONFIG},
        "expected": "HTTP 200；返回 total_shots 和 shots；shots 非空；分镜包含口播文案",
    },
    {
        "case_id": "SB-002",
        "module": "分镜大师",
        "endpoint": "/api/workflows/storyboard",
        "payload": {"video_script": "第一，打开产品包装。第二，把道具放到桌面。第三，对准镜头展示细节。", "model_config": REAL_MODEL_CONFIG},
        "expected": "HTTP 200；返回合法分镜 JSON；shots 非空",
    },
    {
        "case_id": "SB-003",
        "module": "分镜大师",
        "endpoint": "/api/workflows/storyboard",
        "payload": {"video_script": "你是不是也有这个问题？先别急，跟着我一步一步来。", "model_config": REAL_MODEL_CONFIG},
        "expected": "HTTP 200；返回合法分镜 JSON；shots 非空",
    },
    {
        "case_id": "VT-001",
        "module": "动作指导大师",
        "endpoint": "/api/workflows/voice-tags",
        "payload": {"script_with_dialogue": "分镜1：人物走进咖啡店，面带微笑，充满期待\n口播文案：今天天气真好，今天太适合出去玩了！", "model_config": REAL_MODEL_CONFIG},
        "expected": "HTTP 200；返回 voice_tagged_script；包含 XML 风格标签",
    },
    {
        "case_id": "VT-002",
        "module": "动作指导大师",
        "endpoint": "/api/workflows/voice-tags",
        "payload": {
            "script_with_dialogue": json.dumps(
                {
                    "total_shots": 2,
                    "shots": [
                        {"分镜编号": "1", "口播文案": "这是重点，一定要记住。"},
                        {"分镜编号": "2", "口播文案": "现在马上去试试。"},
                    ],
                },
                ensure_ascii=False,
            ),
            "model_config": REAL_MODEL_CONFIG,
        },
        "expected": "HTTP 200；能从分镜 JSON 中提取口播文案；输出包含原始文案和标签",
    },
    {
        "case_id": "VT-003",
        "module": "动作指导大师",
        "endpoint": "/api/workflows/voice-tags",
        "payload": {
            "script_with_dialogue": "分镜1：人物走进咖啡店，面带微笑，充满期待\n口播文案：今天天气真好，今天太适合出去玩了！",
            "model_config": REAL_MODEL_CONFIG,
        },
        "expected": "HTTP 200；输入为分镜脚本+口播文案；输出包含原始文案和标签",
    },
    {
        "case_id": "ERR-001",
        "module": "参数校验",
        "endpoint": "/api/workflows/storyboard",
        "payload": {"video_script": "", "model_config": REAL_MODEL_CONFIG},
        "expected": "HTTP 422；空文案被 Pydantic 拦截",
    },
]


def main() -> None:
    OUTPUT_DIR.mkdir(exist_ok=True)
    rows = [run_case(case) for case in TEST_CASES]
    write_excel(rows)
    print(f"generated: {OUTPUT_FILE}")


def run_case(case: dict[str, Any]) -> dict[str, Any]:
    response = client.post(case["endpoint"], json=case["payload"])
    try:
        body: Any = response.json()
    except ValueError:
        body = response.text

    passed, assertions = assert_case(case["case_id"], response.status_code, body)
    return {
        "用例编号": case["case_id"],
        "模块": case["module"],
        "接口": case["endpoint"],
        "输入": json.dumps(case["payload"], ensure_ascii=False, indent=2),
        "预期结果": case["expected"],
        "HTTP状态": response.status_code,
        "实际输出": json.dumps(body, ensure_ascii=False, indent=2) if isinstance(body, (dict, list)) else str(body),
        "校验点": assertions,
        "是否通过": "通过" if passed else "失败",
        "执行时间": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
    }


def assert_case(case_id: str, status_code: int, body: Any) -> tuple[bool, str]:
    checks: list[tuple[str, bool]] = []

    if case_id == "SB-001":
        checks = [
            ("状态码为 200", status_code == 200),
            ("包含 total_shots", "total_shots" in body),
            ("shots 非空", len(body.get("shots", [])) > 0),
            ("分镜包含口播文案", any("口播文案" in shot for shot in body.get("shots", []))),
        ]
    elif case_id == "SB-002":
        checks = [
            ("状态码为 200", status_code == 200),
            ("包含 total_shots", "total_shots" in body),
            ("shots 非空", len(body.get("shots", [])) > 0),
        ]
    elif case_id == "SB-003":
        checks = [
            ("状态码为 200", status_code == 200),
            ("包含 total_shots", "total_shots" in body),
            ("shots 非空", len(body.get("shots", [])) > 0),
        ]
    elif case_id == "VT-001":
        text = body.get("voice_tagged_script", "")
        checks = [
            ("状态码为 200", status_code == 200),
            ("返回语气标签文本", bool(text)),
            ("包含 XML 风格标签", "<" in text and ">" in text),
        ]
    elif case_id == "VT-002":
        text = body.get("voice_tagged_script", "")
        checks = [
            ("状态码为 200", status_code == 200),
            ("包含原始重点文案", "这是重点，一定要记住。" in text),
            ("包含 XML 风格标签", "<" in text and ">" in text),
        ]
    elif case_id == "VT-003":
        text = body.get("voice_tagged_script", "")
        checks = [
            ("状态码为 200", status_code == 200),
            ("包含原始口播文案", "今天天气真好" in text),
            ("包含 XML 风格标签", "<" in text and ">" in text),
        ]
    elif case_id == "ERR-001":
        checks = [
            ("状态码为 422", status_code == 422),
            ("包含错误详情", "detail" in body),
        ]

    passed = all(result for _, result in checks)
    assertions = "；".join(f"{name}: {'通过' if result else '失败'}" for name, result in checks)
    return passed, assertions


def write_excel(rows: list[dict[str, Any]]) -> None:
    workbook = Workbook()
    sheet = workbook.active
    sheet.title = "工作流测试用例"

    headers = list(rows[0].keys())
    sheet.append(headers)
    for row in rows:
        sheet.append([row[header] for header in headers])

    header_fill = PatternFill("solid", fgColor="1F4E78")
    pass_fill = PatternFill("solid", fgColor="D9EAD3")
    fail_fill = PatternFill("solid", fgColor="F4CCCC")

    for cell in sheet[1]:
        cell.font = Font(bold=True, color="FFFFFF")
        cell.fill = header_fill
        cell.alignment = Alignment(horizontal="center", vertical="center")

    for row in sheet.iter_rows(min_row=2):
        for cell in row:
            cell.alignment = Alignment(vertical="top", wrap_text=True)
        result_cell = row[headers.index("是否通过")]
        result_cell.fill = pass_fill if result_cell.value == "通过" else fail_fill

    widths = {
        "A": 12,
        "B": 14,
        "C": 28,
        "D": 44,
        "E": 48,
        "F": 10,
        "G": 70,
        "H": 56,
        "I": 10,
        "J": 20,
    }
    for column, width in widths.items():
        sheet.column_dimensions[column].width = width

    for row_index in range(2, sheet.max_row + 1):
        sheet.row_dimensions[row_index].height = 90

    sheet.freeze_panes = "A2"
    sheet.auto_filter.ref = f"A1:{get_column_letter(sheet.max_column)}{sheet.max_row}"
    workbook.save(OUTPUT_FILE)


if __name__ == "__main__":
    main()
