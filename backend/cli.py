"""M1 命令行入口（🟡 黄线区：已搭好脚手架，方便你写完 tools.py 和 runtime.py 后直接运行验证）。

运行方式（在 release-incident-copilot 目录下执行）：
    python -m backend.cli "帮我查一下 REQ-58 构建失败的原因"
    python -m backend.cli "帮我查一下 REQ-57 的构建日志"
    python -m backend.cli "REQ-59 线上报错了，帮我查日志分析原因"
"""

from __future__ import annotations

import argparse
import asyncio
import os
import sys
from pathlib import Path

from dotenv import load_dotenv
from openai import APIError, AsyncOpenAI

from backend.db import fetch_traces_by_run, init_db
from backend.runtime import run_agent

PROJECT_ROOT = Path(__file__).resolve().parent.parent
# 优先加载当前项目 .env；若未配置，自动回退读取上级目录的 .env，减少环境重复配置。
load_dotenv(PROJECT_ROOT / ".env")
load_dotenv(PROJECT_ROOT.parent / ".env")

DEFAULT_QUESTION = "帮我查一下 REQ-58 构建失败的原因"


async def main(question: str) -> int:
    init_db()

    api_key = os.environ.get("COMATE_API_KEY")
    if not api_key:
        print("[error] 缺少 COMATE_API_KEY，请在 .env 或环境变量中配置。", file=sys.stderr)
        return 1

    api_base = os.environ.get("COMATE_API_BASE", "https://oneapi-comate.baidu-int.com/v1")
    model = os.environ.get("COMATE_MODEL", "DeepSeek-V4-Flash-内部")

    try:
        async with AsyncOpenAI(base_url=api_base, api_key=api_key) as client:
            result = await run_agent(client=client, model=model, question=question)
    except (NotImplementedError, APIError) as error:
        print(f"[error] {error}", file=sys.stderr)
        return 1

    print(f"\n[run_id] {result['agent_run_id']} | status={result['status']} | rounds={result['rounds_used']}")
    print(f"[final] {result['final_answer']}")

    traces = fetch_traces_by_run(result["agent_run_id"])
    print(f"\n[db tool_traces] 共落库 {len(traces)} 条：")
    for row in traces:
        print(
            f"  - round={row['round_num']} {row['tool_name']}({row['arguments_json']}) "
            f"-> ok={bool(row['ok'])} err={row['error_code']} ({row['latency_ms']}ms)"
        )

    return 0 if result["status"] == "completed" else 1


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Release & Incident Copilot (M1 CLI)")
    parser.add_argument("question", nargs="?", default=DEFAULT_QUESTION, help="用户问题")
    sys.exit(asyncio.run(main(parser.parse_args().question)))
