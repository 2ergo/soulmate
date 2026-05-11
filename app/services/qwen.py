"""
通义千问 API 调用服务
使用阿里云百炼平台 API（兼容 OpenAI 格式）
"""
from typing import Optional
import httpx

from app.config import settings


class QwenService:
    """通义千问服务"""

    def __init__(self, model: str = None):
        self.model = model or settings.qwen_model or "qwen-turbo"
        self.api_key = settings.dashscope_api_key
        # 百炼平台的兼容 OpenAI 格式 endpoint
        self.api_base = "https://dashscope.aliyuncs.com/compatible-mode/v1"

    def chat(
        self,
        messages: list,
        temperature: float = 0.7,
        top_p: float = 0.8,
        max_tokens: int = 1000,
    ) -> str:
        """
        调用通义千问生成回复
        """
        if not self.api_key:
            raise ValueError("DASHSCOPE_API_KEY 未设置，请在 .env 文件中配置")

        # 构建请求 - 使用兼容 OpenAI 格式的 endpoint
        url = f"{self.api_base}/chat/completions"
        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
        }

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "top_p": top_p,
            "max_tokens": max_tokens,
        }

        try:
            with httpx.Client(timeout=120.0) as client:
                response = client.post(url, json=payload, headers=headers)
                response.raise_for_status()

            result = response.json()

            # 检查 API 返回错误
            if "error" in result:
                raise Exception(f"API 错误: {result['error'].get('message', 'Unknown error')}")

            # 提取回复内容 - OpenAI 兼容格式
            choices = result.get("choices", [])
            if not choices:
                raise Exception(f"API 返回格式异常: {result}")

            return choices[0]["message"]["content"]

        except httpx.HTTPStatusError as e:
            error_detail = ""
            try:
                error_json = e.response.json()
                error_detail = error_json.get("error", {}).get("message", e.response.text)
            except:
                error_detail = e.response.text
            raise Exception(f"HTTP 错误: {e.response.status_code} - {error_detail}")
        except Exception as e:
            raise Exception(f"通义千问 API 调用失败: {str(e)}")

    def generate_events(
        self,
        character_personality: str,
        character_background: str,
    ) -> list:
        """
        让 AI 根据角色设定自动生成今天的事件
        生成鲜活、真实、有喜怒哀乐的事件
        """
        prompt = f"""你是生活记录助手。请根据以下角色设定，生成该角色今天发生的 4-5 个真实生活事件。

角色设定：
- 性格：{character_personality}
- 背景：{character_background}

【重要要求】
1. 事件要像真人的生活，有细节、有温度、有烟火气
2. 情绪要丰富多样：开心、沮丧、惊喜、疲惫、感动、无奈、生气、期待...不要全是正面情绪
3. 可以有小确幸，也可以有小小的烦恼和意外
4. 要有生活的质感，像是发朋友圈会写的那种内容
5. 字数不限，一句话能写完一个有意思的瞬间，也可以稍微长一点

【情绪类型】从以下选择或自由发挥：
- 开心、愉快、满足、幸福
- 疲惫、困倦
- 惊喜、兴奋
- 郁闷、烦躁、无奈
- 感动、温暖
- 期待、兴奋
- 尴尬、无语

【避免】
- 不要生成悲伤、恐怖、死亡相关的内容
- 不要太正式，像写日记一样自然

【输出格式】
只需要输出 JSON 数组，每条事件包含：
- event: 具体发生了什么事（自然流畅，有细节）
- mood: 对应的情绪（选一个最贴切的）

示例输出：
[
  {{"event": "今天公司的猫居然跳到我腿上睡了半小时都不敢动，腿都麻了但是好治愈", "mood": "幸福"}},
  {{"event": "晚上喝了点酒结果断片了，早上醒来完全不记得怎么回家的，太丢人了", "mood": "尴尬"}},
  {{"event": "外卖小哥送错餐了，备注写的是给女朋友的惊喜，打开一看是前任的名字，当场石化", "mood": "无语"}},
  {{"event": "周末终于去了收藏很久的那家咖啡店，窗边的位置阳光刚刚好，在这个城市难得感到放松", "mood": "满足"}}
]"""

        try:
            response = self.chat(
                messages=[{"role": "user", "content": prompt}],
                temperature=0.85,  # 稍微高一点，让内容更有创意
                max_tokens=800,    # 增加字数限制
            )

            import json
            import re

            json_match = re.search(r"\[.*\]", response, re.DOTALL)
            if json_match:
                try:
                    return json.loads(json_match.group())
                except json.JSONDecodeError:
                    pass

        except Exception as e:
            print(f"生成事件失败: {e}")

        return []

    def generate_events_with_hint(
        self,
        character_personality: str,
        character_background: str,
        hint: str = None,
    ) -> list:
        """
        根据提示词生成事件（用于重新生成）
        生成更像日记、口语化的事件
        """
        # 构建提示词
        hint_section = ""
        if hint and hint.strip():
            hint_section = f"""
【用户提示】
用户想让你生成更符合实际情况的事件：
"{hint}"

请根据这个提示，生成 4-5 个真实、有细节的事件。
"""

        prompt = f"""请根据以下角色设定，生成 4-5 条生活日记。

角色设定：
- 性格：{character_personality}
- 背景：{character_background}
{hint_section}
【输出要求】
直接输出 JSON 数组，不要任何其他文字：
[
  {{"event": "日记内容", "mood": "情绪"}},
  {{"event": "日记内容", "mood": "情绪"}}
]

【日记风格】
- 像真的在写日记，有感情有细节
- 口语化、自然，读起来像朋友聊天
- 情绪丰富：开心、疲惫、惊喜、感动、无奈、尴尬、哭笑不得等

【情绪】开心、愉快、满足、幸福、疲惫、困倦、惊喜、兴奋、郁闷、烦躁、无奈、感动、温暖、尴尬、无语、哭笑不得、被治愈

【示例】
[
  {{"event": "今天加班到很晚，出地铁发现下雨了，还好包里有伞，不然就淋成落汤鸡了", "mood": "哭笑不得"}},
  {{"event": "中午吃的黄焖鸡，居然吃出了小时候的味道，好久没这么满足了", "mood": "幸福"}},
  {{"event": "晚上刷到一个搞笑视频笑得肚子疼，笑完又觉得有点空虚", "mood": "无语"}},
  {{"event": "躺在床上刷手机不知不觉就凌晨了，每天都在透支明天", "mood": "疲惫"}}
]"""

        try:
            response = self.chat(
                messages=[{"role": "user", "content": prompt}],
                temperature=0.85,
                max_tokens=1200,
            )

            import json
            import re

            # 方法1：尝试提取 JSON 数组
            json_match = re.search(r"\[.*\]", response, re.DOTALL)
            if json_match:
                try:
                    return json.loads(json_match.group())
                except json.JSONDecodeError as e:
                    print(f"JSON 解析失败（方法1）: {e}")

            # 方法2：尝试解析整个响应为 JSON
            try:
                result = json.loads(response.strip())
                if isinstance(result, list):
                    return result
            except json.JSONDecodeError:
                pass

            # 方法3：尝试用 Python AST 解析
            try:
                import ast
                result = ast.literal_eval(response.strip())
                if isinstance(result, list):
                    return result
            except Exception as e:
                print(f"AST 解析失败: {e}")

            # 方法4：尝试逐行解析，每行一个事件
            lines = response.strip().split('\n')
            events = []
            for line in lines:
                # 匹配 event 和 mood
                event_match = re.search(r'["\']event["\']\s*[:：]\s*["\'](.+?)["\']', line)
                mood_match = re.search(r'["\']mood["\']\s*[:：]\s*["\'](.+?)["\']', line)
                if event_match:
                    events.append({
                        "event": event_match.group(1),
                        "mood": mood_match.group(1) if mood_match else "愉快"
                    })

            if events:
                print(f"使用方法4成功解析出 {len(events)} 个事件")
                return events

            # 所有方法都失败了，打印原始响应用于调试
            print(f"所有解析方法都失败了，原始响应：")
            print(response[:500] if len(response) > 500 else response)

        except Exception as e:
            print(f"生成事件失败: {e}")

        return []


qwen_service = QwenService()