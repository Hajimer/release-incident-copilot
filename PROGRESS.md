# 项目进度与设计日志（PROGRESS.md）

## 当前状态
- **当前阶段**：M1 — 阶段 0（工具协议与数据表设计）
- **已完成**：
  - 初始化项目仓库、`README.md`、`AGENTS.md`、`.gitignore`
  - 初步确定 M1 的 3 个核心工具名：`get_build_status`、`get_build_log`、`rollback_release`
- **待完成（M1）**：
  - [ ] 定稿 3 个工具的成功/失败返回协议（含 `error_code`）
  - [ ] 定稿 `SQLite` 表结构（业务表 + `tool_traces`）
  - [ ] 搭建 `backend/db.py` 初始化与 Mock 数据写入
  - [ ] 亲手实现 `backend/runtime.py`（核心循环 + 日志截断 + Trace 落库）
  - [ ] 用 3 个核心 CLI 场景验收 M1

## 设计决策记录

### 2026-12-12：项目启动与红绿灯规则
- 选定主题：**Release & Incident Copilot**（发布排障 + 高危回滚审批）。
- 约定红绿灯协作规则（详见 `AGENTS.md`），核心状态机、工具协议、Eval 必须自己输出，前端 UI 与 Mock 数据交给 AI 加速。
