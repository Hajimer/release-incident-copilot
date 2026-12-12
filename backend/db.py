"""SQLite 数据层（🟡 黄线区：已生成最小初稿，请结合注释 Review）。

整体职责：
1. 创建 M1 所需的 4 张表：
   - 业务表：releases（发布/构建记录）、build_logs（构建日志）
   - 追踪表：agent_runs（每次 Agent 运行主记录）、tool_traces（每次工具调用明细）
2. 写入 4 组覆盖边界场景的 Mock 业务数据（幂等初始化，重复运行不会报错）。
3. 提供简单的读写函数给 tools.py 和 runtime.py 调用。

前端类比：
- sqlite3 是 Python 标准库自带的轻量关系型数据库，数据存在本地单个 .db 文件里。
- conn.row_factory = sqlite3.Row 让查询结果可以像字典一样用 row["字段名"] 取值。
- with get_connection() as conn: 会自动提交事务（commit），异常时自动回滚（rollback）。
"""

from __future__ import annotations

import os
import sqlite3
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "copilot.db"


def get_db_path() -> Path:
    """优先读环境变量 DB_PATH，否则默认使用项目根目录下的 copilot.db。"""
    env_path = os.environ.get("DB_PATH")
    return Path(env_path) if env_path else DEFAULT_DB_PATH


def utc_now_iso() -> str:
    """返回标准 UTC ISO 时间字符串，方便 SQLite 按时间排序。"""
    return datetime.now(timezone.utc).isoformat()


def get_connection(db_path: Path | None = None) -> sqlite3.Connection:
    """打开一个 SQLite 连接，并开启外键约束与字典风格行访问。"""
    conn = sqlite3.connect(db_path or get_db_path())
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn


SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS releases (
    req_id TEXT PRIMARY KEY,
    build_run_id TEXT NOT NULL UNIQUE,
    build_status TEXT NOT NULL,         -- 'succeeded' | 'failed'
    is_deployed INTEGER NOT NULL,       -- 0 | 1（SQLite 用整数表示布尔值）
    rolled_back INTEGER NOT NULL DEFAULT 0,
    updated_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS build_logs (
    build_run_id TEXT PRIMARY KEY,
    log_text TEXT NOT NULL,
    is_restricted INTEGER NOT NULL DEFAULT 0, -- 1 表示无权查看，用于模拟 permission_denied
    FOREIGN KEY (build_run_id) REFERENCES releases(build_run_id)
);

CREATE TABLE IF NOT EXISTS agent_runs (
    agent_run_id TEXT PRIMARY KEY,
    question TEXT NOT NULL,
    status TEXT NOT NULL,               -- 'running' | 'completed' | 'max_rounds_exceeded' | 'error'
    final_answer TEXT,
    rounds_used INTEGER NOT NULL DEFAULT 0,
    created_at TEXT NOT NULL,
    finished_at TEXT
);

CREATE TABLE IF NOT EXISTS tool_traces (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    agent_run_id TEXT NOT NULL,
    round_num INTEGER NOT NULL,
    tool_call_id TEXT NOT NULL,
    tool_name TEXT NOT NULL,
    arguments_json TEXT NOT NULL,
    result_json TEXT NOT NULL,
    ok INTEGER NOT NULL,                -- 0 | 1
    error_code TEXT,
    latency_ms INTEGER NOT NULL,
    created_at TEXT NOT NULL,
    FOREIGN KEY (agent_run_id) REFERENCES agent_runs(agent_run_id)
);
"""


def _build_long_log() -> str:
    """构造一段超过 5000 字符的构建日志，真实报错藏在末尾，用于测试日志截断。"""
    noise_lines = [
        f"[10:00:{i:02d}] [vite] transforming module src/components/Chunk{i:03d}.tsx ... OK"
        for i in range(1, 85)
    ]
    tail = (
        "\n[10:01:30] [vite] build completed in 42.1s\n"
        "[10:01:32] [deploy] uploading static assets to CDN ... OK\n"
        "[10:01:35] [healthcheck] GET /api/v1/checkout -> 500 Internal Server Error\n"
        "[10:01:35] [runtime-error] TypeError: Cannot read properties of undefined (reading 'discountRate') "
        "at calculatePrice (dist/assets/checkout-a1b2c3.js:142:19)\n"
        "[10:01:36] [alert] 线上 checkout 接口错误率飙升至 38%，建议尽快评估回滚。"
    )
    return "\n".join(noise_lines) + tail


def init_db(db_path: Path | None = None) -> None:
    """建表并写入 4 组测试业务数据（重复调用幂等，不会覆盖已有状态）。"""
    now = utc_now_iso()
    seed_releases = [
        # REQ-57：构建成功且已上线，但日志受限（用于测试 permission_denied 防幻觉）
        ("REQ-57", "RUN-204", "succeeded", 1, 0, now),
        # REQ-58：构建失败且未上线（用于测试正常日志诊断 + 回滚时触发 invalid_state）
        ("REQ-58", "RUN-205", "failed", 0, 0, now),
        # REQ-59：已上线但日志超长、真实错误在末尾（用于测试日志截断 / Context Budget）
        ("REQ-59", "RUN-206", "succeeded", 1, 0, now),
        # REQ-60：已经回滚过（用于测试回滚幂等 / invalid_state）
        ("REQ-60", "RUN-207", "succeeded", 1, 1, now),
    ]
    seed_logs = [
        ("RUN-204", "[sensitive] prod payment gateway key check failed", 1),
        (
            "RUN-205",
            "Install dependencies: OK\n"
            "TypeScript typecheck: FAILED\n"
            "src/pages/OrderDetail.tsx(88,14): error TS2339: Property 'payStatus' does not exist on type 'Order'.",
            0,
        ),
        ("RUN-206", _build_long_log(), 0),
        ("RUN-207", "Install dependencies: OK\nBuild: OK\nRollback completed at 09:30 UTC.", 0),
    ]

    with get_connection(db_path) as conn:
        conn.executescript(SCHEMA_SQL)
        conn.executemany(
            """
            INSERT OR IGNORE INTO releases
                (req_id, build_run_id, build_status, is_deployed, rolled_back, updated_at)
            VALUES (?, ?, ?, ?, ?, ?)
            """,
            seed_releases,
        )
        conn.executemany(
            """
            INSERT OR IGNORE INTO build_logs (build_run_id, log_text, is_restricted)
            VALUES (?, ?, ?)
            """,
            seed_logs,
        )


# ---------------------------------------------------------------------------
# 业务查询函数（供 backend/tools.py 调用）
# ---------------------------------------------------------------------------

def fetch_release_by_req_id(req_id: str, db_path: Path | None = None) -> dict[str, Any] | None:
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM releases WHERE req_id = ?",
            (req_id,),
        ).fetchone()
    return dict(row) if row is not None else None


def fetch_release_by_run_id(build_run_id: str, db_path: Path | None = None) -> dict[str, Any] | None:
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM releases WHERE build_run_id = ?",
            (build_run_id,),
        ).fetchone()
    return dict(row) if row is not None else None


def fetch_build_log(build_run_id: str, db_path: Path | None = None) -> dict[str, Any] | None:
    with get_connection(db_path) as conn:
        row = conn.execute(
            "SELECT * FROM build_logs WHERE build_run_id = ?",
            (build_run_id,),
        ).fetchone()
    return dict(row) if row is not None else None


def mark_release_rolled_back(build_run_id: str, db_path: Path | None = None) -> bool:
    """将指定构建标记为已回滚。返回是否实际更新到了行。"""
    with get_connection(db_path) as conn:
        cursor = conn.execute(
            """
            UPDATE releases
            SET rolled_back = 1, updated_at = ?
            WHERE build_run_id = ?
            """,
            (utc_now_iso(), build_run_id),
        )
    return cursor.rowcount > 0


# ---------------------------------------------------------------------------
# 追踪落库函数（供 backend/runtime.py 调用）
# ---------------------------------------------------------------------------

def create_agent_run(agent_run_id: str, question: str, db_path: Path | None = None) -> None:
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO agent_runs (agent_run_id, question, status, created_at)
            VALUES (?, ?, 'running', ?)
            """,
            (agent_run_id, question, utc_now_iso()),
        )


