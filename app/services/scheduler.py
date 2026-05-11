"""
定时任务服务
每天自动为所有角色生成符合人设的事件
"""
import logging
from datetime import date

from apscheduler.schedulers.background import BackgroundScheduler
from apscheduler.triggers.cron import CronTrigger

from app.database import SessionLocal
from app.models import Character, Event
from app.services.qwen import qwen_service
from app.services.retrieval import retrieval_service
from app.config import settings

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def generate_daily_events_for_all_characters():
    """
    为所有角色生成今日事件
    这是定时任务要执行的函数
    """
    logger.info("=" * 50)
    logger.info("🔔 定时任务：开始为所有角色生成今日事件")
    logger.info("=" * 50)

    db = SessionLocal()

    try:
        # 获取所有角色
        characters = db.query(Character).all()

        if not characters:
            logger.info("⚠️ 没有找到任何角色，跳过")
            return

        logger.info(f"📋 找到 {len(characters)} 个角色")

        for character in characters:
            try:
                generate_events_for_character(character, db)
            except Exception as e:
                logger.error(f"❌ 为角色 {character.name} 生成事件失败: {e}")

        logger.info("=" * 50)
        logger.info("✅ 定时任务完成")
        logger.info("=" * 50)

    except Exception as e:
        logger.error(f"❌ 定时任务执行失败: {e}")
    finally:
        db.close()


def generate_events_for_character(character: Character, db):
    """
    为单个角色生成今日事件
    """
    today = date.today()

    # 检查今天是否已有事件
    existing = db.query(Event).filter(
        Event.character_id == character.id,
        Event.date == today
    ).first()

    if existing:
        logger.info(f"⏭️ 角色 {character.name} 今天已有事件，跳过")
        return

    logger.info(f"🤖 正在为角色 {character.name} 生成事件...")

    # 调用 AI 生成事件
    try:
        events_data = qwen_service.generate_events(
            character_personality=character.personality,
            character_background=character.background or "",
        )
    except Exception as e:
        logger.error(f"  ❌ AI 调用失败: {e}")
        return

    if not events_data:
        logger.warning(f"  ⚠️ 未能生成有效事件")
        return

    # 保存生成的事件
    created_count = 0
    for event_data in events_data:
        event_text = event_data.get("event", "").strip()
        if not event_text:
            continue

        event = Event(
            character_id=character.id,
            date=today,
            event_text=event_text,
            mood=event_data.get("mood"),
        )
        db.add(event)

        # 添加到向量数据库
        try:
            embedding_id = retrieval_service.add_event(
                character_id=character.id,
                event_text=event_text,
                metadata={"mood": event_data.get("mood"), "date": str(today)},
            )
            event.embedding_id = embedding_id
        except Exception as e:
            logger.warning(f"  ⚠️ 向量存储失败: {e}")

        created_count += 1

    db.commit()
    logger.info(f"  ✅ 为 {character.name} 生成了 {created_count} 个事件")


def setup_scheduler():
    """
    配置定时任务调度器
    """
    scheduler = BackgroundScheduler()

    # 每天早上 8:00 自动生成事件
    # 也可以改成其他时间，比如 7:30, 9:00 等
    scheduler.add_job(
        func=generate_daily_events_for_all_characters,
        trigger=CronTrigger(hour=8, minute=0),  # 每天 8:00 执行
        id="generate_daily_events",
        name="每日事件生成",
        replace_existing=True,
        misfire_grace_time=60 * 60,  # 如果错过了，1小时内补执行
    )

    # 可选：也可以每天晚上 20:00 再生成一次（覆盖/补充白天的事件）
    # scheduler.add_job(
    #     func=generate_daily_events_for_all_characters,
    #     trigger=CronTrigger(hour=20, minute=0),
    #     id="generate_daily_events_evening",
    #     name="晚间事件生成",
    #     replace_existing=True,
    # )

    scheduler.start()
    logger.info("⏰ 定时任务调度器已启动（每天 8:00 自动生成事件）")

    return scheduler


# 全局调度器实例
scheduler = None


def start_scheduler():
    """启动调度器（供应用启动时调用）"""
    global scheduler
    if scheduler is None:
        scheduler = setup_scheduler()
    return scheduler


def stop_scheduler():
    """停止调度器"""
    global scheduler
    if scheduler:
        scheduler.shutdown()
        scheduler = None
        logger.info("⏰ 定时任务调度器已停止")


def run_now():
    """手动立即执行一次（用于测试）"""
    logger.info("🚀 手动触发事件生成...")
    generate_daily_events_for_all_characters()


# API 接口：手动触发
def trigger_event_generation(character_id: int = None):
    """
    通过 API 手动触发事件生成

    Args:
        character_id: 如果指定，只为该角色生成；否则为所有角色生成
    """
    db = SessionLocal()
    try:
        if character_id:
            character = db.query(Character).filter(Character.id == character_id).first()
            if character:
                generate_events_for_character(character, db)
                return {"message": f"已为 {character.name} 生成事件"}
            else:
                return {"error": "角色不存在"}
        else:
            generate_daily_events_for_all_characters()
            return {"message": "已为所有角色生成事件"}
    finally:
        db.close()