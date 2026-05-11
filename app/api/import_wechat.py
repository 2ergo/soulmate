"""
微信聊天记录导入 API
"""
import os
import re
from datetime import date
from typing import List

from fastapi import APIRouter, Depends, HTTPException, UploadFile, File, Form
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Character, Event
from app.services.retrieval import retrieval_service

router = APIRouter(prefix="/import", tags=["数据导入"])


@router.post("/wechat", tags=["数据导入"])
async def import_wechat_chat(
    character_id: int = Form(...),
    chat_file: UploadFile = File(...),
    db: Session = Depends(get_db),
):
    """
    上传并导入微信聊天记录

    解析 HTML 格式的微信聊天记录，提取角色人设信息，
    并更新该角色的设定。

    Args:
        character_id: 角色 ID
        chat_file: 微信导出的 HTML 文件
    """
    # 验证角色存在
    character = db.query(Character).filter(Character.id == character_id).first()
    if not character:
        raise HTTPException(status_code=404, detail="角色不存在")

    # 检查文件类型
    if not chat_file.filename.endswith('.html'):
        raise HTTPException(status_code=400, detail="只支持 HTML 格式的微信聊天记录")

    try:
        # 读取文件内容
        content = await chat_file.read()
        html_content = content.decode('utf-8')

        # 解析聊天记录
        result = parse_wechat_html(html_content)

        if not result['messages']:
            raise HTTPException(status_code=400, detail="无法解析聊天记录，可能格式不对")

        # 提取人设信息
        personality_info = extract_personality_from_chat(result['messages'], result['stats'])

        # 更新角色设定
        character.personality = personality_info['personality']
        if personality_info['speech_habits']:
            character.speech_habits = personality_info['speech_habits']
        if personality_info.get('background'):
            character.background = personality_info['background']

        db.commit()

        return {
            "message": "聊天记录导入成功",
            "character_name": character.name,
            "stats": result['stats'],
            "personality": personality_info,
            "sample_messages": result['messages'][:10],
        }

    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"导入失败: {str(e)}")


def parse_wechat_html(html_content: str) -> dict:
    """解析微信 HTML"""
    messages = []

    # 移除 script 和 style
    html = re.sub(r'<script[^>]*>.*?</script>', '', html_content, flags=re.DOTALL)
    html = re.sub(r'<style[^>]*>.*?</style>', '', html, flags=re.DOTALL)

    # 匹配消息
    # 格式1：<div class="message">...<span class="nick">名字</span>...<span class="text">内容</span>...</div>
    pattern1 = r'<div[^>]*class="[^"]*message[^"]*"[^>]*>.*?<span[^>]*class="[^"]*nick[^"]*"[^>]*>([^<]+)</span>.*?<span[^>]*class="[^"]*text[^"]*"[^>]*>(.*?)</span>'

    # 格式2：简单的 p 标签
    texts = re.findall(r'<p[^>]*>(.+?)</p>', html, re.DOTALL)

    current_sender = None
    for text in texts:
        text = re.sub(r'<[^>]+>', '', text).strip()
        if not text:
            continue

        # 过滤时间
        if re.match(r'^\d{4}[-/]\d{2}[-/]\d{2}', text):
            continue
        if re.match(r'^\d{1,2}:\d{2}$', text):
            continue

        # 匹配人名（2-6个中文）
        if re.match(r'^[\u4e00-\u9fa5]{2,6}$', text):
            current_sender = text
            continue

        if current_sender and text:
            messages.append({
                'sender': current_sender,
                'content': text,
            })

    # 计算统计
    senders = [m['sender'] for m in messages]
    sender_counts = {}
    for s in set(senders):
        sender_counts[s] = senders.count(s)

    contents = [m['content'] for m in messages]
    avg_length = sum(len(c) for c in contents) / len(contents) if contents else 0

    # 常用词
    all_words = ' '.join(contents)
    words = re.findall(r'[\u4e00-\u9fa5]{2,}', all_words)
    word_counts = {}
    for w in words:
        word_counts[w] = word_counts.get(w, 0) + 1
    common_words = sorted(word_counts.items(), key=lambda x: x[1], reverse=True)[:30]
    common_words = [w for w, c in common_words]

    return {
        'messages': messages,
        'stats': {
            'total_messages': len(messages),
            'sender_counts': sender_counts,
            'avg_message_length': avg_length,
            'common_words': common_words,
        }
    }


def extract_personality_from_chat(messages: List[dict], stats: dict) -> dict:
    """从聊天记录提取人设"""
    personality_parts = []
    habits = []
    common_words = stats.get('common_words', [])

    # 1. 说话风格
    avg_len = stats.get('avg_message_length', 0)
    if avg_len > 50:
        personality_parts.append("说话比较详细，喜欢分享很多细节")
    elif avg_len > 20:
        personality_parts.append("说话简洁明了，沟通效率高")
    else:
        personality_parts.append("说话简短，惜字如金")

    # 2. 语气词
    emoji_words = ['哈哈', '嘻嘻', '呵呵', '呀', '诶', '嗯', '哦', '吧', '呢', '啊', '哈', '哒', '嘛', '呐']
    found_habits = [w for w in common_words if w in emoji_words]
    if found_habits:
        habits = found_habits[:6]

    # 3. 情感倾向
    positive = ['开心', '高兴', '喜欢', '谢谢', '棒', '好', '爱', '哈哈', '幸福', '满足', '快乐']
    negative = ['难过', '生气', '烦', '累', '困', '无语', '郁闷', '伤心', '累', '忙', '崩溃']
    neutral = ['哦', '嗯', '好', '行', '可以', '吧']

    pos_count = sum(1 for w in common_words if any(p in w for p in positive))
    neg_count = sum(1 for w in common_words if any(n in w for n in negative))

    if pos_count > neg_count + 2:
        personality_parts.append("性格开朗乐观，聊天氛围轻松愉快")
    elif neg_count > pos_count:
        personality_parts.append("偶尔会有些小情绪，但整体心态还不错")
    else:
        personality_parts.append("性格平和，聊天自然随意")

    # 4. 话题倾向
    life_words = ['吃饭', '睡觉', '上班', '回家', '今天', '明天', '周末', '早���', '晚上']
    social_words = ['朋友', '同事', '一起', '大家', '我们', '聚会']

    life_count = sum(1 for w in common_words if any(l in w for l in life_words))
    social_count = sum(1 for w in common_words if any(s in w for s in social_words))

    if life_count > 3:
        personality_parts.append("注重生活细节，喜欢分享日常琐事")
    if social_count > 2:
        personality_parts.append("重视朋友关系，聊天中常提到和朋友一起做的事")

    return {
        'personality': '，'.join(personality_parts),
        'speech_habits': ','.join(habits),
        'background': f"你们是关系很好的朋友，从聊天记录可以看出相处很自然。",
    }