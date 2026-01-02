"""
ComfyUI 日志读取工具

提供读取 ComfyUI 日志的功能，用于调试和错误分析。
"""

import json
import sys
import io
from typing import List, Dict, Any, Optional
from datetime import datetime
from agents.tool import function_tool

# 日志缓冲区 (简化实现，实际使用时可以从文件或进程读取)
_log_buffer: List[Dict[str, Any]] = []
_max_log_lines = 1000


def _capture_stdout():
    """捕获 stdout 输出到日志缓冲区 (可选功能)"""
    # 这是一个示例实现，实际使用时需要根据 ComfyUI 的日志机制调整
    pass


def add_log_entry(level: str, source: str, message: str, metadata: Optional[Dict] = None):
    """
    添加日志条目到缓冲区

    Args:
        level: 日志级别 (DEBUG/INFO/WARNING/ERROR)
        source: 日志来源 (comfyui/agent/system)
        message: 日志内容
        metadata: 额外元数据
    """
    global _log_buffer

    entry = {
        "timestamp": datetime.now().isoformat(),
        "level": level.upper(),
        "source": source,
        "message": message,
        "metadata": metadata or {}
    }

    _log_buffer.append(entry)

    # 保持缓冲区大小限制
    if len(_log_buffer) > _max_log_lines:
        _log_buffer = _log_buffer[-_max_log_lines:]


@function_tool
async def get_comfyui_logs(
    lines: int = 100,
    level: str = None,
    since: str = None
) -> str:
    """
    获取 ComfyUI 日志输出

    用于分析执行错误、追踪问题根因。

    Args:
        lines: 返回的日志行数（默认 100，最大 1000）
        level: 过滤日志级别 (DEBUG/INFO/WARNING/ERROR)
        since: 起始时间戳 (ISO 8601 格式)

    Returns:
        str: JSON [{"timestamp", "level", "source", "message"}]

    Example:
        >>> get_comfyui_logs(lines=50, level="ERROR")
        '[{"timestamp": "2026-01-02T10:00:00", "level": "ERROR", "source": "comfyui", "message": "Cannot find model..."}]'
    """
    try:
        # 限制行数
        lines = max(1, min(int(lines), 1000))

        # 获取日志
        logs = _log_buffer.copy()

        # 过滤级别
        if level:
            level_upper = level.upper()
            logs = [log for log in logs if log["level"] == level_upper]

        # 过滤时间
        if since:
            try:
                since_dt = datetime.fromisoformat(since)
                logs = [
                    log for log in logs
                    if datetime.fromisoformat(log["timestamp"]) >= since_dt
                ]
            except ValueError:
                pass  # 忽略无效的时间格式

        # 取最后 N 行
        logs = logs[-lines:]

        # 截断过长的消息
        for log in logs:
            if len(log["message"]) > 500:
                log["message"] = log["message"][:500] + "..."

        return json.dumps(logs, ensure_ascii=False)

    except Exception as e:
        return json.dumps({
            "error": f"Failed to read logs: {str(e)}"
        })


# 测试用：添加一些示例日志
def _init_sample_logs():
    """初始化一些示例日志（用于测试）"""
    add_log_entry("INFO", "comfyui", "ComfyUI started successfully")
    add_log_entry("DEBUG", "comfyui", "Loading models from checkpoints/")
    add_log_entry("INFO", "comfyui", "Found 5 checkpoint files")
    add_log_entry("WARNING", "comfyui", "Model 'sdxl_base.safetensors' is large, may take time to load")
    add_log_entry("ERROR", "comfyui", "Failed to load model: File not found")


# 自动初始化示例日志（首次导入时）
if not _log_buffer:
    _init_sample_logs()
