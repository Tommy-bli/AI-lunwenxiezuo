"""AI 论文写作助手 — Streamlit 主应用。"""
import sys

sys.path.insert(0, ".")

import streamlit as st
from src.config import DEEPSEEK_API_KEY
from src.db import (
    init_db, create_paper, list_papers, get_paper,
    update_paper_title, update_paper_discipline, delete_paper,
    add_literature, get_literatures, delete_literature,
    update_literature_formatted,
    add_idea, get_ideas, delete_idea,
    add_outline, get_outlines, clear_outlines, update_outline_content,
    add_polish_round, get_polish_history,
    add_style_profile, list_style_profiles, get_style_profile,
    delete_style_profile, update_paper_style,
)
from src.session import init_session, get, set_
from src.framework import generate_framework
from src.polish import polish_content, generate_draft, check_logic

# 向后兼容别名
analyze_argument = check_logic
from src.prompts import DISCIPLINE_STYLES
from src.reference import format_gb7714, format_all_gb7714

# ============================================================
# 页面配置
# ============================================================
st.set_page_config(
    page_title="AI 论文写作助手",
    page_icon="",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ============================================================
# CSS — 浅灰白统一色调
# ============================================================
st.markdown("""
<style>
    .stApp { background-color: #f8f9fa; }

    .main-header {
        color: #2c3e50; font-size: 1.4rem; font-weight: 600;
        margin-bottom: 0.8rem;
    }
    .sub-header { color: #5f6368; font-size: 0.9rem; margin-bottom: 1rem; }

    .step-bar { display: flex; gap: 4px; margin-bottom: 1rem; flex-wrap: wrap; }
    .step-dot {
        padding: 5px 14px; border-radius: 16px; font-size: 0.8rem;
        background: #e8eaed; color: #5f6368; white-space: nowrap;
    }
    .step-dot.active { background: #1a73e8; color: white; }

    .card {
        background: white; border-radius: 8px; padding: 1.2rem;
        border: 1px solid #e0e0e0; box-shadow: 0 1px 3px rgba(0,0,0,0.05);
        margin-bottom: 0.8rem;
    }
    .card-title { color: #2c3e50; font-size: 1rem; font-weight: 600; margin-bottom: 0.5rem; }

    .polished {
        background: #f8f9fa; border-left: 4px solid #1a73e8;
        padding: 1rem; border-radius: 4px; margin: 0.5rem 0;
    }
    .ai-tip {
        background: #fff8e1; border-left: 4px solid #f9a825;
        padding: 0.8rem; border-radius: 4px; margin: 0.5rem 0;
        font-size: 0.9rem;
    }

    /* 论证体检报告 — 严重等级标记 */
    .sev-critical {
        display: inline-block; background: #d93025; color: white;
        padding: 2px 8px; border-radius: 3px; font-size: 0.75rem;
        font-weight: 600; margin-right: 4px;
    }
    .sev-important {
        display: inline-block; background: #e37400; color: white;
        padding: 2px 8px; border-radius: 3px; font-size: 0.75rem;
        font-weight: 600; margin-right: 4px;
    }
    .sev-suggest {
        display: inline-block; background: #188038; color: white;
        padding: 2px 8px; border-radius: 3px; font-size: 0.75rem;
        font-weight: 600; margin-right: 4px;
    }
    .argument-report {
        background: white; border: 1px solid #e0e0e0;
        border-radius: 8px; padding: 1.5rem; margin: 1rem 0;
        box-shadow: 0 1px 3px rgba(0,0,0,0.05);
    }
    .argument-report h1 { font-size: 1.2rem; color: #2c3e50; margin-top: 0; }
    .argument-report h2 { font-size: 1rem; color: #2c3e50; border-bottom: 1px solid #e8eaed; padding-bottom: 0.3rem; }
    .argument-report table { width: 100%; border-collapse: collapse; font-size: 0.85rem; }
    .argument-report th { background: #f1f3f4; text-align: left; padding: 6px 10px; }
    .argument-report td { padding: 6px 10px; border-bottom: 1px solid #e8eaed; }
    .argument-report blockquote {
        border-left: 3px solid #dadce0; margin: 0.5rem 0; padding: 0.3rem 0.8rem;
        color: #5f6368; font-style: italic; background: #fafafa;
    }

    .metric-box {
        background: white; border-radius: 8px; padding: 1rem;
        border: 1px solid #e0e0e0; text-align: center;
    }
    .metric-num { font-size: 2rem; font-weight: 700; color: #2c3e50; }
    .metric-label { font-size: 0.8rem; color: #9e9e9e; }

    hr { border-color: #e0e0e0; margin: 0.8rem 0; }

    .sidebar-footer { color: #9e9e9e; font-size: 0.75rem; text-align: center; }

    /* 修复 Streamlit 按钮间距 */
    .stButton > button { width: 100%; }
    div[data-testid="column"] .stButton > button { width: 100%; }
</style>
""", unsafe_allow_html=True)


def _render_argument_report(markdown_text: str):
    """渲染论证体检报告：将 [严重]/[重要]/[建议] 替换为 CSS 颜色徽章。"""
    import re

    text = markdown_text
    text = re.sub(r'\[严重\]', '<span class="sev-critical">严重</span>', text)
    text = re.sub(r'\[重要\]', '<span class="sev-important">重要</span>', text)
    text = re.sub(r'\[建议\]', '<span class="sev-suggest">建议</span>', text)

    st.markdown(
        f'<div class="argument-report">{text}</div>',
        unsafe_allow_html=True,
    )


def _get_personal_style(paper_id: int | None) -> str:
    """获取当前论文关联的个人风格指令。"""
    if not paper_id:
        return ""
    paper = get_paper(paper_id)
    if not paper or not paper.get("style_profile_id"):
        return ""
    profile = get_style_profile(paper["style_profile_id"])
    if not profile:
        return ""
    return profile.get("instructions", "")


# ============================================================
# 初始化
# ============================================================
init_db()
init_session()

# ============================================================
# 侧边栏 — 论文管理
# ============================================================
with st.sidebar:
    st.markdown('<div class="main-header">AI 论文写作助手</div>', unsafe_allow_html=True)
    st.markdown('<div class="sub-header">研究助理 | 梳理论证 | 学术润色</div>', unsafe_allow_html=True)

    # API Key
    if not DEEPSEEK_API_KEY:
        api_key = st.text_input("DeepSeek API Key", type="password",
                                placeholder="sk-...",
                                help="在项目 .env 文件中设置 DEEPSEEK_API_KEY")
        if api_key:
            import os
            os.environ["DEEPSEEK_API_KEY"] = api_key
        else:
            st.warning("请设置 DeepSeek API Key")
            st.stop()

    st.divider()

    # 新建论文
    if st.button("新建论文", type="primary", use_container_width=True):
        pid = create_paper()
        set_("current_paper_id", pid)
        set_("current_step", "input")
        st.rerun()

    # 论文列表
    st.markdown("**论文列表**")
    papers = list_papers()
    if not papers:
        st.caption("暂无论文，点击上方按钮新建")

    for p in papers:
        title_display = p["title"] if p["title"].strip() else f"未命名 #{p['id']}"
        # 截断过长标题
        short = title_display[:18] + "..." if len(title_display) > 18 else title_display

        col1, col2, col3 = st.columns([5, 1, 1])
        with col1:
            if st.button(short, key=f"sel_{p['id']}", use_container_width=True,
                         type="secondary" if get("current_paper_id") != p["id"] else "primary"):
                set_("current_paper_id", p["id"])
                set_("current_step", "input")
                st.rerun()
        with col3:
            if st.button("x", key=f"del_{p['id']}", help="删除论文"):
                delete_paper(p["id"])
                if get("current_paper_id") == p["id"]:
                    set_("current_paper_id", None)
                    set_("current_step", "select")
                st.rerun()

    # ── 学科风格选择器 ──
    if get("current_paper_id"):
        paper_for_disc = get_paper(get("current_paper_id"))
        if paper_for_disc:
            disc_keys = list(DISCIPLINE_STYLES.keys())
            disc_labels = [DISCIPLINE_STYLES[k]["name"] for k in disc_keys]
            current_disc = paper_for_disc.get("discipline", "general")
            try:
                disc_idx = disc_keys.index(current_disc)
            except ValueError:
                disc_idx = 0
            st.divider()
            st.caption("学科风格")
            selected_disc = st.selectbox(
                "选择学科",
                range(len(disc_keys)),
                format_func=lambda i: disc_labels[i],
                index=disc_idx,
                key="sidebar_discipline",
                label_visibility="collapsed",
            )
            disc_key = disc_keys[selected_disc]
            if disc_key != current_disc:
                update_paper_discipline(get("current_paper_id"), disc_key)
            set_("discipline", disc_key)

    # ── 个人风格 ──
    st.divider()
    st.caption("个人写作风格")
    profiles = list_style_profiles()

    if profiles:
        profile_names = {p["id"]: p["name"] for p in profiles}
        profile_ids = list(profile_names.keys())
        current_pid = get("current_paper_id")
        current_style_id = None
        if current_pid:
            cp = get_paper(current_pid)
            if cp:
                current_style_id = cp.get("style_profile_id")

        try:
            idx = profile_ids.index(current_style_id) if current_style_id in profile_ids else -1
        except ValueError:
            idx = -1

        options = ["（不使用个人风格）"] + [profile_names[pid] for pid in profile_ids]
        selected_style_label = st.selectbox(
            "选择风格档案",
            range(len(options)),
            format_func=lambda i: options[i],
            index=idx + 1 if idx >= 0 else 0,
            key="sidebar_style",
            label_visibility="collapsed",
        )
        if selected_style_label == 0:
            if current_style_id:
                update_paper_style(current_pid, None)
        else:
            chosen_id = profile_ids[selected_style_label - 1]
            if chosen_id != current_style_id:
                update_paper_style(current_pid, chosen_id)

    with st.expander("管理风格档案", expanded=False):
        uploaded_pdf = st.file_uploader(
            "上传你的论文 PDF", type=["pdf"],
            key="style_upload",
            help="上传一篇你写的好论文，AI 会学习你的写作风格",
        )
        style_name = st.text_input("风格名称", key="style_name",
                                    placeholder="例如: 我的统计学论文风格")
        if uploaded_pdf and style_name:
            if st.button("学习写作风格", type="primary", key="btn_learn_style"):
                import fitz, tempfile
                with tempfile.NamedTemporaryFile(delete=False, suffix=".pdf") as tmp:
                    tmp.write(uploaded_pdf.read())
                    tmp_path = tmp.name
                try:
                    doc = fitz.open(tmp_path)
                    text = "\n".join(page.get_text() for page in doc)
                    doc.close()
                finally:
                    os.unlink(tmp_path)

                from src.style_analyzer import extract_style
                profile = extract_style(text)

                sid = add_style_profile(
                    name=style_name,
                    source=uploaded_pdf.name,
                    discipline=get("discipline"),
                    features=profile["features"],
                    instructions=profile["style_instructions"],
                )
                st.success(f"风格已学习并保存: {style_name}")
                st.code(profile["style_instructions"], language=None)
                st.rerun()

        if profiles:
            st.caption("已保存的风格档案:")
            for p in profiles:
                col_a, col_b = st.columns([4, 1])
                with col_a:
                    st.caption(f"  {p['name']} (来源: {p['source'][:20]})")
                with col_b:
                    if st.button("x", key=f"del_style_{p['id']}"):
                        delete_style_profile(p["id"])
                        st.rerun()

    st.divider()
    st.markdown('<div class="sidebar-footer">Powered by DeepSeek</div>', unsafe_allow_html=True)

# ============================================================
# 主区域
# ============================================================
paper_id = get("current_paper_id")

if not paper_id:
    st.info("请在侧边栏新建或选择一篇论文")
    st.stop()

paper = get_paper(paper_id)
if not paper:
    st.error("论文不存在")
    st.stop()

# 步骤条
steps = [
    ("select", "概览"),
    ("input", "素材"),
    ("framework", "框架"),
    ("write_refine", "写作"),
    ("export", "导出"),
]
current_step = get("current_step")

step_html = '<div class="step-bar">'
for key, label in steps:
    cls = "step-dot active" if key == current_step else "step-dot"
    step_html += f'<span class="{cls}">{label}</span>'
step_html += "</div>"
st.markdown(step_html, unsafe_allow_html=True)

# ============================================================
# Step: 概览
# ============================================================
if current_step == "select":
    st.markdown("## 论文概览")

    # 标题编辑
    new_title = st.text_input(
        "论文标题", value=paper.get("title", ""),
        placeholder="输入论文标题...",
        key="overview_title",
    )
    if new_title != paper.get("title", ""):
        update_paper_title(paper_id, new_title)

    # 统计卡片
    lits_count = len(get_literatures(paper_id))
    outlines_count = len(get_outlines(paper_id))
    ideas_count = len(get_ideas(paper_id))

    col1, col2, col3 = st.columns(3)
    with col1:
        st.markdown(
            f'<div class="metric-box"><div class="metric-num">{lits_count}</div>'
            f'<div class="metric-label">文献素材</div></div>',
            unsafe_allow_html=True,
        )
    with col2:
        st.markdown(
            f'<div class="metric-box"><div class="metric-num">{outlines_count}</div>'
            f'<div class="metric-label">大纲条目</div></div>',
            unsafe_allow_html=True,
        )
    with col3:
        st.markdown(
            f'<div class="metric-box"><div class="metric-num">{ideas_count}</div>'
            f'<div class="metric-label">研究想法</div></div>',
            unsafe_allow_html=True,
        )

    st.divider()

    if st.button("进入写作流程", type="primary"):
        set_("current_step", "input")
        st.rerun()

# ============================================================
# Step: 素材输入
# ============================================================
elif current_step == "input":
    st.markdown("## 素材输入")

    # 标题
    new_title = st.text_input(
        "论文标题", value=paper.get("title", ""),
        placeholder="输入论文标题...",
        key="input_title",
    )
    if new_title != paper.get("title", ""):
        update_paper_title(paper_id, new_title)

    tab1, tab2 = st.tabs(["文献素材", "研究想法"])

    # --- 文献素材 ---
    with tab1:
        st.markdown("### 添加文献素材")
        st.caption("粘贴论文核心段落，同时填入来源信息用于自动生成参考文献。")

        col_a, col_b = st.columns(2)
        with col_a:
            lit_title = st.text_input("文献标题", key="lit_title",
                                      placeholder="论文/书籍标题")
            lit_authors = st.text_input("作者", key="lit_authors",
                                        placeholder="张三, 李四")
        with col_b:
            lit_ref_type = st.selectbox(
                "文献类型",
                ["J - 期刊论文", "M - 图书", "D - 学位论文", "EB - 电子资源"],
                key="lit_type",
            )
            lit_year = st.text_input("年份", key="lit_year", placeholder="2024")

        lit_snippet = st.text_area(
            "原文片段", height=150, key="lit_snippet",
            placeholder="粘贴文献的核心段落...",
        )

        if st.button("添加文献", type="primary", key="btn_add_lit"):
            if lit_title.strip() and lit_snippet.strip():
                ref_map = {
                    "J - 期刊论文": "J", "M - 图书": "M",
                    "D - 学位论文": "D", "EB - 电子资源": "EB",
                }
                add_literature(
                    paper_id,
                    ref_type=ref_map[lit_ref_type],
                    title=lit_title.strip(),
                    authors=lit_authors.strip(),
                    snippet=lit_snippet.strip(),
                    year=lit_year.strip(),
                )
                st.success("文献已添加")
                st.rerun()
            else:
                st.error("请至少填写文献标题和原文片段")

        # 已添加文献列表
        lits = get_literatures(paper_id)
        if lits:
            st.divider()
            st.markdown(f"### 已添加 ({len(lits)} 条)")
            for lit in lits:
                with st.expander(f"{lit['title'][:40]}", expanded=False):
                    st.caption(f"类型: {lit['ref_type']} | 作者: {lit['authors']} | 年份: {lit['year']}")
                    st.text(lit["snippet"][:500])
                    if st.button("删除此文献", key=f"del_lit_{lit['id']}"):
                        delete_literature(lit["id"])
                        st.rerun()

    # --- 研究想法 ---
    with tab2:
        st.markdown("### 添加研究想法")
        st.caption("记录研究方向、假设、论证思路 —— 这是论文的灵魂。")

        idea_text = st.text_area(
            "你的想法", height=150, key="idea_text",
            placeholder="例如：现有研究主要关注 A 对 B 的影响，但忽略了 C 的中介作用..."
        )

        if st.button("添加想法", type="primary", key="btn_add_idea"):
            if idea_text.strip():
                add_idea(paper_id, idea_text.strip())
                st.success("想法已记录")
                st.rerun()
            else:
                st.error("请输入你的想法")

        ideas = get_ideas(paper_id)
        if ideas:
            st.divider()
            st.markdown(f"### 已记录 ({len(ideas)} 条)")
            for i, idea in enumerate(ideas, 1):
                st.markdown(f"**{i}.** {idea['content']}")
                if st.button("删除", key=f"del_idea_{idea['id']}"):
                    delete_idea(idea["id"])
                    st.rerun()

    # 导航
    st.divider()
    col1, col2, col3 = st.columns([1, 1, 1])
    with col1:
        if st.button("返回概览", key="nav_input_back"):
            set_("current_step", "select")
            st.rerun()
    with col3:
        lits_count = len(get_literatures(paper_id))
        ideas_count = len(get_ideas(paper_id))
        if st.button("下一步: 生成框架", type="primary", key="nav_input_next"):
            if lits_count == 0 and ideas_count == 0:
                st.error("请先添加至少一条文献素材或研究想法")
            else:
                set_("current_step", "framework")
                st.rerun()

# ============================================================
# Step: 框架生成
# ============================================================
elif current_step == "framework":
    st.markdown("## AI 框架生成")

    lits = get_literatures(paper_id)
    ideas = get_ideas(paper_id)

    # 显示输入摘要
    with st.expander(f"已输入: {len(lits)} 条文献 + {len(ideas)} 条想法", expanded=False):
        if ideas:
            st.markdown("**研究想法:**")
            for i, idea in enumerate(ideas, 1):
                st.markdown(f"- {idea['content'][:120]}")
        if lits:
            st.markdown("**文献素材:**")
            for lit in lits:
                st.markdown(f"- {lit['title'][:60]}")

    # 生成按钮
    if st.button("AI 生成论文框架", type="primary", key="btn_gen_fw"):
        discipline = get("discipline")
        with st.spinner(f"AI 正在按 {DISCIPLINE_STYLES[discipline]['name']} 风格分析素材..."):
            try:
                fw_text = generate_framework(
                    lits, ideas, discipline=discipline,
                    personal_style=_get_personal_style(paper_id),
                )
                set_("framework_text", fw_text)
            except Exception as e:
                st.error(f"生成失败: {e}")

    framework_text = get("framework_text")

    if framework_text:
        st.divider()
        st.markdown("### AI 生成的论文框架")
        st.markdown(framework_text)

        st.divider()
        st.markdown("### 确认并编辑大纲")
        st.caption("AI 会根据你编辑后的大纲来组织章节。请确保大纲格式正确。")

        edited = st.text_area(
            "编辑大纲",
            value=framework_text,
            height=350,
            key="edited_framework",
            help="一级标题用「一、」格式，二级用「1.1」格式，三级用「1.1.1」格式",
        )

        if st.button("保存为正式大纲", type="primary", key="btn_save_fw"):
            clear_outlines(paper_id)
            order = 0
            for line in edited.split("\n"):
                line = line.strip()
                if not line or line.startswith("#"):
                    continue

                # 三级: 1.1.1
                if line.count(".") >= 2 and line[0].isdigit():
                    add_outline(paper_id, line, level=3, sort_order=order)
                    order += 1
                # 二级: 1.1
                elif line[0].isdigit() and "." in line[:5]:
                    add_outline(paper_id, line, level=2, sort_order=order)
                    order += 1
                # 一级: 一、二、...
                elif any(line.startswith(f"{c}、") for c in
                         "一二三四五六七八九十"):
                    add_outline(paper_id, line, level=1, sort_order=order)
                    order += 1

            saved_count = len(get_outlines(paper_id))
            if saved_count > 0:
                st.success(f"大纲已保存，共 {saved_count} 条")
                st.rerun()
            else:
                st.error("未能解析出大纲条目，请检查格式")

    # 显示已保存的大纲
    outlines = get_outlines(paper_id)
    if outlines:
        st.divider()
        st.markdown(f"### 当前大纲 ({len(outlines)} 条)")
        for o in outlines:
            indent = "  " * (o["level"] - 1)
            prefix = {1: "> ", 2: "> > ", 3: "> > > "}.get(o["level"], "> ")
            st.markdown(f"{indent}{prefix}{o['title']}")

    # 导航
    st.divider()
    col1, col2, col3 = st.columns([1, 1, 1])
    with col1:
        if st.button("返回素材", key="nav_fw_back"):
            set_("current_step", "input")
            st.rerun()
    with col3:
        if len(get_outlines(paper_id)) > 0:
            if st.button("下一步: 写作润色", type="primary", key="nav_fw_next"):
                set_("current_step", "write_refine")
                st.rerun()
        else:
            st.caption("请先生成并保存大纲")

# ============================================================
# Step: 写作润色
# ============================================================
elif current_step == "write_refine":
    st.markdown("## 写作与润色")

    outlines = get_outlines(paper_id)
    if not outlines:
        st.warning("没有大纲，请先生成框架")
        if st.button("去生成框架"):
            set_("current_step", "framework")
            st.rerun()
        st.stop()

    # ── 学科选择器（同步自侧边栏） ──
    disc_keys = list(DISCIPLINE_STYLES.keys())
    disc_labels = [f"{DISCIPLINE_STYLES[k]['name']} ({DISCIPLINE_STYLES[k]['description']})" for k in disc_keys]
    selected_disc = get("discipline")
    try:
        disc_idx = disc_keys.index(selected_disc)
    except ValueError:
        disc_idx = 0

    selected_disc_key = st.selectbox(
        "学科风格",
        range(len(disc_keys)),
        format_func=lambda i: disc_labels[i],
        index=disc_idx,
        key="discipline_selector_write",
    )
    selected_disc = disc_keys[selected_disc_key]
    if selected_disc != get("discipline"):
        update_paper_discipline(paper_id, selected_disc)
        set_("discipline", selected_disc)

    st.divider()

    # ── 章节选择器 ──
    section_labels = []
    for o in outlines:
        indent = "--" * (o["level"] - 1)
        section_labels.append(f"{indent}{o['title'][:40]}")

    selected_idx = st.selectbox(
        "选择章节",
        range(len(section_labels)),
        format_func=lambda i: section_labels[i],
        key="section_selector",
    )

    outlines = get_outlines(paper_id)
    if selected_idx >= len(outlines):
        selected_idx = 0
    selected = outlines[selected_idx]

    # 润色轮数
    history = get_polish_history(selected["id"])
    round_num = len(history) + 1
    discipline_name = DISCIPLINE_STYLES[selected_disc]["name"]

    st.markdown(f"### {selected['title']}  "
                f"<span style='font-size:0.8rem;color:#9e9e9e'>"
                f"第 {round_num} 轮 | {discipline_name}风格</span>",
                unsafe_allow_html=True)

    # ── 论证体检报告（如有） ──
    if selected.get("ai_note"):
        with st.expander("论证体检报告", expanded=False):
            _render_argument_report(selected["ai_note"])

    # ── 润色历史（如有） ──
    if history:
        with st.expander(f"润色历史 ({len(history)} 轮)", expanded=False):
            for h in history:
                st.caption(f"第 {h['round']} 轮")
                st.markdown(f"**润色前:** {h['before'][:300]}")
                st.markdown("---")

    # ── AI 生成初稿按钮（无内容时显示） ──
    has_polished = bool(selected.get("content_polished", "").strip())
    has_raw = bool(selected.get("content_raw", "").strip())
    if not has_polished and not has_raw:
        draft_col1, draft_col2 = st.columns([2, 3])
        with draft_col1:
            draft_role = st.selectbox(
                "章节角色",
                ["核心论述", "引言", "文献综述", "方法论", "结论与展望"],
                key="draft_role",
                help="告诉 AI 这个章节在论文中扮演什么角色"
            )
        with draft_col2:
            st.markdown("<br>", unsafe_allow_html=True)  # 对齐
            if st.button("AI 生成初稿", type="primary", key="btn_draft",
                         help=f"AI 根据你的研究想法和文献素材，按 {discipline_name} 风格生成初稿"):
                ideas = get_ideas(paper_id)
                lits = get_literatures(paper_id)
                idea_texts = [i["content"] for i in ideas]
                with st.spinner(f"AI 正在按 {discipline_name} 风格撰写初稿..."):
                    try:
                        draft = generate_draft(
                            paper_title=paper.get("title", ""),
                            section_title=selected["title"],
                            ideas=idea_texts,
                            literatures=lits,
                            discipline=selected_disc,
                            section_role=draft_role,
                            personal_style=_get_personal_style(paper_id),
                        )
                        update_outline_content(selected["id"], content_raw=draft)
                        st.rerun()
                    except Exception as e:
                        st.error(f"初稿生成失败: {e}")
        st.divider()

    # ── 内容输入区：首次用 raw，后续轮次用 polished 作为编辑起点 ──
    has_polished = bool(selected.get("content_polished", "").strip())
    if has_polished:
        # 多轮模式：展示可编辑的润色结果
        polished_body = selected["content_polished"]
        if "## 修改说明" in polished_body:
            polished_body = polished_body.split("## 修改说明")[0]
        default_text = polished_body.strip()
        placeholder = "在润色结果上直接修改观点，然后点「继续润色」..."
        label = "编辑润色结果"
    else:
        default_text = selected.get("content_raw", "")
        placeholder = "在此输入你的论文草稿..."
        label = "输入论文内容"

    edited = st.text_area(
        label, value=default_text, height=280,
        key="section_content", placeholder=placeholder,
    )

    # ── 操作按钮 ──
    btn_col1, btn_col2, btn_col3 = st.columns(3)
    with btn_col1:
        btn_label = f"继续润色 (第{round_num}轮)" if has_polished else "AI 学术润色"
        polish_clicked = st.button(btn_label, type="primary", key="btn_polish")
    with btn_col2:
        logic_clicked = st.button("论证体检", key="btn_logic")
    with btn_col3:
        clear_clicked = st.button("清空本章", key="btn_clear")

    # ── 润色逻辑 ──
    if polish_clicked:
        text_to_polish = edited.strip()
        if not text_to_polish:
            st.error("请先输入内容")
        else:
            with st.spinner(f"AI 正在进行第 {round_num} 轮润色 ({discipline_name}风格)..."):
                try:
                    result = polish_content(
                        text_to_polish, selected["title"],
                        discipline=selected_disc, round_num=round_num,
                        personal_style=_get_personal_style(paper_id),
                    )
                    # 记录历史
                    add_polish_round(selected["id"], text_to_polish[:2000], result[:2000])
                    update_outline_content(selected["id"], content_polished=result)
                    # 同步更新 raw（如果是首次）
                    if not has_polished:
                        update_outline_content(selected["id"], content_raw=text_to_polish)
                    st.rerun()
                except Exception as e:
                    st.error(f"润色失败: {e}")

    if logic_clicked:
        text_to_check = selected.get("content_polished", "") or selected.get("content_raw", "")
        if not text_to_check.strip():
            st.error("请先输入内容或润色")
        else:
            with st.spinner("AI 正在进行四维论证体检..."):
                try:
                    result = analyze_argument(text_to_check, selected["title"])
                    update_outline_content(selected["id"], ai_note=result)
                    st.rerun()
                except Exception as e:
                    st.error(f"体检失败: {e}")

    if clear_clicked:
        update_outline_content(selected["id"],
                              content_raw="", content_polished="", ai_note="",
                              polish_history="[]")
        st.rerun()

    # ── 显示原始润色结果（仅首次润色后展示，便于对比） ──
    if has_polished and "## 修改说明" in selected["content_polished"]:
        with st.expander(f"上一轮完整润色结果 (第{len(history)}轮)", expanded=False):
            parts = selected["content_polished"].split("## 修改说明", 1)
            body = parts[0]
            notes = parts[1] if len(parts) > 1 else ""
            if "## 逻辑建议" in notes:
                notes_body, logic_notes = notes.split("## 逻辑建议", 1)
            else:
                notes_body = notes
                logic_notes = ""
            st.markdown(f'<div class="polished">{body}</div>', unsafe_allow_html=True)
            if notes_body.strip():
                st.caption("修改说明:")
                st.markdown(notes_body)
            if logic_notes.strip():
                st.caption("逻辑建议:")
                st.markdown(logic_notes)

    # 导航
    st.divider()
    col1, col2, col3 = st.columns([1, 1, 1])
    with col1:
        if st.button("返回框架", key="nav_wr_back"):
            set_("current_step", "framework")
            st.rerun()
    with col3:
        if st.button("下一步: 导出", type="primary", key="nav_wr_next"):
            set_("current_step", "export")
            st.rerun()

# ============================================================
# Step: 导出
# ============================================================
elif current_step == "export":
    st.markdown("## 导出")

    # 全文预览
    st.markdown("### 论文全文预览")
    outlines = get_outlines(paper_id)
    paper_title = paper.get("title", "未命名论文")

    parts = [f"# {paper_title}\n"]
    for o in outlines:
        prefix = "#" * min(o["level"] + 1, 6)
        parts.append(f"{prefix} {o['title']}\n")
        content = o.get("content_polished", "") or o.get("content_raw", "")
        if content:
            if "## 修改说明" in content:
                content = content.split("## 修改说明")[0]
            parts.append(content.strip() + "\n")

    full_text = "\n".join(parts)

    st.text_area("预览", full_text, height=400, key="full_preview")

    safe_filename = paper_title if paper_title.strip() else "论文"
    # 移除文件名非法字符
    safe_filename = "".join(c for c in safe_filename if c.isalnum() or c in " _-（）()")

    st.download_button(
        "下载 Markdown",
        data=full_text,
        file_name=f"{safe_filename}.md",
        mime="text/markdown",
    )

    # 参考文献
    st.divider()
    st.markdown("### GB/T 7714 参考文献")

    lits = get_literatures(paper_id)

    # AI 解析添加
    with st.expander("手动添加参考文献（AI 解析）", expanded=False):
        ref_raw = st.text_area(
            "粘贴参考文献原始信息", height=100, key="ref_raw_input",
            placeholder="例如: 张三, 李四. 深度学习综述[J]. 软件学报, 2023, 34(2): 100-120.",
        )
        if st.button("AI 解析并添加", key="btn_parse_ref"):
            if ref_raw.strip():
                import json
                from src.llm import chat
                from src.prompts import REFERENCE_PARSE_PROMPT

                try:
                    with st.spinner("AI 正在解析..."):
                        result = chat(REFERENCE_PARSE_PROMPT, ref_raw.strip())
                        parsed = json.loads(result)
                        parsed["raw_input"] = ref_raw.strip()
                        parsed["snippet"] = ""
                        add_literature(paper_id, **{
                            k: v for k, v in parsed.items()
                            if k != "raw_input"
                        })
                    st.success("已解析并添加")
                    st.rerun()
                except Exception as e:
                    st.error(f"解析失败: {e}")

    if lits:
        st.markdown(f"#### 已录入文献 ({len(lits)} 条)")
        for i, lit in enumerate(lits, 1):
            formatted = lit.get("formatted", "")
            if not formatted:
                formatted = format_gb7714(lit)
            col1, col2 = st.columns([9, 1])
            with col1:
                st.markdown(f"[{i}] {formatted}")
            with col2:
                if st.button("x", key=f"del_ref_{lit['id']}"):
                    delete_literature(lit["id"])
                    st.rerun()

        # 一键格式化
        if st.button("重新格式化全部参考文献", key="btn_reformat"):
            for lit in lits:
                formatted = format_gb7714(lit)
                update_literature_formatted(lit["id"], formatted)
            st.success("已重新格式化")
            st.rerun()

        # 导出参考文献
        ref_list = format_all_gb7714(lits)
        st.text_area("参考文献预览", ref_list, height=200, key="ref_preview")

        st.download_button(
            "下载参考文献 (GB/T 7714)",
            data=ref_list,
            file_name=f"{safe_filename}_参考文献.txt",
            mime="text/plain",
        )
    else:
        st.info("暂无文献，请在素材输入步骤中添加，或在上方手动添加参考文献")

    # 导航
    st.divider()
    if st.button("返回写作润色", key="nav_exp_back"):
        set_("current_step", "write_refine")
        st.rerun()
