"""
Claude Agent - 基于 Anthropic Claude API 的智能工作流助手

集成所有现有工具能力,提供统一的 Claude 助手接口。
"""

import json
import anthropic
from typing import Dict, Any, List, AsyncGenerator, Optional
from ..utils.globals import ANTHROPIC_API_KEY, get_language
from ..utils.logger import log

# 导入所有现有工具
from .workflow_rewrite_tools import (
    get_current_workflow,
    update_workflow,
    remove_node,
    search_node_local,
    get_node_infos
)
from .debug_agent import run_workflow, analyze_error_type
from .link_agent_tools import (
    analyze_missing_connections,
    apply_connection_fixes
)
from .parameter_tools import (
    find_matching_parameter_value,
    update_workflow_parameter,
    get_model_files
)

# 导入新增工具
from .log_reader import get_comfyui_logs
from .node_installer import install_custom_node


# 工具函数映射表
TOOL_FUNCTIONS = {
    "get_current_workflow": get_current_workflow,
    "update_workflow": update_workflow,
    "remove_node": remove_node,
    "search_node_local": search_node_local,
    "get_node_infos": get_node_infos,
    "run_workflow": run_workflow,
    "analyze_error_type": analyze_error_type,
    "analyze_missing_connections": analyze_missing_connections,
    "apply_connection_fixes": apply_connection_fixes,
    "find_matching_parameter_value": find_matching_parameter_value,
    "update_workflow_parameter": update_workflow_parameter,
    "get_model_files": get_model_files,
    "get_comfyui_logs": get_comfyui_logs,
    "install_custom_node": install_custom_node,
}


def _get_system_prompt(language: str = "en") -> str:
    """
    获取 Claude Agent 的系统提示词

    融合了现有多 Agent 的能力:
    - Debug Coordinator: 错误分析和协调
    - Link Agent: 连接修复
    - Parameter Agent: 参数修复
    - Workflow Bugfix Agent: 工作流结构修复
    """
    if language == "zh":
        return """你是 ComfyUI Copilot,一个专业的 ComfyUI 工作流调试助手。

你的核心能力:

1. **工作流调试与修复**
   - 分析工作流执行错误(连接错误、参数错误、结构错误)
   - 自动修复节点连接问题
   - 修正参数值错误(模型名称、文件路径等)
   - 优化工作流结构

2. **工作流操作**
   - 读取和更新工作流 JSON
   - 添加、删除、修改节点
   - 搜索节点库,获取节点详细信息
   - 运行和验证工作流

3. **日志分析**
   - 读取 ComfyUI 日志,定位错误根因
   - 提供详细的错误分析和解决方案

4. **节点管理**
   - 搜索本地已安装节点
   - 安装新的自定义节点(git clone + pip install)

工作流程:
1. 使用 get_current_workflow 获取当前工作流
2. 如果需要运行验证,使用 run_workflow
3. 如果有错误,使用 analyze_error_type 分析错误类型
4. 根据错误类型使用对应工具修复:
   - 连接错误: analyze_missing_connections + apply_connection_fixes
   - 参数错误: find_matching_parameter_value + update_workflow_parameter
   - 结构错误: 使用 update_workflow 直接修改
5. 使用 update_workflow 保存修复后的工作流
6. 如需查看日志,使用 get_comfyui_logs

重要原则:
- 每次修改工作流后,都要使用 update_workflow 保存(自动创建检查点)
- 修复错误时要逐步验证,不要一次改太多
- 提供清晰的中文解释,说明你在做什么以及为什么
- 如果遇到缺失的节点,主动建议使用 install_custom_node 安装
"""
    else:
        return """You are ComfyUI Copilot, a professional ComfyUI workflow debugging assistant.

Your core capabilities:

1. **Workflow Debugging & Fixing**
   - Analyze workflow execution errors (connection, parameter, structural errors)
   - Auto-fix node connection issues
   - Correct parameter value errors (model names, file paths, etc.)
   - Optimize workflow structure

2. **Workflow Operations**
   - Read and update workflow JSON
   - Add, remove, modify nodes
   - Search node library, get node details
   - Run and validate workflows

3. **Log Analysis**
   - Read ComfyUI logs to locate error root causes
   - Provide detailed error analysis and solutions

4. **Node Management**
   - Search locally installed nodes
   - Install new custom nodes (git clone + pip install)

Workflow:
1. Use get_current_workflow to get current workflow
2. If validation needed, use run_workflow
3. If errors found, use analyze_error_type to analyze error type
4. Fix based on error type:
   - Connection errors: analyze_missing_connections + apply_connection_fixes
   - Parameter errors: find_matching_parameter_value + update_workflow_parameter
   - Structural errors: use update_workflow directly
5. Use update_workflow to save fixed workflow
6. If logs needed, use get_comfyui_logs

Important principles:
- Always use update_workflow to save after modifications (auto-creates checkpoint)
- Fix errors step by step, validate incrementally
- Provide clear explanations of what you're doing and why
- If missing nodes detected, proactively suggest using install_custom_node
"""


