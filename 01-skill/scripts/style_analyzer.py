"""写作风格特征提取器。

从论文文本中提取可量化的风格特征，生成风格画像 JSON，
用于后续 AI 模仿该风格写作。
"""

import re
import json
from collections import Counter
from datetime import datetime


def extract_style(text: str) -> dict:
    """从论文文本中提取写作风格特征。

    Args:
        text: 论文全文文本（建议 > 5000 字以获得可靠结果）

    Returns:
        风格画像字典，包含 features 和 style_instructions
    """
    # 清理：去掉常见的前置页（承诺书、目录等），从摘要开始
    body_start = max(
        text.find("摘要"),
        text.find("Abstract"),
        0,
    )
    body = text[body_start:] if body_start > 0 else text

    features = {
        "sentence": _analyze_sentences(body),
        "voice": _analyze_voice(body),
        "transitions": _analyze_transitions(body),
        "vocabulary": _analyze_vocabulary(body),
        "paragraph": _analyze_paragraphs(body),
        "citations": _analyze_citations(body),
    }

    return {
        "features": features,
        "style_instructions": _build_instructions(features),
        "extracted_at": datetime.now().isoformat(),
        "text_length": len(body),
    }


def _analyze_sentences(text: str) -> dict:
    """句长分布分析。"""
    sentences = re.split(r"[。！？；\n](?=\s*)", text)
    sentences = [s.strip() for s in sentences if len(s.strip()) > 3]
    if not sentences:
        return {"avg_length": 0, "short_pct": 0, "medium_pct": 0, "long_pct": 0,
                "max_length": 0, "total_sentences": 0}

    lens = [len(s) for s in sentences]
    avg = sum(lens) / len(lens)
    short = sum(1 for l in lens if l < 30) / len(lens) * 100
    medium = sum(1 for l in lens if 30 <= l < 60) / len(lens) * 100
    long = sum(1 for l in lens if l >= 60) / len(lens) * 100

    return {
        "avg_length": round(avg, 1),
        "short_pct": round(short, 1),
        "medium_pct": round(medium, 1),
        "long_pct": round(long, 1),
        "max_length": max(lens),
        "total_sentences": len(sentences),
    }


def _analyze_voice(text: str) -> dict:
    """语态/人称分析。"""
    i_count = len(re.findall(r"我[^们]", text))
    we_count = len(re.findall(r"我们", text))
    self_refs = len(re.findall(r"(本研究|本文|该研究|本课题)", text))

    if i_count == 0 and we_count == 0:
        person = "third"
    elif i_count > 0:
        person = "first_singular"
    else:
        person = "first_plural"

    top_ref = "本研究" if text.count("本研究") >= text.count("本文") else "本文"

    return {
        "person": person,
        "i_count": i_count,
        "we_count": we_count,
        "self_reference_count": self_refs,
        "preferred_self_ref": top_ref,
        "avoid_i": i_count == 0,
        "avoid_we": we_count == 0,
    }


def _analyze_transitions(text: str) -> dict:
    """逻辑衔接词分析。"""
    connectors = [
        # 因果
        ("因此", "causal"), ("从而", "causal"), ("因而", "causal"),
        ("于是", "causal"), ("据此", "causal"), ("鉴于此", "causal"),
        # 转折
        ("然而", "contrast"), ("但是", "contrast"), ("不过", "contrast"),
        ("相反", "contrast"), ("相比之下", "contrast"),
        # 递进
        ("此外", "addition"), ("同时", "addition"), ("进而", "addition"),
        ("不仅如此", "addition"), ("更进一步", "addition"),
        # 序列
        ("首先", "sequence"), ("其次", "sequence"), ("最后", "sequence"),
        # 总结
        ("综上", "summary"), ("总之", "summary"), ("由此可见", "summary"),
        # 强调
        ("值得注意", "emphasis"), ("显然", "emphasis"),
        ("具体而言", "elaboration"), ("换言之", "elaboration"),
    ]

    counts = []
    for conn, cat in connectors:
        cnt = text.count(conn)
        if cnt > 0:
            counts.append((conn, cnt, cat))

    counts.sort(key=lambda x: -x[1])
    top = [c[0] for c in counts[:8]]

    # 密度: 每千字出现频次
    density = sum(c[1] for c in counts) / (len(text) / 1000) if text else 0

    return {
        "density_per_1k": round(density, 1),
        "top_connectors": top,
        "all_counts": {c[0]: c[1] for c in counts},
        "style": "dense" if density > 5 else ("moderate" if density > 2 else "sparse"),
    }


