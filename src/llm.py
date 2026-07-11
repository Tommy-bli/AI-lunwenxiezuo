"""DeepSeek Chat API 客户端封装。"""
from openai import OpenAI
from src.config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL

_client = None


def _get_client() -> OpenAI:
    global _client
    if _client is None:
        _client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_BASE_URL)
    return _client


def chat(system_prompt: str, user_message: str, temperature: float = 0.7) -> str:
    """调用 DeepSeek Chat API，返回回复文本。

    Args:
        system_prompt: 系统提示词
        user_message: 用户消息
        temperature: 温度参数（0=确定性，1=创造性）

    Returns:
        LLM 回复的文本内容
    """
    client = _get_client()
    response = client.chat.completions.create(
        model=DEEPSEEK_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
        temperature=temperature,
    )
    return response.choices[0].message.content