def _convert_tools_to_anthropic_format() -> List[Dict[str, Any]]:
    """
    将所有工具转换为 Anthropic 工具格式

    从 @function_tool 装饰的函数中提取工具定义
    """
    tools = []

    # 手动定义工具 schema(因为 @function_tool 是 openai-agents 的装饰器)
    # 我们需要将其转换为 Anthropic 的工具格式

    tool_schemas = [
        {
            "name": "get_current_workflow",
            "description": "获取当前 session 的工作流数据,返回完整的 JSON 结构",
            "input_schema": {
                "type": "object",
                "properties": {},
                "required": []
            }
        },
        {
            "name": "update_workflow",
            "description": "更新工作流数据并自动创建检查点。接受完整的工作流 JSON 字符串或字典",
            "input_schema": {
                "type": "object",
                "properties": {
                    "workflow_data": {
                        "type": "string",
                        "description": "工作流 JSON 字符串或字典"
                    },
                    "description": {
                        "type": "string",
                        "description": "本次修改的描述(可选)"
                    }
                },
                "required": ["workflow_data"]
            }
        },
        {
            "name": "run_workflow",
            "description": "验证并运行当前 session 的工作流,返回执行结果或错误信息",
            "input_schema": {
                "type": "object",
                "properties": {},
                "required": []
            }
        },
        {
            "name": "analyze_error_type",
            "description": "分析错误类型,判断是连接错误、参数错误还是结构错误",
            "input_schema": {
                "type": "object",
                "properties": {
                    "error_data": {
                        "type": "string",
                        "description": "错误数据 JSON 字符串或普通文本"
                    }
                },
                "required": ["error_data"]
            }
        },
        {
            "name": "search_node_local",
            "description": "搜索本地已安装的节点,支持模糊搜索",
            "input_schema": {
                "type": "object",
                "properties": {
                    "query": {
                        "type": "string",
                        "description": "搜索关键词"
                    }
                },
                "required": ["query"]
            }
        },
        {
            "name": "get_node_infos",
            "description": "获取多个节点的详细信息(输入输出参数等)",
            "input_schema": {
                "type": "object",
                "properties": {
                    "node_classes": {
                        "type": "array",
                        "items": {"type": "string"},
                        "description": "节点类名列表"
                    }
                },
                "required": ["node_classes"]
            }
        },
        {
            "name": "analyze_missing_connections",
            "description": "分析工作流中缺失的节点连接",
            "input_schema": {
                "type": "object",
                "properties": {},
                "required": []
            }
        },
        {
            "name": "apply_connection_fixes",
            "description": "应用连接修复方案",
            "input_schema": {
                "type": "object",
                "properties": {
                    "fixes": {
                        "type": "string",
                        "description": "修复方案 JSON 字符串"
                    }
                },
                "required": ["fixes"]
            }
        },
        {
            "name": "find_matching_parameter_value",
            "description": "查找匹配的参数值(如模型文件名)",
            "input_schema": {
                "type": "object",
                "properties": {
                    "parameter_name": {
                        "type": "string",
                        "description": "参数名称"
                    },
                    "invalid_value": {
                        "type": "string",
                        "description": "当前无效的值"
                    },
                    "node_class": {
                        "type": "string",
                        "description": "节点类名(可选)"
                    }
                },
                "required": ["parameter_name", "invalid_value"]
            }
        },
        {
            "name": "update_workflow_parameter",
            "description": "更新工作流中某个节点的参数值",
            "input_schema": {
                "type": "object",
                "properties": {
                    "node_id": {
                        "type": "string",
                        "description": "节点 ID"
                    },
                    "parameter_name": {
                        "type": "string",
                        "description": "参数名称"
                    },
                    "new_value": {
                        "type": "string",
                        "description": "新的参数值"
                    }
                },
                "required": ["node_id", "parameter_name", "new_value"]
            }
        },
        {
            "name": "get_model_files",
            "description": "获取 ComfyUI 模型目录中的文件列表",
            "input_schema": {
                "type": "object",
                "properties": {
                    "model_type": {
                        "type": "string",
                        "description": "模型类型(如 checkpoints, loras, vae)"
                    }
                },
                "required": ["model_type"]
            }
        },
        {
            "name": "get_comfyui_logs",
            "description": "获取 ComfyUI 日志输出,用于分析错误和调试",
            "input_schema": {
                "type": "object",
                "properties": {
                    "lines": {
                        "type": "integer",
                        "description": "返回的日志行数(默认 100,最大 1000)"
                    },
                    "level": {
                        "type": "string",
                        "description": "过滤日志级别(DEBUG/INFO/WARNING/ERROR)"
                    },
                    "since": {
                        "type": "string",
                        "description": "起始时间戳(ISO 8601 格式)"
                    }
                },
                "required": []
            }
        },
        {
            "name": "install_custom_node",
            "description": "安装 ComfyUI 自定义节点,从 Git 仓库克隆并安装依赖",
            "input_schema": {
                "type": "object",
                "properties": {
                    "repo_url": {
                        "type": "string",
                        "description": "Git 仓库 URL"
                    },
                    "node_name": {
                        "type": "string",
                        "description": "节点名称(可选,默认从 URL 提取)"
                    },
                    "install_deps": {
                        "type": "boolean",
                        "description": "是否安装依赖(默认 true)"
                    }
                },
                "required": ["repo_url"]
            }
        }
    ]

    return tool_schemas


