#!/usr/bin/env python
"""
完整功能测试 - 测试对话、角色、事件
"""
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from app.database import SessionLocal, init_db
from app.models import Character, Event, Conversation
from app.services.qwen import qwen_service
from app.services.prompt import prompt_service
from datetime import date


def test_full_chat():
    print("=" * 60)
    print("完整对话功能测试")
    print("=" * 60)

    # 1. 初始化数据库
    print("\n1. 初始化数据库...")
    init_db()
    print("   ✅ 完成")

    # 2. 获取或创建小红角色
    print("\n2. 创建/获取小红角色...")
    db = SessionLocal()
    try:
        xiaohong = db.query(Character).filter(Character.name == "小红").first()
        if not xiaohong:
            xiaohong = Character(
                name="小红",
                personality="活泼开朗，热爱美食和旅行，喜欢分享生活中的趣事",
                rules="1. 不谈论政治话题\n2. 不说脏话\n3. 用口语化语言",
                speech_habits="呀,诶,超棒的",
                background="小红是你的闺蜜，在广告公司做策划。热爱美食和旅行。",
            )
            db.add(xiaohong)
            db.commit()
            db.refresh(xiaohong)
            print(f"   ✅ 创建角色成功 (ID: {xiaohong.id})")
        else:
            print(f"   ✅ 角色已存在 (ID: {xiaohong.id})")

        # 3. 创建今日事件
        print("\n3. 创建今日事件...")
        today = date.today()
        existing_events = db.query(Event).filter(
            Event.character_id == xiaohong.id,
            Event.date == today
        ).count()

        if existing_events == 0:
            events = [
                Event(character_id=xiaohong.id, date=today, event_text="早上9点起床，化了个美美的妆出门", mood="开心"),
                Event(character_id=xiaohong.id, date=today, event_text="中午和同事去新开的餐厅吃饭", mood="满足"),
            ]
            for e in events:
                db.add(e)
            db.commit()
            print(f"   ✅ 创建 {len(events)} 个事件")
        else:
            print(f"   ✅ 今日已有 {existing_events} 个事件")

        # 4. 获取事件
        today_events = db.query(Event).filter(
            Event.character_id == xiaohong.id,
            Event.date == today
        ).all()

        # 5. 测试对话
        print("\n4. 测试对话...")
        print(f"   角色: {xiaohong.name}")
        print(f"   性格: {xiaohong.personality}")
        print(f"   今日事件: {[e.event_text for e in today_events]}")

        test_message = "小红，你今天过得怎么样？"

        print(f"\n   用户: {test_message}")

        try:
            messages = prompt_service.build_chat_messages(
                character=xiaohong,
                user_message=test_message,
                today_events=today_events,
                related_events=[],
                conversation_history=[],
            )

            # 打印构建的 prompt
            print("\n   构建的 Prompt:")
            print("-" * 50)
            for msg in messages:
                role = msg['role']
                content = msg['content'][:100] + "..." if len(msg['content']) > 100 else msg['content']
                print(f"   [{role}]: {content}")
            print("-" * 50)

            # 调用 API
            print("\n   正在调用通义千问...")
            reply = qwen_service.chat(messages=messages, temperature=0.7)

            print(f"\n   ✅ AI 回复:")
            print("-" * 50)
            print(f"   {reply}")
            print("-" * 50)

            # 保存对话
            user_conv = Conversation(character_id=xiaohong.id, role="user", content=test_message)
            assistant_conv = Conversation(character_id=xiaohong.id, role="assistant", content=reply)
            db.add(user_conv)
            db.add(assistant_conv)
            db.commit()

            print("\n5. 保存对话历史...")
            print("   ✅ 对话已保存")

            print("\n" + "=" * 60)
            print("🎉 所有测试通过！")
            print("=" * 60)

        except Exception as e:
            print(f"\n   ❌ 对话失败: {e}")
            import traceback
            traceback.print_exc()

    finally:
        db.close()


if __name__ == "__main__":
    test_full_chat()