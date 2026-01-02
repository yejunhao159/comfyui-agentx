# Quickstart: Claude Code 能力集成

**Feature**: Claude Code 能力集成
**Date**: 2026-01-02

## 开发环境准备

### 1. 环境要求

- Python 3.10+
- Node.js 18+
- ComfyUI 已安装并可运行
- Git

### 2. 依赖安装

```bash
# 后端依赖
cd /path/to/ComfyUI/custom_nodes/ComfyUI-Copilot
pip install anthropic>=0.40.0

# 前端依赖（如需修改 UI）
cd ui
npm install
```

### 3. 环境配置

创建或编辑 `.env` 文件：

```bash
# Claude API 配置
ANTHROPIC_API_KEY=sk-ant-xxx

# 可选：自定义模型
CLAUDE_MODEL=claude-sonnet-4-20250514

# 日志级别
LOG_LEVEL=INFO
```

## 快速验证

### 1. 启动 ComfyUI

```bash
cd /path/to/ComfyUI
python main.py
```

### 2. 测试 Claude Agent

打开浏览器访问 `http://localhost:8188`，在 Copilot 对话框中：

1. 加载一个简单的工作流
2. 输入: "分析当前工作流的结构"
3. 验证 Claude 能正确读取工作流

### 3. 测试调试功能

1. 故意断开一个节点连接
2. 点击「调试」按钮
3. 验证 Claude 能识别并修复问题

## 开发指南

### 新增工具

1. 在 `backend/service/claude_tools.py` 添加工具定义：

```python
from agents.tool import function_tool

@function_tool
async def my_new_tool(param1: str) -> str:
    """工具描述"""
    # 实现逻辑
    return json.dumps({"result": "..."})
```

2. 注册到工具列表：

```python
# backend/service/claude_agent.py
CLAUDE_TOOLS = [
    # 现有工具...
    my_new_tool,
]
```

### 修改 Agent 指令

编辑 `backend/service/claude_agent.py` 中的 `CLAUDE_INSTRUCTIONS`：

```python
CLAUDE_INSTRUCTIONS = """
你是 ComfyUI 工作流专家...

## 新增能力
- 描述新能力...
"""
```

### 前端组件

如需添加新的 UI 组件：

```bash
cd ui
npm run dev  # 启动开发服务器
```

编辑 `ui/src/components/` 下的组件文件。

## 测试

### 运行后端测试

```bash
cd /path/to/ComfyUI/custom_nodes/ComfyUI-Copilot
pytest tests/
```

### 测试用例准备

创建测试工作流：

1. **正常工作流**: `tests/fixtures/workflow_valid.json`
2. **缺失连接**: `tests/fixtures/workflow_missing_link.json`
3. **缺失节点**: `tests/fixtures/workflow_missing_node.json`
4. **参数错误**: `tests/fixtures/workflow_invalid_param.json`

### 单元测试示例

```python
# tests/unit/test_claude_tools.py
import pytest
from backend.service.claude_tools import get_comfyui_logs

@pytest.mark.asyncio
async def test_get_comfyui_logs():
    result = await get_comfyui_logs(lines=10)
    data = json.loads(result)
    assert isinstance(data, list)
    assert len(data) <= 10
```

### 集成测试示例

```python
# tests/integration/test_workflow_debug.py
import pytest
from backend.service.claude_agent import ClaudeAgent

@pytest.mark.asyncio
async def test_debug_missing_connection():
    # 加载有缺失连接的工作流
    with open("tests/fixtures/workflow_missing_link.json") as f:
        workflow = json.load(f)

    agent = ClaudeAgent(api_key=os.getenv("ANTHROPIC_API_KEY"))

    # 执行调试
    events = []
    async for event in agent.invoke([...], session_id="test"):
        events.append(event)

    # 验证修复
    assert any(e.type == "tool_call" and e.data["name"] == "update_workflow" for e in events)
```

## 常见问题

### Q: Claude API 调用失败

检查：
1. `ANTHROPIC_API_KEY` 是否正确配置
2. 网络是否能访问 `api.anthropic.com`
3. API 配额是否充足

### Q: 日志读取为空

检查：
1. ComfyUI 是否正常运行
2. 子进程是否启动成功
3. 日志缓冲区是否被清空

### Q: 节点安装失败

检查：
1. Git 是否已安装
2. 网络是否能访问 GitHub
3. custom_nodes 目录是否有写权限

## 调试技巧

### 启用详细日志

```bash
LOG_LEVEL=DEBUG python main.py
```

### 查看 Agent 执行过程

在 `backend/service/claude_agent.py` 添加：

```python
import logging
logging.basicConfig(level=logging.DEBUG)
```

### 手动测试工具

```python
# Python REPL
from backend.service.claude_tools import get_current_workflow
result = get_current_workflow()
print(result)
```

## 下一步

完成基础验证后，参考以下文档继续开发：

- [数据模型](./data-model.md) - 了解数据结构
- [Claude Agent 合约](./contracts/claude-agent.md) - Agent 接口规范
- [MCP 工具合约](./contracts/mcp-tools.md) - 工具定义规范
- [子进程通信合约](./contracts/subprocess.md) - 进程间通信协议
