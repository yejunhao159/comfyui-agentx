# Contract: Claude Agent 接口

**Feature**: Claude Code 能力集成
**Date**: 2026-01-02
**Type**: Internal API

## 概述

定义 Claude Agent 的核心接口，包括初始化、执行和事件处理。

## ClaudeAgent 类

### 初始化

```python
class ClaudeAgent:
    def __init__(
        self,
        api_key: str,
        model: str = "claude-sonnet-4-20250514",
        tools: List[Tool] = None,
        max_turns: int = 10
    ):
        """
        初始化 Claude Agent

        Args:
            api_key: Anthropic API Key
            model: 模型名称
            tools: 可用工具列表
            max_turns: 最大对话轮次
        """
```

### 执行方法

```python
async def invoke(
    self,
    messages: List[Message],
    session_id: str,
    stream: bool = True
) -> AsyncGenerator[ClaudeAgentEvent, None]:
    """
    执行 Agent

    Args:
        messages: 对话消息列表
        session_id: 会话 ID
        stream: 是否流式输出

    Yields:
        ClaudeAgentEvent: 事件对象

    Raises:
        AgentError: Agent 执行错误
        RateLimitError: API 限流
        AuthenticationError: 认证失败
    """
```

### 状态查询

```python
def get_status(self) -> AgentStatus:
    """
    获取 Agent 当前状态

    Returns:
        AgentStatus: 包含 status, tool_calls_count, tokens_used
    """

async def cancel(self) -> bool:
    """
    取消当前执行

    Returns:
        bool: 是否成功取消
    """
```

## 事件类型

### ClaudeAgentEvent

```python
@dataclass
class ClaudeAgentEvent:
    type: Literal["stream", "state", "message", "tool_call", "tool_result", "error"]
    data: Any
    timestamp: float = field(default_factory=time.time)

# 事件类型详情
StreamEvent = ClaudeAgentEvent(type="stream", data={"text": "...", "delta": "..."})
StateEvent = ClaudeAgentEvent(type="state", data={"status": "running|waiting|idle"})
MessageEvent = ClaudeAgentEvent(type="message", data={"content": "...", "finished": True})
ToolCallEvent = ClaudeAgentEvent(type="tool_call", data={"name": "...", "args": {...}})
ToolResultEvent = ClaudeAgentEvent(type="tool_result", data={"name": "...", "result": ...})
ErrorEvent = ClaudeAgentEvent(type="error", data={"code": "...", "message": "..."})
```

### 状态机

```
           ┌─────────────────┐
           │      idle       │
           └────────┬────────┘
                    │ invoke()
                    ↓
           ┌─────────────────┐
      ┌────│    running      │────┐
      │    └────────┬────────┘    │
      │             │             │
      │ tool_call   │             │ error
      ↓             │             ↓
┌──────────┐        │      ┌──────────┐
│ waiting  │        │      │  error   │
└────┬─────┘        │      └────┬─────┘
     │              │           │
     │ tool_result  │           │ reset()
     └──────────────┴───────────┘
                    │
                    │ complete
                    ↓
           ┌─────────────────┐
           │      idle       │
           └─────────────────┘
```

## HTTP API

### POST /api/claude/invoke

执行 Claude Agent 调试。

**Request**:
```json
{
  "session_id": "string",
  "action": "debug | modify | install",
  "prompt": "string (optional)",
  "workflow_checkpoint_id": "string (optional)"
}
```

**Response** (SSE Stream):
```json
{"event": "stream", "data": {"text": "正在分析工作流...", "delta": "正在"}}
{"event": "tool_call", "data": {"name": "get_current_workflow", "args": {}}}
{"event": "tool_result", "data": {"name": "get_current_workflow", "result": {...}}}
{"event": "message", "data": {"content": "分析完成", "finished": true, "ext": [...]}}
```

**Error Response**:
```json
{"event": "error", "data": {"code": "rate_limit", "message": "API rate limit exceeded"}}
```

### GET /api/claude/status

获取 Agent 状态。

**Response**:
```json
{
  "status": "idle | running | error",
  "session_id": "string",
  "tool_calls_count": 5,
  "tokens_used": 1500,
  "last_error": null
}
```

### POST /api/claude/cancel

取消当前执行。

**Response**:
```json
{
  "success": true,
  "message": "Agent execution cancelled"
}
```

## 错误代码

| 代码 | HTTP 状态 | 说明 |
|------|----------|------|
| `authentication_error` | 401 | API Key 无效 |
| `rate_limit` | 429 | API 限流 |
| `agent_busy` | 409 | Agent 正在执行 |
| `tool_error` | 500 | 工具执行失败 |
| `timeout` | 504 | 执行超时 |
| `cancelled` | 499 | 用户取消 |

## 使用示例

```python
# 初始化
agent = ClaudeAgent(
    api_key=os.getenv("ANTHROPIC_API_KEY"),
    tools=[
        get_current_workflow,
        update_workflow,
        get_comfyui_logs,
        install_custom_node
    ]
)

# 执行调试
async for event in agent.invoke(messages, session_id):
    if event.type == "stream":
        yield ChatResponse(text=event.data["text"], finished=False)
    elif event.type == "message":
        yield ChatResponse(text=event.data["content"], finished=True, ext=event.data.get("ext"))
    elif event.type == "error":
        raise AgentError(event.data["message"])
```
