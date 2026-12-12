# Release & Incident Copilot

一个面向**全栈 Agent 工程师**成长路径的端到端实战项目。以“发布排障与高危变更审批”为真实业务场景，串联 **Agent Runtime → SQLite/Postgres 持久化 → FastAPI SSE 流式服务 → Human-in-the-Loop 审批 → Eval 自动化评测 → React/TS 前端工作台 → Docker Compose 部署**。

## 为什么做这个项目

- **整合 Agent 核心与必备后端/运维知识**：只学支撑 Agent 落地的 20% 核心后端、SQL、Docker，不脱离场景刷孤立教程。
- **适应 AI Coding 时代的学习纪律**：用「红/黄/绿灯规则」（详见 `AGENTS.md`）划分人类与 AI 的分工，避免被 AI 全权代写导致零知识输出。

## 里程碑规划

- [ ] **M1：核心 Runtime + SQLite 数据层（CLI 版）**
  - 设计 3 个核心工具（只读 + 高危写）及结构化错误返回协议
  - SQLite 建表（`releases`, `build_logs`, `agent_runs`, `tool_traces`）
  - 手写 `run_agent()` 主循环：多步工具调用、长日志截断、结构化错误回填、Trace 落库
- [ ] **M2：FastAPI SSE 流式服务 + Human-in-the-Loop 审批闭环**
  - Agent 状态机支持在调用高危工具（如 `rollback_release`）时挂起并持久化上下文
  - FastAPI 提供 SSE 流式运行接口与审批恢复接口
  - React + TypeScript 前端：流式对话 + 实时工具调用卡片 + 审批确认弹窗
- [ ] **M3：自动化 Eval 评测集 + 前端 Trace & Eval 面板**
  - 沉淀 20~30 条真实测试用例（权限拒绝、信息缺失、高危拦截、诱导幻觉等）
  - Python 确定性断言（`pytest`）+ LLM-as-a-Judge 忠实度评分
  - 前端右侧 Trace 证据面板与 Eval 看板
- [ ] **M4：Docker Compose 一键部署 + 框架对照重构**
  - `Dockerfile` + `docker-compose.yml`（迁移 SQLite → PostgreSQL）
  - 用 LangGraph 或 LlamaIndex Workflow 重构 M2 审批挂起/恢复逻辑做对照复盘

## 目录规划（随里程碑演进）

```text
release-incident-copilot/
├── AGENTS.md          # AI Coding 红绿灯协作规范（防偷懒核心约束）
├── PROGRESS.md        # 里程碑进度、设计决策与 Bad Case 记录
├── README.md
├── .env.example
├── backend/           # M1+ Python Agent Runtime / SQLite / FastAPI
├── evals/             # M3+ 评测用例、断言与裁判脚本
└── frontend/          # M2+ React + TypeScript 工作台
```

## 环境准备

1. 复制 `.env.example` 为 `.env`，填入公司网关配置（或直接复用上级目录环境变量）。
2. M1 阶段仅需 Python 环境与标准库 `sqlite3`、`openai`、`python-dotenv`，无需提前安装 Docker。
