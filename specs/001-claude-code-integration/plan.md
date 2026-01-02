# Implementation Plan: Claude Code 能力集成 (精简版)

**Branch**: `001-claude-code-integration` | **Date**: 2026-01-02 | **Spec**: [spec.md](./spec.md)

## Summary

用 AgentX + Claude API 替换现有的多 Agent 架构，复用现有工具，新增日志读取和节点安装能力。

## 核心思路

1. **引入 AgentX** - 利用其成熟的 Claude Agent 能力
2. **复用现有工具** - 工作流读写、节点搜索、参数修复等
3. **新增 2 个工具** - 日志读取、节点安装
4. **砍掉复杂架构** - 不要多 Agent handoff，一个强大的 Claude 就够

## Technical Context

**Language**: Python 3.10+
**核心依赖**: AgentX, anthropic SDK
**复用**: 现有工具逻辑、数据库层、检查点机制
**砍掉**: openai-agents 框架、多 Agent 协作、复杂状态管理

## 现有可复用工具

| 工具 | 来源 | 用途 |
|------|------|------|
| `get_current_workflow` | workflow_rewrite_tools.py | 获取工作流 |
| `update_workflow` | workflow_rewrite_tools.py | 更新工作流 (自带 checkpoint) |
| `remove_node` | workflow_rewrite_tools.py | 删除节点 |
| `search_node_local` | workflow_rewrite_tools.py | 搜索节点 |
| `get_node_infos` | workflow_rewrite_tools.py | 获取节点详情 |
| `run_workflow` | debug_agent.py | 运行工作流 |
| `analyze_missing_connections` | link_agent_tools.py | 分析缺失连接 |
| `apply_connection_fixes` | link_agent_tools.py | 修复连接 |
| `find_matching_parameter_value` | parameter_tools.py | 查找参数值 |
| `update_workflow_parameter` | parameter_tools.py | 更新参数 |
| `get_model_files` | parameter_tools.py | 获取模型列表 |

## 需要新增

| 工具 | 用途 |
|------|------|
| `get_comfyui_logs` | 读取 ComfyUI 日志 |
| `install_custom_node` | 安装自定义节点 (git clone + pip) |

## 架构对比

**之前 (复杂)**:
```
Debug Coordinator Agent
    ├── Link Agent (handoff)
    ├── Parameter Agent (handoff)
    └── Workflow Bugfix Agent (handoff)
```

**之后 (简洁)**:
```
AgentX Claude Agent
    └── 所有工具直接调用
```

## 文件变更

### 新增文件
- `backend/service/claude_agent.py` - AgentX 集成的 Claude Agent
- `backend/service/log_reader.py` - 日志读取工具
- `backend/service/node_installer.py` - 节点安装工具
- `backend/controller/claude_api.py` - 新 API 端点

### 修改文件
- `backend/utils/globals.py` - 添加 ANTHROPIC_API_KEY
- `requirements.txt` - 添加 anthropic SDK

### 可选删除 (后续清理)
- 多 Agent 相关的复杂逻辑

## Constitution Check

| 原则 | 状态 |
|------|------|
| I. Claude Code 能力优先 | ✅ AgentX + Claude API |
| II. MCP 工具标准化 | ✅ 复用现有工具 |
| III. 工作流即代码 | ✅ 现有能力 |
| IV. 自动化安装与修复 | ✅ 新增 2 工具 |
| V. ComfyUI 原生集成 | ✅ 保持插件形式 |
