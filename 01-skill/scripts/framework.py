"""论文框架生成模块：调用 LLM 梳理论证逻辑、生成大纲。"""
from config import DEEPSEEK_API_KEY
from llm import chat
from prompts import build_framework_prompt


def generate_framework(
    literatures: list[dict], ideas: list[dict], discipline: str = "general",
    personal_style: str = "",
) -> str:
    parts = []
    if ideas:
        parts.append("## 我的研究想法")
        for i, idea in enumerate(ideas, 1):
            parts.append(f"{i}. {idea['content']}")
    if literatures:
        parts.append("## 文献素材")
        for i, lit in enumerate(literatures, 1):
            title = lit.get("title", f"文献{i}")
            authors = lit.get("authors", "")
            header = f"### 文献{i}: {title}"
            if authors: header += f" ({authors})"
            parts.append(header)
            parts.append(lit.get("snippet", ""))

    if not ideas and not literatures:
        return "请先添加研究想法或文献素材。"
    if not DEEPSEEK_API_KEY or DEEPSEEK_API_KEY == "your_api_key_here":
        return "请先在 .env 文件中配置 DEEPSEEK_API_KEY。"

    user_message = "\n\n".join(parts)
    system_prompt = build_framework_prompt(discipline, personal_style=personal_style)
    return chat(system_prompt, user_message, temperature=0.7)
