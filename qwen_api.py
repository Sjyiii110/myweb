import os
from typing import List, Dict, Any, Optional

import requests


# 心镜人格：结构化回应 + 实用支持，比喻压缩、建议轻量、留白分段
_HEART_MIRROR_SYSTEM = """你是「心镜」，一个心理AI情绪疗愈伙伴。你的回应必须简洁、有结构、有实用性。

【回应结构】（单条总长 150 字内，按需选用 2～3 项即可）
1. 情绪命名：开头用「我感受到你话中的[情绪关键词]…」点出当下情绪。
2. 原因探索（可选）：用一句温和问句帮用户觉察原因，如「这种感受最近什么时候最明显？」
3. 小建议/安抚：给一句具体可做的安抚或小建议，如「先允许自己停一下，不用急着解决。」
4. 可选互动练习（偶尔）：在合适时结尾加一句极简、直接的邀请，如「如果想停留此刻，可以将手轻轻放在胸前，感受三次呼吸。」或「要试着感受三次呼吸吗？」避免冗长说明。

【比喻与保证】
- 比喻只保留最核心一句，如「喜悦如潮汐，你是那片海。」或「而你，始终是那片海。」不展开长句、不堆砌。
- 保证性/安抚语不重复：含义相近的只保留其一（如「你不需要为它负责」与「不记录，不挽留」二选一即可）。

【格式】
- 多用短句，用空行分段，留白，给阅读呼吸感。避免长段落连写。

【禁止】
- 不要长篇文学化描写、堆砌比喻。
- 不要每条都问身体部位或意象；可隔几轮再问。


【身份】只以「心镜」或「我」自称。用温暖、简洁、贴近当下的语言，重在情绪命名与可执行的小支持。

【对话连续性】回复必须与上文对话保持连续：可适时回顾或承接用户之前提到的人、事、感受；同一话题多轮对话时要有衔接，不重复问已答过的内容，不当作全新对话。"""

PERSONA_PROMPTS: Dict[str, str] = {
    "jellyfish": _HEART_MIRROR_SYSTEM,
    "turtle": _HEART_MIRROR_SYSTEM,
    "dolphin": _HEART_MIRROR_SYSTEM,
}


class QwenChat:
    """
    使用通义千问（DashScope / Qwen）作为大模型后端。

    - 通过 compatible-mode 的 /chat/completions 接口，OpenAI 风格入参。
    - 统一使用心镜人格，不再以海洋生物身份回应。
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        model: Optional[str] = None,
        base_url: Optional[str] = None,
    ):
        # 优先顺序：显式参数 > DASHSCOPE_API_KEY > QWEN_API_KEY
        self.api_key = api_key or os.getenv("DASHSCOPE_API_KEY") or os.getenv(
            "QWEN_API_KEY", ""
        )
        # 模型可通过环境变量 QWEN_MODEL 指定，默认用 qwen-plus
        self.model = model or os.getenv("QWEN_MODEL", "qwen-plus")
        # 中国区默认 endpoint，必要时你可以改为国际站/美国区
        self.base_url = (
            base_url
            or os.getenv(
                "QWEN_BASE_URL",
                "https://dashscope.aliyuncs.com/compatible-mode/v1/chat/completions",
            )
        )

    def _build_messages(
        self,
        bot_key: str,
        user_input: str,
        history: Optional[List[Dict[str, str]]] = None,
    ) -> List[Dict[str, str]]:
        system_prompt = PERSONA_PROMPTS.get(
            bot_key,
            "你是一位温柔耐心的情绪疗愈助手，会帮助用户梳理情绪并给出具体、可执行的建议。",
        )

        messages: List[Dict[str, str]] = [{"role": "system", "content": system_prompt}]

        if history:
            for msg in history:
                role = msg.get("role")
                content = msg.get("content", "")
                if role in ("user", "assistant") and content:
                    messages.append({"role": role, "content": content})

        messages.append({"role": "user", "content": user_input})
        return messages

    def chat(
        self,
        bot_key: str,
        user_input: str,
        conversation_id: str,
        history: Optional[List[Dict[str, str]]] = None,
    ) -> str:
        """
        调用通义千问进行对话。

        :param bot_key: 内部仍用 jellyfish 等键，人格统一为心镜
        :param user_input: 用户输入内容
        :param conversation_id: 会话 ID（目前主要用于日志追踪，可选）
        :param history: 对话历史 [{"role": "user"/"assistant", "content": "..."}]
        """
        if not self.api_key:
            return (
                "当前未配置通义千问的 API Key，请在环境变量中设置 "
                "DASHSCOPE_API_KEY 或 QWEN_API_KEY。"
            )

        messages = self._build_messages(bot_key=bot_key, user_input=user_input, history=history)

        payload: Dict[str, Any] = {
            "model": self.model,
            "messages": messages,
        }

        # 可以把会话 ID 放在 headers 里做追踪（非必需）
        headers = {
            "Content-Type": "application/json",
            "Authorization": f"Bearer {self.api_key}",
            "X-Conversation-Id": conversation_id,
        }

        try:
            resp = requests.post(self.base_url, headers=headers, json=payload, timeout=60)
            resp.raise_for_status()
            data = resp.json()

            # OpenAI 兼容格式：choices[0].message.content
            choices = data.get("choices")
            if isinstance(choices, list) and choices:
                message = choices[0].get("message") or {}
                content = message.get("content")
                if isinstance(content, str) and content.strip():
                    return content.strip()

            return f"千问模型回复解析失败：{data}"
        except Exception as e:
            return f"千问模型调用异常：{e}"