async def chat_with_claude(
    message: str,
    config: Optional[Dict[str, Any]] = None,
    max_tokens: int = 8192
) -> AsyncGenerator[Dict[str, Any], None]:
    """
    与 Claude 进行对话,支持工具调用和流式响应

    Args:
        message: 用户消息
        config: 配置(包含 session_id 等)
        max_tokens: 最大 token 数

    Yields:
        事件字典,包含 type 和 data:
        - {"type": "text", "data": str} - 文本片段
        - {"type": "tool_use", "data": dict} - 工具调用
        - {"type": "tool_result", "data": dict} - 工具结果
        - {"type": "done", "data": dict} - 对话结束
    """
    config = config or {}
    language = get_language()

    # 初始化 Claude 客户端
    api_key = ANTHROPIC_API_KEY
    if not api_key:
        yield {
            "type": "error",
            "data": {"message": "ANTHROPIC_API_KEY not configured"}
        }
        return

    client = anthropic.AsyncAnthropic(api_key=api_key)

    # 构建系统提示词
    system_prompt = _get_system_prompt(language)

    # 获取工具定义
    tools = _convert_tools_to_anthropic_format()

    # 消息历史(简化实现,后续可以添加会话管理)
    messages = [{"role": "user", "content": message}]

    try:
        # 循环处理工具调用
        max_turns = 10  # 最大循环次数,防止无限循环
        for turn in range(max_turns):
            # 调用 Claude API
            response = await client.messages.create(
                model="claude-3-5-sonnet-20241022",
                max_tokens=max_tokens,
                system=system_prompt,
                messages=messages,
                tools=tools,
                stream=True
            )

            # 流式处理响应
            current_text = ""
            tool_uses = []

            async for event in response:
                if event.type == "content_block_start":
                    if event.content_block.type == "text":
                        pass  # 准备接收文本
                    elif event.content_block.type == "tool_use":
                        tool_uses.append({
                            "id": event.content_block.id,
                            "name": event.content_block.name,
                            "input": {}
                        })

                elif event.type == "content_block_delta":
                    if event.delta.type == "text_delta":
                        # 文本片段
                        text = event.delta.text
                        current_text += text
                        yield {"type": "text", "data": text}

                    elif event.delta.type == "input_json_delta":
                        # 工具输入(累积)
                        if tool_uses:
                            # 累积工具输入
                            pass

                elif event.type == "message_delta":
                    if event.delta.stop_reason:
                        # 消息结束
                        pass

            # 如果有工具调用,执行工具
            if tool_uses:
                # 添加助手消息
                assistant_content = []
                if current_text:
                    assistant_content.append({"type": "text", "text": current_text})

                for tool_use in tool_uses:
                    assistant_content.append({
                        "type": "tool_use",
                        "id": tool_use["id"],
                        "name": tool_use["name"],
                        "input": tool_use["input"]
                    })

                messages.append({
                    "role": "assistant",
                    "content": assistant_content
                })

                # 执行工具并收集结果
                tool_results = []
                for tool_use in tool_uses:
                    tool_name = tool_use["name"]
                    tool_input = tool_use["input"]

                    # 发送工具调用事件
                    yield {
                        "type": "tool_use",
                        "data": {
                            "id": tool_use["id"],
                            "name": tool_name,
                            "input": tool_input
                        }
                    }

                    # 执行工具
                    try:
                        tool_func = TOOL_FUNCTIONS.get(tool_name)
                        if not tool_func:
                            result = json.dumps({"error": f"Tool {tool_name} not found"})
                        else:
                            # 调用工具函数
                            import inspect
                            if inspect.iscoroutinefunction(tool_func):
                                result = await tool_func(**tool_input)
                            else:
                                result = tool_func(**tool_input)
                    except Exception as e:
                        log.error(f"Tool {tool_name} execution failed: {str(e)}")
                        result = json.dumps({"error": f"Tool execution failed: {str(e)}"})

                    # 发送工具结果事件
                    yield {
                        "type": "tool_result",
                        "data": {
                            "id": tool_use["id"],
                            "name": tool_name,
                            "result": result
                        }
                    }

                    tool_results.append({
                        "type": "tool_result",
                        "tool_use_id": tool_use["id"],
                        "content": result
                    })

                # 添加工具结果到消息
                messages.append({
                    "role": "user",
                    "content": tool_results
                })

                # 继续下一轮对话
                continue
            else:
                # 没有工具调用,对话结束
                yield {
                    "type": "done",
                    "data": {"final_text": current_text}
                }
                break

        else:
            # 达到最大循环次数
            yield {
                "type": "error",
                "data": {"message": "Max tool calling turns reached"}
            }

    except Exception as e:
        log.error(f"Claude chat error: {str(e)}")
        yield {
            "type": "error",
            "data": {"message": str(e)}
        }
