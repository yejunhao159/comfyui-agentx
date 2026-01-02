# Research: Claude Code 能力集成

**Feature**: Claude Code 能力集成
**Date**: 2026-01-02
**Status**: Complete

## 研究目标

1. 分析 AgentX 架构精华，提取可复用的设计模式
2. 确定子进程嵌入的技术方案
3. 设计工具扩展策略
4. 评估与现有系统的集成复杂度

## AgentX 架构分析

### 核心设计理念

AgentX 采用 **事件驱动运行时 · 简单框架 · 最小化 UI · 即用门户** 的设计哲学。

### 四层架构

```
┌─────────────────────────────────────────────────────────┐
│                    Client Layer                          │
│  WebSocket 连接 ← → React UI                             │
└─────────────────────────────────────────────────────────┘
                           ↑↓
┌─────────────────────────────────────────────────────────┐
│                  Communication Hub                       │
│  RxJS Pub/Sub Event Bus (SystemBus)                     │
└─────────────────────────────────────────────────────────┘
                           ↑↓
┌─────────────────────────────────────────────────────────┐
│                    Runtime Layer                         │
│  Persistence · Container · WebSocket Handler            │
└─────────────────────────────────────────────────────────┘
                           ↑↓
┌─────────────────────────────────────────────────────────┐
│                    Agent Layer                           │
│  AgentEngine (4-tier event emissions)                   │
│  Stream → State → Message → Turn                        │
└─────────────────────────────────────────────────────────┘
                           ↑↓
┌─────────────────────────────────────────────────────────┐
│                  Environment Layer                       │
│  LLM Provider (Claude SDK) · Sandbox · MCP Servers      │
└─────────────────────────────────────────────────────────┘
```

### 事件驱动模式

**事件流向**:
- 输入: Client → WebSocket → Bus → Claude SDK
- 输出: SDK → Bus → AgentEngine → Bus → Client

**四层事件系统**:
| 事件类型 | 用途 | 触发时机 |
|---------|------|---------|
| Stream | 流式文本片段 | LLM 输出 token |
| State | Agent 状态变更 | 工具调用、等待 |
| Message | 完整消息 | 消息完成 |
| Turn | 对话轮次 | 用户/助手轮换 |

### MCP 工具集成

AgentX 通过 MCP (Model Context Protocol) 扩展 Agent 能力：

```javascript
mcpServers: {
  filesystem: {
    command: "npx",
    args: ["-y", "@anthropic/mcp-server-filesystem", "/tmp"]
  }
}
```

## 现有系统分析

### ComfyUI-Copilot 现有架构

当前系统已具备：

1. **MCP 客户端** (`mcp_client.py`)
   - 使用 `MCPServerSse` 连接本地和远程 MCP 服务
   - 支持工具调用和 handoff

2. **Agent 系统** (`agent_factory.py`)
   - 基于 openai-agents 框架
   - 支持多 Agent 协作 (Workflow Rewrite, Debug, Link, Parameter)

3. **工具集** (`workflow_rewrite_tools.py`)
   - 14 个现有工具（工作流读写、节点搜索、参数操作等）
   - 使用 `@function_tool` 装饰器

4. **流式响应** (`conversation_api.py`)
   - 基于 aiohttp StreamResponse
   - JSONL 格式输出

### 可复用组件

| 组件 | 文件 | 复用策略 |
|------|------|---------|
| 工作流操作工具 | `workflow_rewrite_tools.py` | 直接复用 |
| ComfyUI 网关 | `comfy_gateway.py` | 直接复用 |
| 请求上下文 | `request_context.py` | 直接复用 |
| 检查点机制 | `workflow_table.py` | 直接复用 |
| 流式响应 | `conversation_api.py` | 扩展 |

### 需要新增的能力

| 能力 | 优先级 | 说明 |
|------|--------|------|
| 日志读取 | P1 | 读取 ComfyUI stdout/stderr |
| 节点安装 | P2 | git clone + pip install |
| 子进程管理 | P1 | 启动/停止/监控子进程 |

## 技术方案决策

### 子进程嵌入 vs 独立服务

根据 spec.md 的澄清，选择 **子进程嵌入** 方案：

**优势**:
- 用户体验最简单（一键启动）
- 日志打通更自然（直接捕获 stdout/stderr）
- Claude 能更好操控 ComfyUI（同一环境）
- 符合 ComfyUI 插件生态习惯

**实现方式**:
```python
# ComfyUI 启动时自动拉起子进程
class SubprocessManager:
    def __init__(self):
        self.process = None
        self.log_buffer = []

    async def start(self):
        # 启动 Claude Agent 子进程
        self.process = await asyncio.create_subprocess_exec(
            sys.executable, '-m', 'backend.service.claude_agent',
            stdout=asyncio.subprocess.PIPE,
            stderr=asyncio.subprocess.PIPE
        )

    async def read_logs(self) -> List[str]:
        # 读取子进程输出
        return self.log_buffer
```

### 事件驱动模式适配

借鉴 AgentX 的 4 层事件系统，适配到现有 SSE 响应：

```python
class ClaudeAgentEvent:
    type: Literal["stream", "state", "message", "turn"]
    data: Any
    timestamp: float

# 映射到现有 ChatResponse
def to_chat_response(event: ClaudeAgentEvent) -> ChatResponse:
    if event.type == "stream":
        return ChatResponse(text=event.data, finished=False)
    elif event.type == "message":
        return ChatResponse(text=event.data, finished=True, ext=...)
```

### 工具扩展策略

新增工具遵循现有 `@function_tool` 模式：

```python
@function_tool
async def get_comfyui_logs(lines: int = 100) -> str:
    """获取 ComfyUI 最近的日志输出"""
    # 从子进程管理器读取日志
    pass

@function_tool
async def install_custom_node(repo_url: str) -> str:
    """安装自定义节点（git clone + pip install）"""
    # 执行节点安装
    pass
```

## 风险评估

| 风险 | 影响 | 缓解措施 |
|------|------|---------|
| 子进程崩溃 | 高 | 添加健康检查和自动重启 |
| 日志缓冲区溢出 | 中 | 设置最大行数限制，滚动删除 |
| 节点安装失败 | 中 | 提供详细错误信息，支持手动重试 |
| Claude API 限流 | 中 | 添加重试和退避机制 |

## 结论

1. **架构决策**: 采用子进程嵌入，借鉴 AgentX 事件驱动模式
2. **复用策略**: 最大化复用现有 14 个 MCP 工具
3. **扩展点**: 新增日志读取和节点安装 2 个工具
4. **集成复杂度**: 中等，主要工作在子进程管理和日志打通

## 参考资料

- [AgentX GitHub](https://github.com/Deepractice/AgentX)
- [MCP Protocol](https://github.com/anthropics/mcp)
- [Claude API Documentation](https://docs.anthropic.com/)
