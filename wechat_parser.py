"""
微信聊天记录解析工具
解析 WeChat 导出的 HTML 文件，提取人设信息
"""
import re
from typing import List, Dict, Tuple
from collections import Counter


def parse_wechat_html(html_content: str) -> Dict:
    """
    解析微信导出的 HTML 文件

    返回：
    - messages: 消息列表
    - stats: 统计信息
    """
    # 移除 HTML 标签，只保留文本
    # 微信 HTML 格式的消息结构

    messages = []

    # 匹配消息：时间 + 发送者 + 内容
    # 格式：<div class="header">...</div><div class="content">...</div>

    # 方法1：匹配带发送者的消息（双人对话）
    pattern_with_sender = r'<div class="content">\s*<div class="nick">(.+?)</div>\s*<div class="text">(.+?)</div>\s*</div>'
    matches = re.findall(pattern_with_sender, html_content, re.DOTALL)

    for sender, content in matches:
        sender = sender.strip()
        content = content.strip()
        # 移除 HTML 标签
        content = re.sub(r'<[^>]+>', '', content)
        content = content.strip()

        if sender and content:
            messages.append({
                'sender': sender,
                'content': content,
                'direction': 'sent' if '你' in sender or '我' in sender else 'received'
            })

    # 方法2：匹配不带发送者的消息（自己发的）
    pattern_text_only = r'<div class="text">(.+?)</div>'
    text_matches = re.findall(pattern_text_only, html_content)

    # 如果上面的匹配很少，尝试另一种方式
    if len(messages) < 10:
        messages = _parse_wechat_simple(html_content)

    return {
        'messages': messages,
        'stats': _calculate_stats(messages)
    }


def _parse_wechat_simple(html_content: str) -> List[Dict]:
    """简单的解析方式"""
    messages = []

    # 移除 script 和 style 标签
    html = re.sub(r'<script[^>]*>.*?</script>', '', html_content, flags=re.DOTALL)
    html = re.sub(r'<style[^>]*>.*?</style>', '', html, flags=re.DOTALL)

    # 提取所有文本内容
    texts = re.findall(r'<p[^>]*>(.+?)</p>', html, re.DOTALL)

    current_sender = None
    for text in texts:
        # 清理 HTML
        text = re.sub(r'<[^>]+>', '', text).strip()
        if not text:
            continue

        # 判断是否是人名
        if re.match(r'^[\u4e00-\u9fa5]{2,10}$', text) and len(text) <= 6:
            current_sender = text
            continue

        # 跳过时间等干扰项
        if re.match(r'^\d{4}[-/]\d{2}[-/]\d{2}', text) or \
           re.match(r'^\d{1,2}:\d{2}', text):
            continue

        if current_sender and text:
            messages.append({
                'sender': current_sender,
                'content': text,
                'direction': 'sent'
            })

    return messages


def _calculate_stats(messages: List[Dict]) -> Dict:
    """计算统计数据"""
    if not messages:
        return {}

    senders = [m['sender'] for m in messages]
    contents = [m['content'] for m in messages]

    # 统计发送者
    sender_counts = Counter(senders)

    # 统计消息长度
    avg_length = sum(len(c) for c in contents) / len(contents) if contents else 0

    # 常见词汇（简单统计）
    all_words = ' '.join(contents)
    words = re.findall(r'[\u4e00-\u9fa5]{2,}', all_words)
    word_counts = Counter(words)
    common_words = [w for w, c in word_counts.most_common(50)]

    return {
        'total_messages': len(messages),
        'sender_counts': dict(sender_counts),
        'avg_message_length': avg_length,
        'common_words': common_words,
    }


