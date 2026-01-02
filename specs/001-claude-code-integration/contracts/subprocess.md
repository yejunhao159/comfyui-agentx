# Contract: 子进程通信合约

**Feature**: Claude Code 能力集成
**Date**: 2026-01-02
**Type**: Internal Protocol

## 概述

定义 ComfyUI 主进程与 Claude Agent 子进程之间的通信协议。

## 架构

```
┌─────────────────────────────────────────────────────────────┐
│                    ComfyUI 主进程                            │
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐     │
│  │  Web Server │    │ SubProcess  │    │   Log       │     │
│  │  (aiohttp)  │←──→│  Manager    │←──→│   Buffer    │     │
│  └─────────────┘    └──────┬──────┘    └─────────────┘     │
└────────────────────────────┼────────────────────────────────┘
                             │ stdin/stdout/stderr
                             ↓
┌─────────────────────────────────────────────────────────────┐
│                  Claude Agent 子进程                         │
│  ┌─────────────┐    ┌─────────────┐    ┌─────────────┐     │
│  │   Claude    │    │    Tool     │    │   Event     │     │
│  │   Client    │←──→│   Runner    │←──→│   Emitter   │     │
│  └─────────────┘    └─────────────┘    └─────────────┘     │
└─────────────────────────────────────────────────────────────┘
```

## SubprocessManager 类

### 生命周期管理

```python
class SubprocessManager:
    def __init__(
        self,
        max_log_lines: int = 1000,
        restart_on_crash: bool = True,
        health_check_interval: float = 30.0
    ):
        """
        初始化子进程管理器

        Args:
            max_log_lines: 日志缓冲区最大行数
            restart_on_crash: 崩溃后是否自动重启
            health_check_interval: 健康检查间隔（秒）
        """

    async def start(self) -> bool:
        """启动子进程"""

    async def stop(self) -> bool:
        """停止子进程"""

    async def restart(self) -> bool:
        """重启子进程"""

    def is_running(self) -> bool:
        """检查子进程是否运行中"""
```

### 日志捕获

```python
async def read_stdout(self) -> AsyncGenerator[str, None]:
    """
    读取子进程 stdout

    Yields:
        str: 日志行
    """

async def read_stderr(self) -> AsyncGenerator[str, None]:
    """
    读取子进程 stderr

    Yields:
        str: 错误日志行
    """

def get_recent_logs(
    self,
    lines: int = 100,
    level: str = None
) -> List[LogEntry]:
    """
    获取最近的日志

    Args:
        lines: 返回行数
        level: 过滤级别

    Returns:
        List[LogEntry]: 日志条目列表
    """
```

### 健康检查

```python
async def health_check(self) -> HealthStatus:
    """
    执行健康检查

    Returns:
        HealthStatus: {
            "healthy": bool,
            "uptime": float,
            "memory_mb": float,
            "cpu_percent": float,
            "last_activity": datetime
        }
    """
```

## 通信协议

### 消息格式

主进程与子进程之间通过 JSON Lines (JSONL) 格式通信：

```json
{"type": "request", "id": "req_001", "action": "invoke", "payload": {...}}
{"type": "response", "id": "req_001", "status": "success", "payload": {...}}
{"type": "event", "id": "evt_001", "name": "stream", "data": {...}}
{"type": "error", "id": "req_001", "code": "...", "message": "..."}
```

### 消息类型

#### Request (主进程 → 子进程)

```json
{
  "type": "request",
  "id": "req_xxx",
  "action": "invoke | cancel | status | shutdown",
  "payload": {
    "session_id": "string",
    "messages": [...],
    "tools": [...]
  }
}
```

#### Response (子进程 → 主进程)

```json
{
  "type": "response",
  "id": "req_xxx",
  "status": "success | error",
  "payload": {
    "result": {...}
  }
}
```

#### Event (子进程 → 主进程)

```json
{
  "type": "event",
  "id": "evt_xxx",
  "name": "stream | state | tool_call | tool_result | message",
  "data": {...}
}
```

### 通信序列

#### 正常执行流程

```
主进程                                子进程
   │                                    │
   │  {"type": "request", "action": "invoke", ...}
   │─────────────────────────────────────→
   │                                    │
   │  {"type": "event", "name": "state", "data": {"status": "running"}}
   │←─────────────────────────────────────
   │                                    │
   │  {"type": "event", "name": "stream", "data": {"text": "..."}}
   │←─────────────────────────────────────
   │                                    │
   │  {"type": "event", "name": "tool_call", "data": {...}}
   │←─────────────────────────────────────
   │                                    │
   │  {"type": "event", "name": "tool_result", "data": {...}}
   │←─────────────────────────────────────
   │                                    │
   │  {"type": "event", "name": "message", "data": {"finished": true}}
   │←─────────────────────────────────────
   │                                    │
   │  {"type": "response", "status": "success", ...}
   │←─────────────────────────────────────
   │                                    │
```

#### 取消执行流程

```
主进程                                子进程
   │                                    │
   │  {"type": "request", "action": "cancel", "id": "req_001"}
   │─────────────────────────────────────→
   │                                    │
   │  {"type": "event", "name": "state", "data": {"status": "cancelled"}}
   │←─────────────────────────────────────
   │                                    │
   │  {"type": "response", "id": "req_001", "status": "success"}
   │←─────────────────────────────────────
   │                                    │
```

## 错误处理

### 子进程崩溃

```python
async def _handle_crash(self):
    """处理子进程崩溃"""
    self.status = "crashed"
    self.crash_count += 1

    # 记录崩溃日志
    await self._log_crash()

    # 自动重启（如果启用）
    if self.restart_on_crash and self.crash_count < self.max_crash_retries:
        await asyncio.sleep(self.restart_delay * self.crash_count)  # 指数退避
        await self.restart()
```

### 通信超时

```python
async def send_request(
    self,
    action: str,
    payload: dict,
    timeout: float = 30.0
) -> dict:
    """
    发送请求并等待响应

    Args:
        action: 请求动作
        payload: 请求数据
        timeout: 超时时间（秒）

    Returns:
        dict: 响应数据

    Raises:
        TimeoutError: 请求超时
        CommunicationError: 通信错误
    """
```

## 环境变量

子进程继承以下环境变量：

| 变量 | 说明 |
|------|------|
| `ANTHROPIC_API_KEY` | Claude API Key |
| `COMFYUI_ROOT` | ComfyUI 安装目录 |
| `CUSTOM_NODES_PATH` | 自定义节点目录 |
| `SESSION_ID` | 当前会话 ID |
| `LOG_LEVEL` | 日志级别 |

## 资源限制

| 资源 | 限制 | 说明 |
|------|------|------|
| 内存 | 512MB | 超出时警告 |
| CPU | 50% | 单核占用上限 |
| 日志缓冲区 | 1000 行 | 超出时滚动删除 |
| 重启次数 | 3 次/小时 | 超出时停止重启 |

## 启动配置

```python
# 子进程启动参数
SUBPROCESS_CONFIG = {
    "python": sys.executable,
    "module": "backend.service.claude_agent",
    "args": ["--mode", "subprocess"],
    "env": {
        "PYTHONUNBUFFERED": "1",  # 禁用输出缓冲
        "PYTHONIOENCODING": "utf-8"
    },
    "stdin": asyncio.subprocess.PIPE,
    "stdout": asyncio.subprocess.PIPE,
    "stderr": asyncio.subprocess.PIPE
}
```
