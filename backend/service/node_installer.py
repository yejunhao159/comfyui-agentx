"""
ComfyUI 自定义节点安装工具

提供安装自定义节点的功能,支持从 Git 仓库克隆并安装依赖。
"""

import os
import subprocess
import json
from typing import Optional, Dict, Any
from pathlib import Path
from agents.tool import function_tool


def _get_custom_nodes_path() -> Path:
    """
    获取 ComfyUI 自定义节点安装路径

    默认为 ComfyUI/custom_nodes/,如果环境变量 COMFYUI_PATH 存在则使用该路径。
    """
    comfyui_path = os.getenv("COMFYUI_PATH")
    if comfyui_path:
        return Path(comfyui_path) / "custom_nodes"

    # 默认路径:假设当前项目在 ComfyUI/custom_nodes/ComfyUI-Copilot 结构下
    # 向上两级到达 ComfyUI 根目录
    current_file = Path(__file__).resolve()
    comfyui_root = current_file.parent.parent.parent.parent
    return comfyui_root / "custom_nodes"


def _run_command(cmd: list, cwd: Optional[Path] = None, timeout: int = 300) -> Dict[str, Any]:
    """
    运行系统命令并返回结果

    Args:
        cmd: 命令列表
        cwd: 工作目录
        timeout: 超时时间(秒)

    Returns:
        {"success": bool, "stdout": str, "stderr": str, "returncode": int}
    """
    try:
        result = subprocess.run(
            cmd,
            cwd=cwd,
            capture_output=True,
            text=True,
            timeout=timeout
        )

        return {
            "success": result.returncode == 0,
            "stdout": result.stdout,
            "stderr": result.stderr,
            "returncode": result.returncode
        }
    except subprocess.TimeoutExpired:
        return {
            "success": False,
            "stdout": "",
            "stderr": f"Command timed out after {timeout} seconds",
            "returncode": -1
        }
    except Exception as e:
        return {
            "success": False,
            "stdout": "",
            "stderr": str(e),
            "returncode": -1
        }


@function_tool
async def install_custom_node(
    repo_url: str,
    node_name: Optional[str] = None,
    install_deps: bool = True
) -> str:
    """
    安装 ComfyUI 自定义节点

    从 Git 仓库克隆节点代码,并可选安装 Python 依赖。

    Args:
        repo_url: Git 仓库 URL (例如: https://github.com/user/ComfyUI-CustomNode)
        node_name: 节点名称(可选,默认从 repo_url 提取)
        install_deps: 是否安装依赖(默认 True,会查找 requirements.txt)

    Returns:
        str: JSON 格式的安装结果 {"success": bool, "message": str, "details": {...}}

    Example:
        >>> install_custom_node("https://github.com/ltdrdata/ComfyUI-Manager")
        '{"success": true, "message": "Node installed successfully", "node_path": "/path/to/custom_nodes/ComfyUI-Manager"}'
    """
    try:
        # 提取节点名称
        if not node_name:
            # 从 URL 提取:https://github.com/user/ComfyUI-CustomNode -> ComfyUI-CustomNode
            node_name = repo_url.rstrip('/').split('/')[-1]
            if node_name.endswith('.git'):
                node_name = node_name[:-4]

        # 获取安装路径
        custom_nodes_path = _get_custom_nodes_path()
        node_path = custom_nodes_path / node_name

        # 检查路径是否已存在
        if node_path.exists():
            return json.dumps({
                "success": False,
                "message": f"Node '{node_name}' already exists at {node_path}",
                "node_path": str(node_path)
            }, ensure_ascii=False)

        # 确保 custom_nodes 目录存在
        custom_nodes_path.mkdir(parents=True, exist_ok=True)

        # 克隆仓库
        clone_result = _run_command(
            ["git", "clone", repo_url, node_name],
            cwd=custom_nodes_path,
            timeout=300
        )

        if not clone_result["success"]:
            return json.dumps({
                "success": False,
                "message": "Failed to clone repository",
                "error": clone_result["stderr"],
                "repo_url": repo_url
            }, ensure_ascii=False)

        # 安装依赖
        install_log = ""
        if install_deps:
            requirements_file = node_path / "requirements.txt"
            if requirements_file.exists():
                pip_result = _run_command(
                    ["pip", "install", "-r", "requirements.txt"],
                    cwd=node_path,
                    timeout=600
                )

                install_log = pip_result["stdout"] + pip_result["stderr"]

                if not pip_result["success"]:
                    return json.dumps({
                        "success": False,
                        "message": "Node cloned but dependency installation failed",
                        "node_path": str(node_path),
                        "clone_output": clone_result["stdout"],
                        "install_error": pip_result["stderr"]
                    }, ensure_ascii=False)

        # 成功
        return json.dumps({
            "success": True,
            "message": f"Node '{node_name}' installed successfully",
            "node_path": str(node_path),
            "node_name": node_name,
            "repo_url": repo_url,
            "deps_installed": install_deps and (node_path / "requirements.txt").exists(),
            "install_log": install_log[:500] if install_log else ""  # 截断日志
        }, ensure_ascii=False)

    except Exception as e:
        return json.dumps({
            "success": False,
            "message": f"Failed to install node: {str(e)}",
            "repo_url": repo_url
        }, ensure_ascii=False)
