#!/usr/bin/env python
"""
测试通义千问 API 是否正常工作
"""
import sys
import os

# 添加项目路径
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.services.qwen import qwen_service
from app.config import settings

def test_chat():
    print("=" * 50)
    print("通义千问 API 测试")
    print("=" * 50)

    # 检查 API Key
    print(f"\n1. 检查配置...")
    print(f"   API Key: {'已配置' if settings.dashscope_api_key else '未配置'}")
    print(f"   模型: {settings.qwen_model}")

    if not settings.dashscope_api_key:
        print("\n❌ 错误：未配置 DASHSCOPE_API_KEY")
        print("   请在 .env 文件中添加：DASHSCOPE_API_KEY=你的API密钥")
        return False

    # 测试对话
    print(f"\n2. 测试对话...")
    test_messages = [
        {"role": "system", "content": "你是一个友好的助手，请用简短的句子回复。"},
        {"role": "user", "content": "你好，请介绍一下你自己。"}
    ]

    try:
        print("   发送请求中...")
        response = qwen_service.chat(test_messages, temperature=0.7)
        print(f"\n✅ API 调用成功！")
        print(f"\n回复内容：")
        print("-" * 40)
        print(response)
        print("-" * 40)
        return True

    except Exception as e:
        print(f"\n❌ API 调用失败！")
        print(f"   错误信息: {e}")
        return False

if __name__ == "__main__":
    success = test_chat()
    sys.exit(0 if success else 1)