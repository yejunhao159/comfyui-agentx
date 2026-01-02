"""
集成测试脚本

验证 Claude Code 能力集成的核心功能
"""

import sys
import os
import asyncio
import json

# 添加项目路径
project_root = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, project_root)


def test_imports():
    """测试模块导入"""
    print("=" * 60)
    print("Test 1: 模块导入测试")
    print("=" * 60)

    try:
        from backend.service.log_reader import get_comfyui_logs
        print("✓ log_reader 模块导入成功")
    except Exception as e:
        print(f"✗ log_reader 模块导入失败: {e}")
        return False

    try:
        from backend.service.node_installer import install_custom_node
        print("✓ node_installer 模块导入成功")
    except Exception as e:
        print(f"✗ node_installer 模块导入失败: {e}")
        return False

    try:
        from backend.service.claude_agent import chat_with_claude, TOOL_FUNCTIONS
        print("✓ claude_agent 模块导入成功")
        print(f"  - 注册的工具数量: {len(TOOL_FUNCTIONS)}")
        print(f"  - 工具列表: {', '.join(TOOL_FUNCTIONS.keys())}")
    except Exception as e:
        print(f"✗ claude_agent 模块导入失败: {e}")
        return False

    try:
        from backend.controller.claude_api import claude_chat_api, claude_status_api
        print("✓ claude_api 控制器导入成功")
    except Exception as e:
        print(f"✗ claude_api 控制器导入失败: {e}")
        return False

    print()
    return True


async def test_log_reader():
    """测试日志读取功能"""
    print("=" * 60)
    print("Test 2: 日志读取功能测试")
    print("=" * 60)

    try:
        from backend.service.log_reader import get_comfyui_logs

        # 测试获取日志
        logs_json = await get_comfyui_logs(lines=10)
        logs = json.loads(logs_json)

        print(f"✓ 成功读取日志,共 {len(logs)} 条")
        if logs:
            print(f"  示例日志: {logs[0]}")

        # 测试过滤
        error_logs_json = await get_comfyui_logs(lines=10, level="ERROR")
        error_logs = json.loads(error_logs_json)
        print(f"✓ 成功过滤 ERROR 级别日志,共 {len(error_logs)} 条")

    except Exception as e:
        print(f"✗ 日志读取测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

    print()
    return True


def test_tool_schemas():
    """测试工具 schema 转换"""
    print("=" * 60)
    print("Test 3: 工具 Schema 测试")
    print("=" * 60)

    try:
        from backend.service.claude_agent import _convert_tools_to_anthropic_format

        tools = _convert_tools_to_anthropic_format()
        print(f"✓ 成功转换工具 schema,共 {len(tools)} 个工具")

        # 验证必需字段
        for tool in tools:
            assert "name" in tool, f"工具缺少 name 字段: {tool}"
            assert "description" in tool, f"工具缺少 description 字段: {tool}"
            assert "input_schema" in tool, f"工具缺少 input_schema 字段: {tool}"

        print("✓ 所有工具 schema 格式正确")

        # 打印部分工具示例
        print(f"\n示例工具:")
        for tool in tools[:3]:
            print(f"  - {tool['name']}: {tool['description'][:50]}...")

    except Exception as e:
        print(f"✗ 工具 schema 测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

    print()
    return True


def test_api_key_config():
    """测试 API Key 配置"""
    print("=" * 60)
    print("Test 4: API Key 配置测试")
    print("=" * 60)

    try:
        from backend.utils.globals import ANTHROPIC_API_KEY

        if ANTHROPIC_API_KEY:
            print(f"✓ ANTHROPIC_API_KEY 已配置 (长度: {len(ANTHROPIC_API_KEY)})")
        else:
            print("⚠ ANTHROPIC_API_KEY 未配置 (可在 .env 文件中设置)")
            print("  提示: 在 .env 文件中添加 ANTHROPIC_API_KEY=your_key_here")

    except Exception as e:
        print(f"✗ API Key 配置测试失败: {e}")
        return False

    print()
    return True


def test_system_prompt():
    """测试系统提示词生成"""
    print("=" * 60)
    print("Test 5: 系统提示词测试")
    print("=" * 60)

    try:
        from backend.service.claude_agent import _get_system_prompt

        # 测试中文提示词
        zh_prompt = _get_system_prompt("zh")
        print(f"✓ 成功生成中文提示词 (长度: {len(zh_prompt)})")
        print(f"  预览: {zh_prompt[:100]}...")

        # 测试英文提示词
        en_prompt = _get_system_prompt("en")
        print(f"✓ 成功生成英文提示词 (长度: {len(en_prompt)})")
        print(f"  预览: {en_prompt[:100]}...")

    except Exception as e:
        print(f"✗ 系统提示词测试失败: {e}")
        import traceback
        traceback.print_exc()
        return False

    print()
    return True


async def run_all_tests():
    """运行所有测试"""
    print("\n" + "=" * 60)
    print("Claude Code 能力集成 - 测试报告")
    print("=" * 60 + "\n")

    results = []

    # 同步测试
    results.append(("模块导入", test_imports()))
    results.append(("API Key 配置", test_api_key_config()))
    results.append(("工具 Schema", test_tool_schemas()))
    results.append(("系统提示词", test_system_prompt()))

    # 异步测试
    results.append(("日志读取", await test_log_reader()))

    # 汇总
    print("=" * 60)
    print("测试汇总")
    print("=" * 60)

    passed = sum(1 for _, result in results if result)
    total = len(results)

    for name, result in results:
        status = "✓ PASS" if result else "✗ FAIL"
        print(f"{status}: {name}")

    print()
    print(f"通过: {passed}/{total}")

    if passed == total:
        print("\n🎉 所有测试通过!")
    else:
        print(f"\n⚠ {total - passed} 个测试失败")

    print("=" * 60)

    return passed == total


if __name__ == "__main__":
    success = asyncio.run(run_all_tests())
    sys.exit(0 if success else 1)
