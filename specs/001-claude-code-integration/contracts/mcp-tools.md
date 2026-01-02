# Contract: MCP 工具合约

**Feature**: Claude Code 能力集成
**Date**: 2026-01-02
**Type**: Tool Definitions

## 概述

定义 Claude Agent 可调用的 MCP 工具，包括复用的现有工具和新增工具。

## 现有工具（复用）

### 工作流操作

#### get_current_workflow

```python
@function_tool
def get_current_workflow() -> str:
    """
    获取当前 session 的工作流 JSON 数据

    Returns:
        str: 工作流 JSON 字符串，包含 nodes、links、extra 等
    """
```

#### update_workflow

```python
@function_tool
async def update_workflow(
    workflow_data: str,
    workflow_data_ui: str = None
) -> str:
    """
    更新当前工作流

    Args:
        workflow_data: API 格式的工作流 JSON
        workflow_data_ui: UI 格式的工作流 JSON（可选）

    Returns:
        str: JSON {"success": true, "id": version_id, "ext": [...]}
    """
```

#### remove_node

```python
@function_tool
async def remove_node(node_ids: list[str]) -> str:
    """
    从工作流中删除指定节点

    Args:
        node_ids: 要删除的节点 ID 列表

    Returns:
        str: 修改后的工作流 JSON
    """
```

### 节点查询

#### search_node_local

```python
@function_tool
async def search_node_local(
    node_class: str = "",
    keywords: list[str] = None,
    limit: int = 10
) -> str:
    """
    搜索本地已安装的节点

    Args:
        node_class: 节点类名（精确匹配优先）
        keywords: 关键词列表（模糊搜索）
        limit: 返回数量限制

    Returns:
        str: JSON [{"class_name", "score", "hit_params", "name", "display_name", "category"}]
    """
```

#### get_node_infos

```python
@function_tool
async def get_node_infos(node_class_list: list[str]) -> str:
    """
    批量获取节点详细信息

    Args:
        node_class_list: 节点类名列表

    Returns:
        str: JSON {"node_class": {"input": {...}, "output": [...], "description": "..."}}
    """
```

### 工作流执行

#### run_workflow

```python
@function_tool
async def run_workflow(workflow_data: dict = None) -> str:
    """
    执行工作流并获取结果

    Args:
        workflow_data: 工作流数据（可选，默认使用当前工作流）

    Returns:
        str: JSON {"success": true, "prompt_id": "...", "error": null}
    """
```

## 新增工具

### get_comfyui_logs

```python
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
```

**实现要点**:
1. 从 SubprocessManager 的日志缓冲区读取
2. 支持按级别过滤
3. 支持时间范围过滤
4. 自动截断过长的日志消息

### install_custom_node

```python
@function_tool
async def install_custom_node(
    repo_url: str,
    node_name: str = None
) -> str:
    """
    安装 ComfyUI 自定义节点

    执行 git clone 和 pip install 安装节点。

    Args:
        repo_url: GitHub 仓库 URL (e.g., "https://github.com/xxx/ComfyUI-xxx")
        node_name: 节点名称（可选，用于记录）

    Returns:
        str: JSON {"success": true, "install_path": "...", "message": "...", "requires_restart": true}

    Raises:
        ToolError: 安装失败时抛出

    Example:
        >>> install_custom_node("https://github.com/ltdrdata/ComfyUI-Manager")
        '{"success": true, "install_path": "/custom_nodes/ComfyUI-Manager", "requires_restart": true}'
    """
```

**实现要点**:
1. 验证 URL 格式和安全性
2. 执行 `git clone` 到 custom_nodes 目录
3. 检测并执行 `requirements.txt` 或 `install.py`
4. 记录安装日志到 NodeInstallLog 表
5. 安装后提示需要重启 ComfyUI

### search_missing_nodes

```python
@function_tool
async def search_missing_nodes(workflow_data: dict = None) -> str:
    """
    识别工作流中缺失的节点并搜索安装来源

    Args:
        workflow_data: 工作流数据（可选，默认使用当前工作流）

    Returns:
        str: JSON [{"node_class": "...", "status": "missing", "suggested_repo": "...", "confidence": 0.95}]

    Example:
        >>> search_missing_nodes()
        '[{"node_class": "IPAdapterPlus", "status": "missing", "suggested_repo": "https://github.com/cubiq/ComfyUI_IPAdapter_plus", "confidence": 0.98}]'
    """
```

**实现要点**:
1. 解析工作流中的所有 node_class
2. 与本地已安装节点对比
3. 查询节点数据库获取安装来源
4. 返回缺失节点列表和建议的仓库 URL

## 工具调用约定

### 参数验证

所有工具必须验证输入参数：

```python
def validate_repo_url(url: str) -> bool:
    """验证 Git 仓库 URL"""
    allowed_hosts = ["github.com", "gitlab.com", "gitee.com"]
    parsed = urlparse(url)
    return parsed.scheme in ["https", "http"] and parsed.netloc in allowed_hosts
```

### 错误处理

工具返回统一的错误格式：

```json
{
  "success": false,
  "error": {
    "code": "validation_error | execution_error | not_found",
    "message": "详细错误信息",
    "details": {}
  }
}
```

### 权限控制

| 工具 | 权限级别 | 说明 |
|------|---------|------|
| get_current_workflow | read | 只读 |
| search_node_local | read | 只读 |
| get_node_infos | read | 只读 |
| get_comfyui_logs | read | 只读 |
| update_workflow | write | 修改工作流 |
| remove_node | write | 修改工作流 |
| run_workflow | execute | 执行工作流 |
| install_custom_node | system | 系统操作 |

### 速率限制

| 工具 | 限制 | 说明 |
|------|------|------|
| install_custom_node | 5/分钟 | 防止频繁安装 |
| run_workflow | 10/分钟 | 防止频繁执行 |
| 其他 | 无限制 | - |

## 工具注册

```python
# 注册所有工具
CLAUDE_TOOLS = [
    # 复用现有工具
    get_current_workflow,
    update_workflow,
    remove_node,
    search_node_local,
    get_node_infos,
    run_workflow,
    # 新增工具
    get_comfyui_logs,
    install_custom_node,
    search_missing_nodes,
]
```
