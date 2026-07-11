"""学术表达润色模块：初稿生成 + 润色 + 逻辑审查。"""
from src.config import DEEPSEEK_API_KEY
from src.llm import chat
from src.prompts import (
    build_polish_prompt,
    build_draft_prompt,
    ARGUMENT_ANALYSIS_PROMPT,
)


def _check_api_key() -> bool:
    if not DEEPSEEK_API_KEY or DEEPSEEK_API_KEY == "your_api_key_here":
        return False
    return True


def generate_draft(
    paper_title: str,
    section_title: str,
    ideas: list[str],
    literatures: list[dict],
    discipline: str = "general",
    section_role: str = "核心论述",
    personal_style: str = "",
) -> str:
    """AI 生成章节初稿。

    Args:
        paper_title: 论文标题
        section_title: 当前章节标题
        ideas: 研究想法文本列表
        literatures: 文献素材列表
        discipline: 学科 key
        section_role: 章节角色（引言/文献综述/方法论/核心论述/结论）

    Returns:
        AI 生成的章节初稿文本
    """
    if not _check_api_key():
        return "请先在 .env 文件中配置 DEEPSEEK_API_KEY。"

    # 拼接文献素材
    lit_parts = []
    for i, lit in enumerate(literatures, 1):
        title = lit.get("title", f"文献{i}")
        snippet = lit.get("snippet", "")
        authors = lit.get("authors", "")
        if authors:
            lit_parts.append(f"[文献{i}] {authors}. {title}\n{snippet[:800]}")
        else:
            lit_parts.append(f"[文献{i}] {title}\n{snippet[:800]}")

    literature_text = "\n\n---\n\n".join(lit_parts) if lit_parts else ""

    system_prompt = build_draft_prompt(
        discipline=discipline,
        paper_title=paper_title,
        section_title=section_title,
        ideas=ideas if ideas else [],
        literature_text=literature_text,
        section_role=section_role,
        personal_style=personal_style,
    )

    return chat(system_prompt, "请撰写初稿。", temperature=0.7)


def polish_content(
    raw_text: str,
    section_title: str = "",
    discipline: str = "general",
    round_num: int = 1,
    personal_style: str = "",
) -> str:
    """润色学术表达：口语转书面、术语统一、逻辑衔接。

    Args:
        raw_text: 用户原始草稿
        section_title: 所在章节标题
        discipline: 学科 key
        round_num: 迭代轮次（1=初始润色，2+=多轮迭代）

    Returns:
        LLM 返回的润色结果（含修改说明和逻辑建议）
    """
    if not raw_text.strip():
        return "内容为空，无法润色。"

    if not _check_api_key():
        return "请先在 .env 文件中配置 DEEPSEEK_API_KEY。"

    context = f"## 当前章节: {section_title}\n\n" if section_title else ""
    user_message = context + raw_text

    system_prompt = build_polish_prompt(discipline, round_num, personal_style=personal_style)
    return chat(system_prompt, user_message, temperature=0.5)


def check_logic(content: str, section_title: str = "") -> str:
    """结构化论证体检：四维分析（论点映射/逻辑跳跃/反例/补证建议）。

    Args:
        content: 待检查的文本
        section_title: 所在章节标题

    Returns:
        结构化论证体检报告
    """
    if not content.strip():
        return "内容为空。"

    if not _check_api_key():
        return "请先在 .env 文件中配置 DEEPSEEK_API_KEY。"

    # 如果内容包含修改说明，只取正文部分
    if "## 修改说明" in content:
        content = content.split("## 修改说明")[0]

    context = f"## 审稿章节: {section_title}\n\n" if section_title else ""
    user_message = context + content

    return chat(ARGUMENT_ANALYSIS_PROMPT, user_message, temperature=0.3)
