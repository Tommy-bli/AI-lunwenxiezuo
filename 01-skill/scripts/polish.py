"""学术表达润色模块：初稿生成 + 润色 + 逻辑审查。"""
from config import DEEPSEEK_API_KEY
from llm import chat
from prompts import build_polish_prompt, build_draft_prompt, ARGUMENT_ANALYSIS_PROMPT


def _check_api_key() -> bool:
    return bool(DEEPSEEK_API_KEY and DEEPSEEK_API_KEY != "your_api_key_here")


def generate_draft(paper_title, section_title, ideas, literatures,
                   discipline="general", section_role="核心论述", personal_style="") -> str:
    if not _check_api_key(): return "请先在 .env 文件中配置 DEEPSEEK_API_KEY。"
    lit_parts = []
    for i, lit in enumerate(literatures, 1):
        title = lit.get("title", f"文献{i}")
        snippet = lit.get("snippet", "")
        authors = lit.get("authors", "")
        header = f"[文献{i}] {authors}. {title}" if authors else f"[文献{i}] {title}"
        lit_parts.append(f"{header}\n{snippet[:800]}")
    literature_text = "\n\n---\n\n".join(lit_parts) if lit_parts else ""
    system_prompt = build_draft_prompt(discipline=discipline, paper_title=paper_title,
        section_title=section_title, ideas=ideas or [], literature_text=literature_text,
        section_role=section_role, personal_style=personal_style)
    return chat(system_prompt, "请撰写初稿。", temperature=0.7)


def polish_content(raw_text, section_title="", discipline="general", round_num=1,
                   personal_style="") -> str:
    if not raw_text.strip(): return "内容为空，无法润色。"
    if not _check_api_key(): return "请先在 .env 文件中配置 DEEPSEEK_API_KEY。"
    context = f"## 当前章节: {section_title}\n\n" if section_title else ""
    system_prompt = build_polish_prompt(discipline, round_num, personal_style=personal_style)
    return chat(system_prompt, context + raw_text, temperature=0.5)


def check_logic(content, section_title="") -> str:
    if not content.strip(): return "内容为空。"
    if not _check_api_key(): return "请先在 .env 文件中配置 DEEPSEEK_API_KEY。"
    if "## 修改说明" in content: content = content.split("## 修改说明")[0]
    context = f"## 审稿章节: {section_title}\n\n" if section_title else ""
    return chat(ARGUMENT_ANALYSIS_PROMPT, context + content, temperature=0.3)
