# 项目进度与设计日志（PROGRESS.md）

## 当前状态
- **当前阶段**：M1 — 编码阶段（准备实现红线区 `backend/tools.py` 与 `backend/runtime.py`）
- **已完成**：
  - 初始化项目仓库、`README.md`、`AGENTS.md`、`.gitignore`、`.env.example`
  - 定稿 3 个工具的成功/失败返回协议（`ok` / `error_code` / `error_message`）
  - 定稿 4 张 SQLite 表结构（`releases`, `build_logs`, `agent_runs`, `tool_traces`）
  - 完成黄线区 `backend/db.py`（建表 + 4 组 Mock 数据 + 读写封装）与 `backend/cli.py`（CLI 验证入口）
  - 创建红线区骨架文件 `backend/tools.py` 与 `backend/runtime.py`（含结构说明）
- **待完成（M1）**：
  - [ ] 红线区：亲手实现 `backend/tools.py`（3 个工具 + 尾部日志截断 + `TOOLS` Schema + `TOOL_FUNCTIONS`）
  - [ ] 红线区：亲手实现 `backend/runtime.py`（`SYSTEM_PROMPT` + `run_agent()` 主循环 + Trace 落库）
  - [ ] 用 3 个核心 CLI 场景验收 M1（REQ-58 失败日志、REQ-57 权限拒绝、REQ-59 超长日志截断）

## 设计决策记录

### 2026-12-12：M1 数据表与工具协议定稿
- 明确区分业务构建号 `build_run_id`（如 `RUN-204`）与 Agent 单次运行 ID `agent_run_id`（UUID）。
- 工具统一返回结构化 dict：`{"ok": True, ...}` 或 `{"ok": False, "error_code": "...", "error_message": "..."}`，业务错误不抛异常而是作为证据回填模型。
- 预置 4 组 Mock 数据覆盖典型边界：`REQ-57`（日志 `permission_denied`）、`REQ-58`（构建失败未上线）、`REQ-59`（超长日志尾部报错）、`REQ-60`（已回滚幂等）。
