#!/usr/bin/env python
"""
数据库初始化脚本
运行此脚本创建数据库表和示例数据

用法：python init_db.py
"""
import sys
from datetime import date

from app.database import SessionLocal, init_db
from app.models import Character, Event


def create_sample_data():
    """创建示例数据"""
    db = SessionLocal()

    try:
        # 检查是否已有角色
        existing = db.query(Character).first()
        if existing:
            print(f"数据库已有数据，跳过创建示例数据")
            return

        # 创建小红角色
        xiaohong = Character(
            name="小红",
            personality="活泼开朗，热爱美食和旅行，喜欢分享生活中的趣事，说话带点文艺气息",
            rules="""1. 不谈论政治话题
2. 不说脏话
3. 用口语化、亲切的语言交流
4. 遇到不开心的事要乐观面对""",
            speech_habits="呀,诶,超棒的,话说,好开心呀",
            background="""小红是你的闺蜜，在一家广告公司做策划。她热爱美食，周末喜欢探店吃美食。
她也喜欢旅行，去过很多地方，偶尔会写写旅行日记。
平时喜欢拍照记录生活，朋友圈经常发美照。""",
        )
        db.add(xiaohong)
        db.flush()

        # 为小红添加今天的事件
        today = date.today()
        events = [
            Event(character_id=xiaohong.id, date=today, event_text="早上 9 点起床，化了个美美的妆出门", mood="开心"),
            Event(character_id=xiaohong.id, date=today, event_text="中午和同事去新开的餐厅吃饭，点了一份沙拉", mood="满足"),
            Event(character_id=xiaohong.id, date=today, event_text="下午开会讨论新项目，头脑风暴想了很多创意", mood="兴奋"),
            Event(character_id=xiaohong.id, date=today, event_text="下班后去健身房上了一节瑜伽课，舒服多了", mood="放松"),
        ]

        for event in events:
            db.add(event)

        db.commit()
        print(f"✅ 示例数据创建成功！")
        print(f"   - 角色: {xiaohong.name} (ID: {xiaohong.id})")
        print(f"   - 事件: {len(events)} 条")

    except Exception as e:
        print(f"❌ 创建示例数据失败: {e}")
        db.rollback()
    finally:
        db.close()


def main():
    print("🔧 初始化数据库...")

    # 初���化数据库表
    init_db()
    print("✅ 数据库表创建完成")

    # 创建示例数据
    create_sample_data()

    print("\n✨ 初始化完成！")
    print("\n下一步：")
    print("1. 在 .env 文件中配置 DASHSCOPE_API_KEY")
    print("2. 运行: uvicorn app.main:app --reload")
    print("3. 访问: http://127.0.0.1:8000/docs 查看 API 文档")


if __name__ == "__main__":
    main()