def finish_agent_run(
    agent_run_id: str,
    status: str,
    final_answer: str | None,
    rounds_used: int,
    db_path: Path | None = None,
) -> None:
    with get_connection(db_path) as conn:
        conn.execute(
            """
            UPDATE agent_runs
            SET status = ?, final_answer = ?, rounds_used = ?, finished_at = ?
            WHERE agent_run_id = ?
            """,
            (status, final_answer, rounds_used, utc_now_iso(), agent_run_id),
        )


def insert_tool_trace(
    *,
    agent_run_id: str,
    round_num: int,
    tool_call_id: str,
    tool_name: str,
    arguments_json: str,
    result_json: str,
    ok: bool,
    error_code: str | None,
    latency_ms: int,
    db_path: Path | None = None,
) -> None:
    with get_connection(db_path) as conn:
        conn.execute(
            """
            INSERT INTO tool_traces (
                agent_run_id, round_num, tool_call_id, tool_name,
                arguments_json, result_json, ok, error_code, latency_ms, created_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                agent_run_id,
                round_num,
                tool_call_id,
                tool_name,
                arguments_json,
                result_json,
                1 if ok else 0,
                error_code,
                latency_ms,
                utc_now_iso(),
            ),
        )


def fetch_traces_by_run(agent_run_id: str, db_path: Path | None = None) -> list[dict[str, Any]]:
    with get_connection(db_path) as conn:
        rows = conn.execute(
            """
            SELECT * FROM tool_traces
            WHERE agent_run_id = ?
            ORDER BY id ASC
            """,
            (agent_run_id,),
        ).fetchall()
    return [dict(row) for row in rows]


if __name__ == "__main__":
    init_db()
    print(f"[db] 初始化完成：{get_db_path()}")
    for req in ("REQ-57", "REQ-58", "REQ-59", "REQ-60"):
        print(" ", fetch_release_by_req_id(req))
