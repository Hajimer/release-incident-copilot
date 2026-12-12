"""Agent 核心运行时（🔴 红线区：由你亲手实现）。

======================================================================
本文件的整体结构（共 4 个部分，自上而下阅读和编写）：
======================================================================

第 1 部分：常量与 SYSTEM_PROMPT
  - MAX_ROUNDS = 5（防止死循环）
  - SYSTEM_PROMPT：清晰告诉模型角色、工具使用规则与防幻觉底线：
      1. 用户提供需求号时先查 get_build_status；
      2. 需要查失败/报错原因时，用返回的 build_run_id 调 get_build_log；
      3. 如果工具返回 permission_denied 等错误，必须如实说明原因，不得编造日志内容；
      4. 如果日志被截断（truncated=True），说明仅基于尾部日志分析；
      5. 除非用户明确要求回滚，否则不要主动调用 rollback_release。

第 2 部分：运行初始化（进入循环之前）
  - 生成本次运行唯一的 agent_run_id（可用 str(uuid.uuid4())）
  - 调用 create_agent_run(agent_run_id, question) 在 SQLite 中创建主记录
  - 构造初始 messages = [{"role": "system", ...}, {"role": "user", ...}]

第 3 部分：核心多轮循环（for round_num in range(1, MAX_ROUNDS + 1):）
  每一轮按顺序做 4 件事：
  1) 调用 await client.chat.completions.create(model=model, messages=messages, tools=TOOLS)
  2) 判断 message.tool_calls：
     - 如果没有 tool_calls：拿到最终回答 answer，调用 finish_agent_run(..., status="completed", ...)
       并返回结构化结果字典：
       {
           "agent_run_id": agent_run_id,
           "status": "completed",
           "final_answer": answer,
           "rounds_used": round_num,
       }
  3) 如果有 tool_calls：
     - 先把 assistant 消息（保留 content 和 tool_calls）append 到 messages
     - 遍历 tool_calls 中的每一个 call：
         a. 校验工具是否注册、json.loads 解析参数、校验参数类型
         b. 用 time.perf_counter() 记录工具执行耗时 latency_ms（整数毫秒）
         c. 调用工具拿到 result（dict）；注意：即使 result["ok"] is False，
            这也是正常业务结果，必须序列化回填给模型，不能在这里 return 中断！
         d. 调用 insert_tool_trace(...) 把这次调用完整落库
         e. 把 {"role": "tool", "tool_call_id": call.id, "content": json.dumps(...)} append 到 messages

第 4 部分：轮次耗尽收尾（循环正常结束仍未返回）
  - 调用 finish_agent_run(..., status="max_rounds_exceeded", final_answer=None, rounds_used=MAX_ROUNDS)
  - 返回 {"agent_run_id": agent_run_id, "status": "max_rounds_exceeded", "final_answer": None, "rounds_used": MAX_ROUNDS}

思考题（写完后用来自己检查）：
  - 如果参数 JSON 解析失败或调用工具抛出 TypeError，除了打印错误，要不要也把这次失败写进 tool_traces 或 finish_agent_run(status="error")？
======================================================================
"""

from __future__ import annotations

import json
import sys
import time
import uuid
from typing import Any

from openai import AsyncOpenAI

from backend.db import create_agent_run, finish_agent_run, insert_tool_trace
from backend.tools import TOOL_FUNCTIONS, TOOLS

MAX_ROUNDS = 5

# TODO: 编写清晰的中文 SYSTEM_PROMPT
SYSTEM_PROMPT = ""


async def run_agent(
    client: AsyncOpenAI,
    model: str,
    question: str,
) -> dict[str, Any]:
    """执行一次完整的 Agent 运行并落库 Trace，返回运行摘要字典。"""
    raise NotImplementedError("请在 backend/runtime.py 中实现 run_agent")