def extract_character_personality(stats: Dict, messages: List[Dict]) -> Dict:
    """
    从聊天记录中提取角色人设

    分析：
    - 说话风格（长短、语气）
    - 常用词汇
    - 情绪表达
    - 话题倾向
    """
    personality_parts = []

    # 1. 分析说话风格
    if stats.get('avg_message_length', 0) > 50:
        personality_parts.append("说话比较详细，愿意分享很多细节")
    elif stats.get('avg_message_length', 0) > 20:
        personality_parts.append("说话简洁明了，沟通效率高")
    else:
        personality_parts.append("说话简短，惜字如金")

    # 2. 分析常用词
    common_words = stats.get('common_words', [])

    # 检测情感词
    positive_words = ['开心', '高兴', '喜欢', '谢谢', '哈哈', '棒', '好', '爱']
    negative_words = ['难过', '生气', '烦', '累', '困', '无语', '郁闷']
    emoji_words = ['哈哈', '嘻嘻', '呵呵', '呀', '呢', '吧', '哦', '啊']

    positive_count = sum(1 for w in common_words if any(p in w for p in positive_words))
    negative_count = sum(1 for w in common_words if any(n in w for n in negative_words))
    emoji_count = sum(1 for w in common_words if any(e in w for e in emoji_words))

    if emoji_count > 3:
        personality_parts.append("聊天时喜欢用语气词，表达比较活泼")

    if positive_count > negative_count:
        personality_parts.append("性格偏乐观积极")
    elif negative_count > positive_count:
        personality_parts.append("偶尔会有些小情绪，但整体心态不错")

    # 3. 分析话题倾向
    life_words = ['吃饭', '睡觉', '上班', '回家', '今天', '明天', '周末']
    emotion_words = ['感觉', '觉得', '心情', '开心', '难过']
    social_words = ['朋友', '同事', '家人', '一起', '聚会']

    life_count = sum(1 for w in common_words if any(l in w for l in life_words))
    emotion_count = sum(1 for w in common_words if any(e in w for e in emotion_words))
    social_count = sum(1 for w in common_words if any(s in w for s in social_words))

    if life_count > 3:
        personality_parts.append("注重生活细节，喜欢分享日常")
    if emotion_count > 2:
        personality_parts.append("善于表达情感，会分享内心感受")
    if social_count > 2:
        personality_parts.append("社交活跃，关心和朋友的关系")

    # 4. 生成性格描述
    if not personality_parts:
        personality_parts = ["性格随和，聊天自然流畅"]

    return {
        'personality': '，'.join(personality_parts),
        'speech_habits': _extract_speech_habits(messages, common_words),
        'suggestions': _generate_suggestions(stats, messages)
    }


def _extract_speech_habits(messages: List[Dict], common_words: List[str]) -> str:
    """提取口头禅"""
    habits = []

    # 检测语气词
    for word in common_words:
        if word in ['哈哈', '哈哈哈', '嘻嘻', '呵呵', '呀', '诶', '嗯', '哦', '吧', '呢', '啊', '哈']:
            habits.append(word)

    # 检测常见表达
    expressions = []
    for msg in messages[:50]:  # 只看前50条
        content = msg['content']
        # 检测句末语气
        if content.endswith('哈哈') or content.endswith('哈哈哈'):
            expressions.append('结尾喜欢加"哈哈"')
            break
        if content.endswith('呀') or content.endswith('呢'):
            expressions.append('喜欢用"呀""呢"结尾')
            break
        if content.endswith('哦') or content.endswith('吧'):
            expressions.append('喜欢用"哦""吧"结尾')
            break

    return ','.join(habits[:5]) if habits else ''


def _generate_suggestions(stats: Dict, messages: List[Dict]) -> str:
    """生成建议"""
    suggestions = []

    if stats.get('total_messages', 0) > 100:
        suggestions.append("你们聊天很频繁，关系很亲近")

    senders = stats.get('sender_counts', {})
    if senders:
        main_sender = max(senders.items(), key=lambda x: x[1])[0]
        suggestions.append(f"主要聊天方是 {main_sender}")

    return '。'.join(suggestions) if suggestions else ''


def analyze_chat_file(file_path: str) -> Dict:
    """
    分析微信聊天文件

    Args:
        file_path: HTML 文件路径

    Returns:
        分析结果，包含角色人设建议
    """
    with open(file_path, 'r', encoding='utf-8') as f:
        html_content = f.read()

    # 解析
    result = parse_wechat_html(html_content)
    messages = result['messages']
    stats = result['stats']

    # 提取人设
    personality_info = extract_character_personality(stats, messages)

    return {
        'stats': stats,
        'personality': personality_info,
        'messages_sample': messages[:20] if messages else [],  # 前20条消息示例
    }


if __name__ == '__main__':
    import sys

    if len(sys.argv) < 2:
        print("用���: python wechat_parser.py <微信聊天记录.html>")
        print("\n请先从微信电脑版导出聊天记录为 HTML 格式")
        sys.exit(1)

    file_path = sys.argv[1]
    print(f"正在分析: {file_path}")

    result = analyze_chat_file(file_path)

    print("\n" + "=" * 50)
    print("📊 统计信息")
    print("=" * 50)
    print(f"总消息数: {result['stats'].get('total_messages', 0)}")
    print(f"发送者: {result['stats'].get('sender_counts', {})}")
    print(f"平均消息长度: {result['stats'].get('avg_message_length', 0):.1f} 字符")

    print("\n" + "=" * 50)
    print("👤 角色人设建议")
    print("=" * 50)
    print(f"\n性格描述:\n{result['personality']['personality']}")
    print(f"\n口头禅: {result['personality']['speech_habits'] or '无明显口头禅'}")
    print(f"\n备注: {result['personality']['suggestions'] or '无'}")

    print("\n" + "=" * 50)
    print("💬 消息示例")
    print("=" * 50)
    for msg in result['messages_sample'][:10]:
        print(f"[{msg['sender']}]: {msg['content'][:50]}...")