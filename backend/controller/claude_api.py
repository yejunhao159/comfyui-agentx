"""
Claude API Controller

提供 Claude Agent 的 HTTP API 端点,支持流式对话。
"""

import json
import asyncio
from aiohttp import web
import server
from ..service.claude_agent import chat_with_claude
from ..utils.request_context import set_request_context
from ..utils.logger import log
from ..utils.globals import set_language, apply_llm_env_defaults


def get_llm_config_from_headers(request):
    """从请求头中提取 LLM 配置"""
    return {
        "openai_api_key": request.headers.get('Openai-Api-Key'),
        "openai_base_url": request.headers.get('Openai-Base-Url'),
        "workflow_llm_api_key": request.headers.get('Workflow-LLM-Api-Key'),
        "workflow_llm_base_url": request.headers.get('Workflow-LLM-Base-Url'),
        "workflow_llm_model": request.headers.get('Workflow-LLM-Model'),
    }


@server.PromptServer.instance.routes.post("/api/claude/chat")
async def claude_chat_api(request):
    """
    Claude 对话 API 端点

    支持流式响应,返回 JSONL 格式:
    - {"type": "text", "data": "文本片段"}
    - {"type": "tool_use", "data": {"id": "...", "name": "...", "input": {...}}}
    - {"type": "tool_result", "data": {"id": "...", "name": "...", "result": "..."}}
    - {"type": "done", "data": {"final_text": "..."}}
    - {"type": "error", "data": {"message": "..."}}

    Request Body (JSON):
    {
        "message": "用户消息",
        "session_id": "会话ID",
        "workflow_data": {...},  // 可选:工作流数据
        "workflow_data_ui": {...},  // 可选:工作流 UI 数据
        "workflow_checkpoint_id": 123,  // 可选:工作流检查点 ID
        "language": "zh",  // 可选:语言设置
        "max_tokens": 8192  // 可选:最大 token 数
    }
    """
    try:
        # 解析请求体
        body = await request.json()
        message = body.get("message", "")
        session_id = body.get("session_id", "")
        workflow_data = body.get("workflow_data")
        workflow_data_ui = body.get("workflow_data_ui")
        workflow_checkpoint_id = body.get("workflow_checkpoint_id")
        language = body.get("language", "en")
        max_tokens = body.get("max_tokens", 8192)

        if not message:
            return web.json_response(
                {"error": "Missing 'message' field"},
                status=400
            )

        if not session_id:
            return web.json_response(
                {"error": "Missing 'session_id' field"},
                status=400
            )

        # 设置语言
        set_language(language)

        # 获取 LLM 配置
        llm_config = get_llm_config_from_headers(request)
        config = apply_llm_env_defaults(llm_config)

        # 添加会话信息到配置
        config["session_id"] = session_id
        if workflow_checkpoint_id:
            config["workflow_checkpoint_id"] = workflow_checkpoint_id

        # 设置请求上下文
        set_request_context(
            session_id=session_id,
            config=config,
            workflow_data=workflow_data,
            workflow_data_ui=workflow_data_ui,
            workflow_checkpoint_id=workflow_checkpoint_id
        )

        # 创建流式响应
        response = web.StreamResponse(
            status=200,
            reason='OK',
            headers={
                'Content-Type': 'application/x-ndjson',  # JSONL 格式
                'Cache-Control': 'no-cache',
                'Connection': 'keep-alive',
            }
        )
        await response.prepare(request)

        # 流式调用 Claude
        try:
            async for event in chat_with_claude(message, config, max_tokens):
                # 将事件序列化为 JSON
                event_json = json.dumps(event, ensure_ascii=False)
                await response.write(f"{event_json}\n".encode('utf-8'))
                await response.drain()

                # 如果是错误或完成,提前结束
                if event.get("type") in ["error", "done"]:
                    break

        except Exception as e:
            log.error(f"Claude chat streaming error: {str(e)}")
            error_event = {
                "type": "error",
                "data": {"message": f"Streaming error: {str(e)}"}
            }
            error_json = json.dumps(error_event, ensure_ascii=False)
            await response.write(f"{error_json}\n".encode('utf-8'))

        await response.write_eof()
        return response

    except json.JSONDecodeError:
        return web.json_response(
            {"error": "Invalid JSON in request body"},
            status=400
        )
    except Exception as e:
        log.error(f"Claude chat API error: {str(e)}")
        return web.json_response(
            {"error": str(e)},
            status=500
        )


@server.PromptServer.instance.routes.get("/api/claude/status")
async def claude_status_api(request):
    """
    检查 Claude API 配置状态

    Returns:
        {"configured": bool, "message": str}
    """
    from ..utils.globals import ANTHROPIC_API_KEY

    if ANTHROPIC_API_KEY:
        return web.json_response({
            "configured": True,
            "message": "Claude API is configured"
        })
    else:
        return web.json_response({
            "configured": False,
            "message": "ANTHROPIC_API_KEY not set"
        })
