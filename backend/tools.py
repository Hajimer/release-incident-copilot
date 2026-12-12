"""Agent 业务工具层（🔴 红线区：由你亲手实现）。

======================================================================
本文件的整体结构（共 4 个部分，自上而下阅读和编写）：
======================================================================

第 1 部分：常量与依赖导入
  - 从 backend.db 导入需要的数据库查询/更新函数：
      fetch_release_by_req_id
      fetch_release_by_run_id
      fetch_build_log
      mark_release_rolled_back
  - 定义日志截断阈值常量，例如 MAX_LOG_CHARS = 1500（用于防止超长日志撑爆上下文）。

第 2 部分：3 个业务工具函数（统一返回结构化 dict，不向外抛可预期的业务异常）
  - 统一返回信封约定（类似前端 REST API 响应）：
      成功：{"ok": True, ...业务字段}
      失败：{"ok": False, "error_code": "...", "error_message": "..."}

  1) get_build_status(req_id: str) -> dict
     - 调用 fetch_release_by_req_id(req_id)
     - 查不到时返回 ok=False, error_code="req_not_found"
     - 查到时返回 ok=True, req_id, build_run_id, build_status,
       is_deployed=bool(row["is_deployed"]), rolled_back=bool(row["rolled_back"])

  2) get_build_log(build_run_id: str) -> dict
     - 调用 fetch_build_log(build_run_id)
     - 查不到时返回 ok=False, error_code="run_not_found"
     - 如果 row["is_restricted"] 为真（1）：返回 ok=False, error_code="permission_denied"
     - 否则读取 row["log_text"]：
         * 如果长度超过 MAX_LOG_CHARS，保留【末尾】MAX_LOG_CHARS 个字符（真实报错通常在末尾），
           并在返回中标明 "truncated": True；未超长则 "truncated": False。
         * 返回 ok=True, build_run_id, log, truncated。

  3) rollback_release(build_run_id: str) -> dict
     - 调用 fetch_release_by_run_id(build_run_id)
     - 查不到时返回 ok=False, error_code="run_not_found"
     - 状态校验（不满足时返回 ok=False, error_code="invalid_state"）：
         * 如果 build_status != "succeeded" 或未上线（not row["is_deployed"]）-> 不可回滚
         * 如果已经回滚过（row["rolled_back"]）-> 不可重复回滚
     - 校验通过后调用 mark_release_rolled_back(build_run_id)
     - 返回 ok=True, build_run_id, status="rolled_back"

第 3 部分：TOOLS（发给大模型的 OpenAI Function Calling JSON Schema 列表）
  - 描述上述 3 个工具的名称、用途、参数名（注意：参数名必须和第 2 部分函数形参完全一致！）、
    必填项 required、以及 additionalProperties: False。

第 4 部分：TOOL_FUNCTIONS（本地执行路由表）
  - 一个 dict：{"工具名": 对应的 Python 函数对象}，供 runtime.py 按名称分发调用。
======================================================================
"""

from __future__ import annotations

from typing import Any

from backend.db import (
    fetch_build_log,
    fetch_release_by_req_id,
    fetch_release_by_run_id,
    mark_release_rolled_back,
)

MAX_LOG_CHARS = 1500


def get_build_status(req_id: str) -> dict[str, Any]:
    """根据需求号查询最近一次构建与上线状态。"""
    raise NotImplementedError("请在 backend/tools.py 中实现 get_build_status")


def get_build_log(build_run_id: str) -> dict[str, Any]:
    """根据构建号查询构建/运行日志（含权限校验与超长日志尾部截断）。"""
    raise NotImplementedError("请在 backend/tools.py 中实现 get_build_log")


def rollback_release(build_run_id: str) -> dict[str, Any]:
    """回滚指定构建的线上发布（需校验构建存在且处于可回滚状态）。"""
    raise NotImplementedError("请在 backend/tools.py 中实现 rollback_release")


# TODO: 按 OpenAI tools 格式补全 3 个工具的 JSON Schema
TOOLS: list[dict[str, Any]] = []

# TODO: 补全工具名到 Python 函数的映射
TOOL_FUNCTIONS: dict[str, Any] = {}
