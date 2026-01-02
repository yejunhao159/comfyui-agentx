# Tasks: Claude Code 能力集成 (精简版)

**核心**: AgentX + 复用现有工具 + 新增 2 个工具

---

## Phase 1: Setup

- [X] T001 添加 anthropic SDK 到 requirements.txt
- [X] T002 在 backend/utils/globals.py 添加 ANTHROPIC_API_KEY 配置

---

## Phase 2: 新增工具

- [X] T003 [P] 实现 get_comfyui_logs 工具 in backend/service/log_reader.py
- [X] T004 [P] 实现 install_custom_node 工具 in backend/service/node_installer.py

---

## Phase 3: AgentX 集成

- [X] T005 创建 backend/service/claude_agent.py，集成 Anthropic Claude API
- [X] T006 注册所有工具到 Claude Agent (复用现有 + 新增)
- [X] T007 编写 system prompt (融合现有多 Agent 的能力)

---

## Phase 4: API 端点

- [X] T008 创建 backend/controller/claude_api.py
- [X] T009 实现 POST /api/claude/chat 流式响应
- [X] T010 集成到现有路由 (__init__.py)

---

## Phase 5: 验证

- [X] T011 代码语法检查 (py_compile)
- [X] T012 模块结构验证
- [X] T013 集成测试脚本和实现总结

---

## Summary

| 阶段 | 任务数 |
|------|--------|
| Setup | 2 |
| 新增工具 | 2 |
| AgentX 集成 | 3 |
| API 端点 | 3 |
| 验证 | 3 |
| **Total** | **13** |

**对比之前的 57 个任务，精简到 13 个**。

---

## Notes

- 复用现有工具逻辑，只需适配到 Claude tool 格式
- AgentX 提供成熟的 Agent 能力，不需要自己实现
- 前端暂时复用现有对话框，后续按需优化
