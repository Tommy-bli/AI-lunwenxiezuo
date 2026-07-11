"""GB/T 7714-2015 参考文献格式化引擎。

支持四种文献类型：
  J  - 期刊论文
  M  - 图书
  D  - 学位论文
  EB - 电子资源
"""


def _parse_authors(authors_str: str) -> list[str]:
    if not authors_str or not authors_str.strip():
        return []
    text = authors_str.strip()
    for sep in [";", "；", "、", "\n", ", "]:
        if sep in text:
            return [a.strip() for a in text.split(sep) if a.strip()]
    return [text]


def _format_authors_cn(authors_str: str) -> str:
    authors = _parse_authors(authors_str)
    if not authors: return ""
    if len(authors) > 3: return authors[0] + ", 等"
    return ", ".join(authors)


def _format_authors_en(authors_str: str) -> str:
    authors = _parse_authors(authors_str)
    if not authors: return ""
    if len(authors) > 3:
        return ", ".join(a.strip() for a in authors[:3]) + ", et al"
    return ", ".join(a.strip() for a in authors)


def _detect_lang(text: str) -> str:
    if not text: return "cn"
    for ch in text:
        if "\u4e00" <= ch <= "\u9fff": return "cn"
    return "en"


def format_authors(authors_str: str) -> str:
    lang = _detect_lang(authors_str)
    return _format_authors_en(authors_str) if lang == "en" else _format_authors_cn(authors_str)


def format_journal(data: dict) -> str:
    parts = []
    authors = format_authors(data.get("authors", ""))
    if authors: parts.append(authors + ".")
    title = data.get("title", "")
    parts.append(title + "[J]." if title else "")
    journal = data.get("journal", "")
    if journal: parts.append(journal + ",")
    year = data.get("year", "")
    if year: parts.append(year + ",")
    vol = data.get("volume", ""); iss = data.get("issue", "")
    if vol and iss: parts.append(f"{vol}({iss}):")
    elif vol: parts.append(f"{vol}:")
    elif iss: parts.append(f"({iss}):")
    pages = data.get("pages", "")
    if pages: parts.append(pages + ".")
    return " ".join(p for p in parts if p)


def format_book(data: dict) -> str:
    parts = []
    authors = format_authors(data.get("authors", ""))
    if authors: parts.append(authors + ".")
    title = data.get("title", "")
    parts.append(title + "[M]." if title else "")
    publisher = data.get("publisher", "")
    if publisher: parts.append(publisher + ",")
    year = data.get("year", "")
    if year: parts.append(year + ".")
    return " ".join(p for p in parts if p)


def format_thesis(data: dict) -> str:
    parts = []
    authors = format_authors(data.get("authors", ""))
    if authors: parts.append(authors + ".")
    title = data.get("title", "")
    parts.append(title + "[D]." if title else "")
    publisher = data.get("publisher", "")
    if publisher: parts.append(publisher + ",")
    year = data.get("year", "")
    if year: parts.append(year + ".")
    return " ".join(p for p in parts if p)


def format_online(data: dict) -> str:
    from datetime import date
    parts = []
    authors = format_authors(data.get("authors", ""))
    if authors: parts.append(authors + ".")
    title = data.get("title", "")
    parts.append(title + "[EB/OL]." if title else "")
    year = data.get("year", "")
    if year: parts.append(f"({year})")
    parts.append(f"[{date.today().strftime('%Y-%m-%d')}].")
    url = data.get("url", "")
    if url: parts.append(url + ".")
    return " ".join(p for p in parts if p)


FORMATTERS = {"J": format_journal, "M": format_book, "D": format_thesis, "EB": format_online}


def format_gb7714(data: dict) -> str:
    ref_type = data.get("ref_type", "J")
    formatter = FORMATTERS.get(ref_type, format_journal)
    try: return formatter(data)
    except Exception:
        authors = format_authors(data.get("authors", ""))
        title = data.get("title", "")
        year = data.get("year", "")
        base = f"{authors}. {title}." if authors else title
        if year: base += f" {year}."
        return base


def format_all_gb7714(literatures: list[dict]) -> str:
    lines = []
    for i, lit in enumerate(literatures, 1):
        formatted = lit.get("formatted", "") or format_gb7714(lit)
        lines.append(f"[{i}] {formatted}")
    return "\n".join(lines)
