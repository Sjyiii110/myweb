import os
from typing import List, Dict, Any, Optional

import requests


class CozeChat:
    """
    对 Coze API 做一层简单封装，方便按不同机器人（海洋生物人格）调用。

    提示：
    - 实际上线前，请根据最新 Coze 官方文档确认 base_url 和请求字段。
    - 这里示例使用用户给出的字段结构：bot_id / user_input / conversation_id / history / stream。
    """

    def __init__(self, api_key: Optional[str] = None):
        # 如果传入 api_key，则所有机器人共用该 key；
        # 否则优先使用每个机器人各自的环境变量，再退回全局 COZE_API_KEY。
        self.api_key = api_key or os.getenv("COZE_API_KEY", "")
        # 示例 URL，可根据官方文档调整
        self.base_url = "https://api.coze.cn/v1/bot/get_online_info"

    def _resolve_api_key(self, bot_key: str) -> str:
        """
        根据 bot_key 选择对应的 API Key。

        优先级：
        1. 显式传入的 self.api_key
        2. 环境变量 COZE_API_KEY_{BOT_KEY大写}，如：
           - COZE_API_KEY_JELLYFISH
           - COZE_API_KEY_TURTLE
           - COZE_API_KEY_DOLPHIN
        3. 全局 COZE_API_KEY
        """
        if self.api_key:
            return self.api_key

        env_name = f"COZE_API_KEY_{bot_key.upper()}"
        per_bot_key = os.getenv(env_name, "")
        if per_bot_key:
            return per_bot_key

        return os.getenv("COZE_API_KEY", "")

    def chat(
        self,
        bot_key: str,
        bot_id: str,
        user_input: str,
        conversation_id: str,
        history: Optional[List[Dict[str, str]]] = None,
    ) -> str:
        """
        调用指定 Coze 机器人进行对话。

        :param bot_key: 机器人别名（jellyfish / turtle / dolphin）
        :param bot_id: Coze 机器人 ID（字符串）
        :param user_input: 用户输入内容
        :param conversation_id: 会话 ID（使用用户 session_id 保证记忆连续）
        :param history: 对话历史，格式为 [{"role": "user"/"assistant", "content": "..."}]
        :return: 机器人回复文本（出错时返回错误信息）
        """
        api_key = self._resolve_api_key(bot_key)
        if not api_key:
            return (
                "深海伙伴当前未配置 COZE_API_KEY，"
                "请在环境变量中设置：COZE_API_KEY 或 "
                "COZE_API_KEY_JELLYFISH / COZE_API_KEY_TURTLE / COZE_API_KEY_DOLPHIN。"
            )

        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

        messages: List[Dict[str, str]] = []
        if history:
            messages.extend(history)
        messages.append({"role": "user", "content": user_input})

        data: Dict[str, Any] = {
            "bot_id": str(bot_id),
            "user_input": user_input,
            "conversation_id": conversation_id,
            "history": messages,
            "stream": False,
        }

        try:
            resp = requests.post(self.base_url, headers=headers, json=data, timeout=30)
            resp.raise_for_status()
            resp_data = resp.json()
            # 返回结构根据实际 API 做适配，这里做一个比较宽松的处理
            if isinstance(resp_data, dict):
                if resp_data.get("code") == 0 and "data" in resp_data:
                    data_field = resp_data["data"]
                    # 假设 data 里有 reply 字段
                    if isinstance(data_field, dict) and "reply" in data_field:
                        return str(data_field["reply"])
                # 如果结构不同，尝试直接提取 message / content 等字段
                for key in ("message", "content", "reply"):
                    if key in resp_data:
                        return str(resp_data[key])
            return f"机器人回复解析失败：{resp_data}"
        except Exception as e:
            return f"Coze API 调用异常：{e}"


# 机器人 ID 映射：与前端 seaCreature 选择对应
# 根据你最新提供的 botid 更新：
# 海龟：7599926099251642395
# 水母：7599920311898865714
# 海豚：7599928613110087731
BOT_MAP = {
    "jellyfish": "7599920311898865714",   # 水母-温柔体贴
    "turtle": "7599926099251642395",      # 海龟-热情憨厚
    "dolphin": "7599928613110087731",     # 海豚-幽默风趣
}