def _analyze_vocabulary(text: str) -> dict:
    """学术词汇特征分析。"""
    quant_words = [
        "数据", "模型", "回归", "系数", "显著", "方差", "标准差",
        "均值", "样本", "变量", "统计", "检验", "指数", "比率",
        "弹性", "稳健性", "异质性", "内生", "p值", "p 值",
    ]
    qual_words = [
        "认为", "观点", "视角", "框架", "理论", "逻辑", "思辨",
        "诠释", "解读", "理解", "含义", "意义", "启示",
    ]

    quant = sum(text.count(w) for w in quant_words)
    qual = sum(text.count(w) for w in qual_words)
    ratio = round(quant / max(qual, 1), 1)

    # Hedging words (谨慎表述)
    hedges = ["可能", "或许", "倾向于", "在某种程度上", "一般而言",
              "表明", "显示", "暗示", "推测"]
    hedge_count = sum(text.count(h) for h in hedges)
    text_len = max(len(text), 1)
    hedge_density = round(hedge_count / (text_len / 1000), 1)

    # 高频学术动词
    top_terms_raw = Counter()
    academic_nouns = [
        "机制", "效应", "动态", "驱动", "抑制", "耦合", "阈值",
        "结构", "特征", "趋势", "路径", "策略", "维度",
        "因子", "参数", "指标", "体系", "模式", "规律",
        "关联", "差异", "分布", "演化", "传导", "反馈",
        "响应", "约束", "均衡", "收敛", "发散", "波动",
    ]
    for w in academic_nouns:
        cnt = text.count(w)
        if cnt > 0:
            top_terms_raw[w] = cnt

    top_terms = [w for w, _ in top_terms_raw.most_common(10)]

    # Tone
    if ratio > 3:
        tone = "quantitative"
    elif ratio > 1:
        tone = "balanced"
    else:
        tone = "qualitative"

    return {
        "quant_ratio": ratio,
        "tone": tone,
        "hedge_density": hedge_density,
        "top_academic_terms": top_terms,
        "uses_hedging": hedge_count > 0,
    }


def _analyze_paragraphs(text: str) -> dict:
    """段落结构分析。"""
    paragraphs = [
        p.strip() for p in text.split("\n\n")
        if len(p.strip()) > 30
    ]
    if not paragraphs:
        return {"avg_length": 0, "count": 0, "style": "normal"}

    lens = [len(p) for p in paragraphs]
    avg = sum(lens) / len(lens)

    if avg > 800:
        style = "long-dense"
    elif avg > 400:
        style = "medium"
    else:
        style = "short-frequent"

    return {
        "avg_length": round(avg),
        "count": len(paragraphs),
        "style": style,
    }


def _analyze_citations(text: str) -> dict:
    """引用风格分析。"""
    bracket_refs = re.findall(r"\[\d+(?:[,，\-]\d+)*\]", text)
    author_year = re.findall(r"[(（][A-Z][a-z]+.*?\d{4}[)）]", text)

    if len(bracket_refs) > len(author_year):
        style = "bracket-numbered"
        count = len(bracket_refs)
    elif author_year:
        style = "author-year"
        count = len(author_year)
    else:
        style = "mixed"
        count = max(len(bracket_refs), len(author_year))

    return {
        "style": style,
        "marker_count": count,
        "density_per_1k": round(count / (max(len(text), 1) / 1000), 1),
    }


def _build_instructions(features: dict) -> str:
    """将风格特征转化为人类可读+AI可用的风格指令。"""
    lines = []

    # 语态
    v = features["voice"]
    if v["person"] == "third":
        lines.append(f"使用第三人称，以「{v['preferred_self_ref']}」自称，避免「我」和「我们」。")
    elif v["person"] == "first_plural":
        lines.append(f"使用「我们」自称，避免「我」。")
    else:
        lines.append("可使用第一人称表达学术立场。")

    # 句长
    s = features["sentence"]
    if s["short_pct"] > 50:
        lines.append(f"句子简洁为主（平均{s['avg_length']}字，{s['short_pct']:.0f}%在30字以内），避免长句堆砌。")
    elif s["long_pct"] > 30:
        lines.append(f"允许适度长句（平均{s['avg_length']}字，{s['long_pct']:.0f}%超60字），体现思辨深度。")
    else:
        lines.append(f"句长适中（平均{s['avg_length']}字），长短句搭配。")

    # 词汇倾向
    vocab = features["vocabulary"]
    if vocab["tone"] == "quantitative":
        lines.append(f"以数据驱动论述为主（量化/质性比 {vocab['quant_ratio']}:1），常用「{'」「'.join(vocab['top_academic_terms'][:5])}」等定量术语。")
    elif vocab["tone"] == "qualitative":
        lines.append("以理论分析和概念论述为主，注重逻辑推演。")
    else:
        lines.append("量化与质性论述均衡。")

    if vocab["uses_hedging"]:
        lines.append("结论表述保持学术谨慎，使用「表明」「显示」等缓冲词而非绝对断言。")

    # 衔接
    t = features["transitions"]
    if t["top_connectors"]:
        conns = "」「".join(t["top_connectors"][:5])
        lines.append(f"逻辑衔接使用「{conns}」等连接词，密度{t['style']}。")

    # 段落
    p = features["paragraph"]
    lines.append(f"段落{p['style']}（平均{p['avg_length']}字），内容密集。")

    # 引用
    c = features["citations"]
    lines.append(f"引用格式为{c['style']}，文中标注密度{c['density_per_1k']}/千字。")

    return "\n".join(lines)
