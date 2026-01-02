# Data Model: Claude Code 能力集成

**Feature**: Claude Code 能力集成
**Date**: 2026-01-02

## 概述

本文档定义 Claude Code 集成所需的数据模型，包括新增实体和对现有实体的扩展。

## 实体关系图

```
┌─────────────────┐     ┌─────────────────┐
│ WorkflowVersion │────<│     Session     │
│   (existing)    │     │   (existing)    │
└─────────────────┘     └────────┬────────┘
                                 │
                                 │ 1:N
                                 ↓
┌─────────────────┐     ┌─────────────────┐
│  ClaudeSession  │────<│    LogEntry     │
│     (new)       │     │     (new)       │
└────────┬────────┘     └─────────────────┘
         │
         │ 1:N
         ↓
┌─────────────────┐
│ NodeInstallLog  │
│     (new)       │
└─────────────────┘
```

## 新增实体

### ClaudeSession

Claude Agent 会话状态，跟踪 Agent 执行过程。

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | INTEGER | PK, AUTO | 主键 |
| session_id | VARCHAR(255) | FK, NOT NULL | 关联用户会话 |
| status | VARCHAR(50) | NOT NULL | 状态: idle/running/error |
| started_at | DATETIME | | 开始时间 |
| finished_at | DATETIME | | 结束时间 |
| tool_calls_count | INTEGER | DEFAULT 0 | 工具调用次数 |
| tokens_used | INTEGER | DEFAULT 0 | Token 使用量 |
| last_error | TEXT | | 最后错误信息 |
| created_at | DATETIME | NOT NULL | 创建时间 |

**索引**:
- `idx_claude_session_session_id` ON (session_id)
- `idx_claude_session_status` ON (status)

### LogEntry

ComfyUI 日志条目，存储捕获的日志用于分析。

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | INTEGER | PK, AUTO | 主键 |
| session_id | VARCHAR(255) | NOT NULL | 关联会话 |
| level | VARCHAR(20) | NOT NULL | 级别: DEBUG/INFO/WARNING/ERROR |
| source | VARCHAR(50) | NOT NULL | 来源: comfyui/agent/system |
| message | TEXT | NOT NULL | 日志内容 |
| timestamp | DATETIME | NOT NULL | 时间戳 |
| metadata | TEXT | | JSON 格式的额外数据 |

**索引**:
- `idx_log_entry_session_id` ON (session_id)
- `idx_log_entry_level` ON (level)
- `idx_log_entry_timestamp` ON (timestamp)

**清理策略**: 保留最近 1000 条日志，超出部分自动删除。

### NodeInstallLog

节点安装记录，跟踪安装历史和状态。

| 字段 | 类型 | 约束 | 说明 |
|------|------|------|------|
| id | INTEGER | PK, AUTO | 主键 |
| session_id | VARCHAR(255) | NOT NULL | 发起安装的会话 |
| node_name | VARCHAR(255) | NOT NULL | 节点名称 |
| repo_url | VARCHAR(500) | NOT NULL | Git 仓库 URL |
| install_path | VARCHAR(500) | | 安装路径 |
| status | VARCHAR(50) | NOT NULL | 状态: pending/installing/success/failed |
| error_message | TEXT | | 失败原因 |
| started_at | DATETIME | NOT NULL | 开始时间 |
| finished_at | DATETIME | | 完成时间 |
| created_at | DATETIME | NOT NULL | 创建时间 |

**索引**:
- `idx_node_install_session_id` ON (session_id)
- `idx_node_install_status` ON (status)
- `idx_node_install_node_name` ON (node_name)

## 扩展现有实体

### WorkflowVersion (扩展 attributes 字段)

现有 `attributes` 字段为 JSON 格式，新增以下属性：

```json
{
  "checkpoint_type": "debug_start | debug_complete | user_message | workflow_rewrite | claude_auto_fix",
  "timestamp": 1704153600,
  "message_id": "msg_xxx",
  "claude_session_id": 123,
  "fix_description": "自动修复: 补全 VAE 连接",
  "tool_calls": ["get_current_workflow", "update_workflow"]
}
```

新增 `checkpoint_type`:
- `claude_auto_fix`: Claude Agent 自动修复创建的检查点

新增属性:
- `claude_session_id`: 关联的 Claude 会话 ID
- `fix_description`: 修复描述
- `tool_calls`: 本次修复使用的工具列表

## 数据流

### 工作流调试流程

```
1. 用户点击调试
   ↓
2. 创建 ClaudeSession (status=running)
   ↓
3. 创建 WorkflowVersion 检查点 (checkpoint_type=debug_start)
   ↓
4. Claude Agent 执行
   ├─ 读取日志 → LogEntry
   ├─ 分析错误
   └─ 修复工作流 → WorkflowVersion (checkpoint_type=claude_auto_fix)
   ↓
5. 更新 ClaudeSession (status=idle, tool_calls_count++)
```

### 节点安装流程

```
1. Claude Agent 识别缺失节点
   ↓
2. 创建 NodeInstallLog (status=pending)
   ↓
3. 执行 git clone
   ├─ 成功 → 执行 pip install
   └─ 失败 → 更新 NodeInstallLog (status=failed)
   ↓
4. 更新 NodeInstallLog (status=success/failed)
   ↓
5. 记录到 LogEntry
```

## SQLAlchemy 模型定义

```python
# backend/dao/claude_tables.py

from sqlalchemy import Column, Integer, String, Text, DateTime, ForeignKey
from sqlalchemy.ext.declarative import declarative_base
from datetime import datetime

Base = declarative_base()

class ClaudeSession(Base):
    __tablename__ = 'claude_session'

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(255), nullable=False, index=True)
    status = Column(String(50), nullable=False, default='idle')
    started_at = Column(DateTime)
    finished_at = Column(DateTime)
    tool_calls_count = Column(Integer, default=0)
    tokens_used = Column(Integer, default=0)
    last_error = Column(Text)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)

class LogEntry(Base):
    __tablename__ = 'log_entry'

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(255), nullable=False, index=True)
    level = Column(String(20), nullable=False, index=True)
    source = Column(String(50), nullable=False)
    message = Column(Text, nullable=False)
    timestamp = Column(DateTime, nullable=False, index=True)
    metadata = Column(Text)  # JSON

class NodeInstallLog(Base):
    __tablename__ = 'node_install_log'

    id = Column(Integer, primary_key=True, autoincrement=True)
    session_id = Column(String(255), nullable=False, index=True)
    node_name = Column(String(255), nullable=False, index=True)
    repo_url = Column(String(500), nullable=False)
    install_path = Column(String(500))
    status = Column(String(50), nullable=False, default='pending')
    error_message = Column(Text)
    started_at = Column(DateTime, nullable=False)
    finished_at = Column(DateTime)
    created_at = Column(DateTime, nullable=False, default=datetime.utcnow)
```

## 迁移策略

1. **向后兼容**: 新增表不影响现有功能
2. **渐进迁移**: 使用 SQLAlchemy 的 `create_all()` 自动创建新表
3. **数据清理**: 定期清理过期的 LogEntry 记录

```python
# 迁移脚本示例
def migrate_v1():
    """添加 Claude 集成相关表"""
    Base.metadata.create_all(engine)

    # 清理旧日志
    LogEntry.query.filter(
        LogEntry.timestamp < datetime.utcnow() - timedelta(days=7)
    ).delete()
```
