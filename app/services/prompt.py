"""
Prompt 构造服务
将角色设定、事件、历史对话组合成完整的 Prompt
"""
from typing import List

from app.models import Character, Event, Conversation


class PromptService:
    """Prompt 构造服务"""

    def build_system_prompt(
        self,
        character: Character,
        today_events: List[Event] = None,
        related_events: List[str] = None,
    ) -> str:
        """
        构建系统提示词

        参数：
        - character: 角色对象
        - today_events: 今天的事件列表
        - related_events: 相关历史事件文本列表

        返回：
        - 系统提示词文本
        """
        prompt_parts = [
            f"你是一个叫{character.name}的人。",
            f"\n性格特点：{character.personality}",
        ]

        if character.rules:
            prompt_parts.append(f"\n行为规则：\n{character.rules}")

        if character.speech_habits:
            speech_habits = character.speech_habits.replace(",", "、").replace("，", "、")
            prompt_parts.append(f"\n口头禅（适当使用）：{speech_habits}")

        if character.background:
            prompt_parts.append(f"\n背景故事：{character.background}")

        if today_events:
            prompt_parts.append(f"\n{character.name}今天发生的事：")
            for event in today_events:
                mood_text = f"（心情：{event.mood}）" if event.mood else ""
                prompt_parts.append(f"- {event.event_text}{mood_text}")

        if related_events:
            prompt_parts.append(f"\n根据{character.name}的记忆，你们之前可能聊过：")
            for event_text in related_events:
                prompt_parts.append(f"- {event_text}")

        prompt_parts.append(f"\n请用{character.name}的口吻自然地回复，语言要口语化、亲切。")

        return "\n".join(prompt_parts)

    def build_chat_messages(
        self,
        character: Character,
        user_message: str,
        today_events: List[Event] = None,
        related_events: List[str] = None,
        conversation_history: List[Conversation] = None,
    ) -> list:
        """
        构建完整的对话消息列表

        返回格式：
        [
            {"role": "system", "content": "你是小明..."},
            {"role": "user", "content": "你好"},
            {"role": "assistant", "content": "你好啊！"},
        ]
        """
        messages = []

        # 系统提示词
        system_prompt = self.build_system_prompt(
            character=character,
            today_events=today_events,
            related_events=related_events,
        )
        messages.append({"role": "system", "content": system_prompt})

        # 对话历史（最近10条）
        if conversation_history:
            for conv in conversation_history[-10:]:
                messages.append({"role": conv.role, "content": conv.content})

        # 当前用户消息
        messages.append({"role": "user", "content": user_message})

        return messages


prompt_service = PromptService()