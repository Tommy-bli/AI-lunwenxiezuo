# AI 论文写作助手 — MVP 实施方案

> **For Hermes:** 按任务顺序逐项实现，每完成一个任务验证后再进行下一个。

**目标:** 构建一个 Streamlit Web 应用，以 DeepSeek API 为引擎，实现「素材输入 → AI 框架生成 → 学术润色 → GB/T 7714 参考文献」四步论文写作辅助流程。

**架构:** Streamlit 多步骤单页应用 + DeepSeek Chat API + SQLite 本地存储 + 纯 Python 后端。前端用 Streamlit 原生组件，配色浅灰白统一色调，零 emoji。

**技术栈:** Python 3.11 + Streamlit + DeepSeek API (openai 兼容 SDK) + SQLite + python-dotenv

---

## 项目目录结构

```
AI论文写作助手/
├── app.py                      # Streamlit 主入口，多步骤流程控制
├── requirements.txt            # Python 依赖
├── .env.example                # 环境变量模板
├── src/
│   ├── __init__.py
│   ├── config.py               # 全局配置（API key、路径等）
│   ├── llm.py                  # DeepSeek API 客户端封装
│   ├── prompts.py              # 所有 System Prompt 模板
│   ├── framework.py            # 论文框架生成模块
│   ├── polish.py               # 学术表达润色模块
│   ├── reference.py            # GB/T 7714 格式化引擎
│   ├── db.py                   # SQLite 数据库操作
│   └── session.py              # Streamlit session state 管理
├── data/
│   └── papers.db               # SQLite 数据库（运行时自动创建）
└── .hermes/
    └── plans/
```

---

## 数据模型

### 表结构

```sql
-- 论文项目表
CREATE TABLE paper (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    title TEXT DEFAULT '',
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- 文献素材表（用户输入的片段+来源信息）
CREATE TABLE literature (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    paper_id INTEGER NOT NULL,
    ref_type TEXT NOT NULL DEFAULT 'J',  -- J=期刊, M=图书, D=学位论文, EB=在线
    title TEXT DEFAULT '',
    authors TEXT DEFAULT '',
    journal TEXT DEFAULT '',
    year TEXT DEFAULT '',
    volume TEXT DEFAULT '',
    issue TEXT DEFAULT '',
    pages TEXT DEFAULT '',
    publisher TEXT DEFAULT '',
    url TEXT DEFAULT '',
    doi TEXT DEFAULT '',
    snippet TEXT DEFAULT '',           -- 用户粘贴的原文片段
    raw_input TEXT DEFAULT '',         -- 用户原始输入（解析前的文本）
    formatted TEXT DEFAULT '',         -- GB/T 7714 格式化结果
    FOREIGN KEY (paper_id) REFERENCES paper(id)
);

-- 论文大纲/框架表
CREATE TABLE outline (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    paper_id INTEGER NOT NULL,
    parent_id INTEGER DEFAULT NULL,
    level INTEGER NOT NULL DEFAULT 1,  -- 1=一级标题, 2=二级...
    title TEXT NOT NULL,
    content_raw TEXT DEFAULT '',       -- 用户填充的原始内容
    content_polished TEXT DEFAULT '',  -- AI 润色后的内容
    sort_order INTEGER DEFAULT 0,
    ai_note TEXT DEFAULT '',           -- AI 对本章节的逻辑建议
    FOREIGN KEY (paper_id) REFERENCES paper(id)
);

-- 用户想法表
CREATE TABLE idea (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    paper_id INTEGER NOT NULL,
    content TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    FOREIGN KEY (paper_id) REFERENCES paper(id)
);
```

---

## 核心 Prompt 设计

### 框架生成 Prompt

```
你是一位资深的学术论文写作顾问。用户会提供：
1. 文献素材片段（可能有多段，每段标注来源）
2. 自己的研究想法

请完成以下任务：

## 任务1：论文标题建议
给出 3 个可能的论文标题方向，每个附带一句话说明其角度。

## 任务2：论文大纲
生成一个层级化的大纲（一级标题用 "一、" 格式，二级用 "1.1" 格式），
确保逻辑链条清晰。大纲应包含引言、文献综述、方法论/分析框架、核心论述、
结论等标准章节。

## 任务3：论证逻辑链
用箭头形式（→）画出核心论证链条，标注每个环节的关键论据。

## 任务4：潜在漏洞
指出当前素材和想法中可能存在的逻辑漏洞、论据不足或需要补充的地方。

输出格式使用 Markdown，结构清晰。
```

### 学术润色 Prompt

```
你是一位学术语言编辑。用户提供了一段论文草稿，请做以下润色：

1. 将口语化表达转为书面学术语言
2. 修正语法和标点
3. 统一术语表达
4. 提升逻辑连贯性（适当添加过渡句）
5. 保持原意不变，不增删学术观点

## 输出格式
- 先输出润色后的完整文本
- 然后用 "## 修改说明" 列出关键改动及其原因

如果原文存在逻辑漏洞或论证不充分，在 "## 逻辑建议" 中单独指出。
```

---

## GB/T 7714-2015 格式化规则

### [J] 期刊论文
```
作者. 题名[J]. 刊名, 年, 卷(期): 起页-止页.
```

### [M] 图书
```
作者. 书名[M]. 版本(第1版可省略). 出版地: 出版社, 年.
```

### [D] 学位论文
```
作者. 题名[D]. 保存地: 保存单位, 年.
```

### [EB/OL] 电子资源
```
作者. 题名[EB/OL]. (发布日期)[引用日期]. 获取和访问路径.
```

### 作者名格式化规则
- 中文作者：全名，多个作者用 "，" 分隔，超过3个用 "，等"
- 英文作者：姓前名后，名缩写（如 "Smith J"），多个用 ", " 分隔
- "et al" 在英文中 → 中文语境用 "等"

---

## 实施任务

### Task 1: 项目初始化与依赖安装

**目标:** 创建项目骨架，安装依赖，配置环境变量

**操作步骤:**

```bash
cd "D:\大三下见习\AI论文写作助手"
mkdir -p src data .hermes/plans
```

**文件: `requirements.txt`**
```
streamlit>=1.28.0
openai>=1.0.0
python-dotenv>=1.0.0
```

**文件: `.env.example`**
```
DEEPSEEK_API_KEY=your_api_key_here
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat
```

**验证:** `pip install -r requirements.txt` 无报错

---

### Task 2: 全局配置模块

**目标:** 统一管理 API key、路径、常量

**文件: `src/config.py`**
```python
import os
from pathlib import Path
from dotenv import load_dotenv

# 加载 .env
load_dotenv(Path(__file__).parent.parent / ".env")

# DeepSeek API 配置
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY", "")
DEEPSEEK_BASE_URL = os.getenv("DEEPSEEK_BASE_URL", "https://api.deepseek.com")
DEEPSEEK_MODEL = os.getenv("DEEPSEEK_MODEL", "deepseek-chat")

# 项目路径
PROJECT_ROOT = Path(__file__).parent.parent
DATA_DIR = PROJECT_ROOT / "data"
DB_PATH = DATA_DIR / "papers.db"

# 确保目录存在
DATA_DIR.mkdir(parents=True, exist_ok=True)
```

**验证:** `python -c "from src.config import *; print(PROJECT_ROOT, DB_PATH)"`

---

### Task 3: LLM 客户端封装

**目标:** 封装 DeepSeek API 调用，支持 system + user message，返回文本

**文件: `src/llm.py`**
```python
from openai import OpenAI
from src.config import DEEPSEEK_API_KEY, DEEPSEEK_BASE_URL, DEEPSEEK_MODEL

client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url=DEEPSEEK_BASE_URL)

def chat(system_prompt: str, user_message: str, temperature: float = 0.7) -> str:
    """调用 DeepSeek Chat API，返回回复文本。"""
    response = client.chat.completions.create(
        model=DEEPSEEK_MODEL,
        messages=[
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": user_message},
        ],
        temperature=temperature,
    )
    return response.choices[0].message.content
```

**验证:** `python -c "from src.llm import chat; print(chat('回复OK', 'test'))"` — 返回正常响应

---

### Task 4: Prompt 模板模块

**目标:** 集中管理所有 System Prompt

**文件: `src/prompts.py`**

```python
FRAMEWORK_PROMPT = """你是一位资深的学术论文写作顾问。用户会提供文献素材片段和自己的想法，请完成以下分析。

## 任务1：论文标题建议
给出 3 个可能的论文标题方向，每个附带一句话说明其切入角度。

## 任务2：论文大纲
生成层级化大纲，确保逻辑链条清晰。大纲应包含：
- 引言（研究背景、问题、意义）
- 文献综述（现有研究梳理与研究缺口）
- 分析框架/方法论
- 核心论述（2-4 个递进章节）
- 结论与展望

一级标题用 "一、" 格式，二级用 "1.1" 格式。

## 任务3：论证逻辑链
用箭头（→）画出核心论证链条，每个节点标注关键论据。

## 任务4：潜在问题
指出逻辑漏洞、论据不足、或需要补充文献的地方。

输出格式使用 Markdown。"""

POLISH_PROMPT = """你是一位学术语言编辑。请对用户提供的论文草稿进行学术润色。

## 要求
1. 口语化表达转为学术书面语
2. 修正语法错误和不规范标点
3. 统一术语表达（同一概念全文用同一术语）
4. 提升句子间的逻辑连贯性，适当添加过渡衔接
5. 严格保持原意，不改变学术观点

## 输出格式
先输出润色后的完整文本。

然后以 "## 修改说明" 为标题，列出关键改动点及修改原因。

如果发现逻辑漏洞或论证不充分之处，再以 "## 逻辑建议" 为标题指出。"""

LOGIC_CHECK_PROMPT = """你是一位学术审稿人。请审查以下论文章节，严格检查：

1. 前提是否成立
2. 推理是否跳跃
3. 论据是否充分支持结论
4. 是否存在因果倒置
5. 是否有以偏概全

逐一检查并给出具体建议。每个问题引用原文作为证据。"""

REFERENCE_PARSE_PROMPT = """你是一位文献编目专家。用户提供了一条参考文献的原始信息（可能是复制粘贴的、不完整的），请解析为以下 JSON 结构：

{
  "ref_type": "J",  // J=期刊, M=图书, D=学位论文, EB=电子资源
  "title": "",
  "authors": "",
  "journal": "",
  "year": "",
  "volume": "",
  "issue": "",
  "pages": "",
  "publisher": "",
  "url": "",
  "doi": ""
}

只输出 JSON，不要有其他文字。如果某个字段无法识别，留空字符串。"""
```

**验证:** `python -c "from src.prompts import *; print('All prompts loaded')"`

---

### Task 5: SQLite 数据库模块

**目标:** 实现数据库初始化、CRUD 操作

**文件: `src/db.py`**

```python
import sqlite3
from src.config import DB_PATH

def get_db() -> sqlite3.Connection:
    """获取数据库连接，启用 WAL 模式和外键。"""
    conn = sqlite3.connect(str(DB_PATH))
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    conn.execute("PRAGMA foreign_keys=ON")
    return conn

def init_db():
    """初始化所有表。"""
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS paper (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );

        CREATE TABLE IF NOT EXISTS literature (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            paper_id INTEGER NOT NULL,
            ref_type TEXT NOT NULL DEFAULT 'J',
            title TEXT DEFAULT '',
            authors TEXT DEFAULT '',
            journal TEXT DEFAULT '',
            year TEXT DEFAULT '',
            volume TEXT DEFAULT '',
            issue TEXT DEFAULT '',
            pages TEXT DEFAULT '',
            publisher TEXT DEFAULT '',
            url TEXT DEFAULT '',
            doi TEXT DEFAULT '',
            snippet TEXT DEFAULT '',
            raw_input TEXT DEFAULT '',
            formatted TEXT DEFAULT '',
            FOREIGN KEY (paper_id) REFERENCES paper(id)
        );

        CREATE TABLE IF NOT EXISTS outline (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            paper_id INTEGER NOT NULL,
            parent_id INTEGER DEFAULT NULL,
            level INTEGER NOT NULL DEFAULT 1,
            title TEXT NOT NULL,
            content_raw TEXT DEFAULT '',
            content_polished TEXT DEFAULT '',
            sort_order INTEGER DEFAULT 0,
            ai_note TEXT DEFAULT '',
            FOREIGN KEY (paper_id) REFERENCES paper(id)
        );

        CREATE TABLE IF NOT EXISTS idea (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            paper_id INTEGER NOT NULL,
            content TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (paper_id) REFERENCES paper(id)
        );
    """)
    conn.commit()
    conn.close()

# --- Paper CRUD ---

def create_paper(title: str = "") -> int:
    conn = get_db()
    cur = conn.execute("INSERT INTO paper (title) VALUES (?)", (title,))
    conn.commit()
    pid = cur.lastrowid
    conn.close()
    return pid

def list_papers():
    conn = get_db()
    rows = conn.execute("SELECT id, title, created_at, updated_at FROM paper ORDER BY updated_at DESC").fetchall()
    conn.close()
    return [dict(r) for r in rows]

def get_paper(paper_id: int):
    conn = get_db()
    row = conn.execute("SELECT * FROM paper WHERE id=?", (paper_id,)).fetchone()
    conn.close()
    return dict(row) if row else None

def update_paper_title(paper_id: int, title: str):
    conn = get_db()
    conn.execute("UPDATE paper SET title=?, updated_at=CURRENT_TIMESTAMP WHERE id=?", (title, paper_id))
    conn.commit()
    conn.close()

def delete_paper(paper_id: int):
    conn = get_db()
    conn.execute("DELETE FROM paper WHERE id=?", (paper_id,))
    conn.commit()
    conn.close()

# --- Literature CRUD ---

def add_literature(paper_id: int, ref_type: str = "J", **kwargs) -> int:
    conn = get_db()
    fields = ["paper_id", "ref_type", "title", "authors", "journal", "year",
              "volume", "issue", "pages", "publisher", "url", "doi", "snippet", "raw_input"]
    values = {f: kwargs.get(f, "") for f in fields if f not in ("paper_id", "ref_type")}
    values["paper_id"] = paper_id
    values["ref_type"] = ref_type
    columns = ", ".join(values.keys())
    placeholders = ", ".join(["?" for _ in values])
    cur = conn.execute(f"INSERT INTO literature ({columns}) VALUES ({placeholders})", list(values.values()))
    conn.commit()
    lid = cur.lastrowid
    conn.close()
    return lid

def update_literature_formatted(lit_id: int, formatted: str):
    conn = get_db()
    conn.execute("UPDATE literature SET formatted=? WHERE id=?", (formatted, lit_id))
    conn.commit()
    conn.close()

def get_literatures(paper_id: int):
    conn = get_db()
    rows = conn.execute("SELECT * FROM literature WHERE paper_id=? ORDER BY id", (paper_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def delete_literature(lit_id: int):
    conn = get_db()
    conn.execute("DELETE FROM literature WHERE id=?", (lit_id,))
    conn.commit()
    conn.close()

# --- Outline CRUD ---

def add_outline(paper_id: int, title: str, parent_id=None, level: int = 1, sort_order: int = 0, ai_note: str = "") -> int:
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO outline (paper_id, parent_id, level, title, sort_order, ai_note) VALUES (?,?,?,?,?,?)",
        (paper_id, parent_id, level, title, sort_order, ai_note)
    )
    conn.commit()
    oid = cur.lastrowid
    conn.close()
    return oid

def get_outlines(paper_id: int):
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM outline WHERE paper_id=? ORDER BY sort_order, id", (paper_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def update_outline_content(outline_id: int, content_raw: str = None, content_polished: str = None, ai_note: str = None):
    conn = get_db()
    sets = []
    values = []
    if content_raw is not None:
        sets.append("content_raw=?")
        values.append(content_raw)
    if content_polished is not None:
        sets.append("content_polished=?")
        values.append(content_polished)
    if ai_note is not None:
        sets.append("ai_note=?")
        values.append(ai_note)
    if sets:
        values.append(outline_id)
        conn.execute(f"UPDATE outline SET {', '.join(sets)} WHERE id=?", values)
        conn.commit()
    conn.close()

def clear_outlines(paper_id: int):
    conn = get_db()
    conn.execute("DELETE FROM outline WHERE paper_id=?", (paper_id,))
    conn.commit()
    conn.close()

# --- Idea CRUD ---

def add_idea(paper_id: int, content: str) -> int:
    conn = get_db()
    cur = conn.execute("INSERT INTO idea (paper_id, content) VALUES (?,?)", (paper_id, content))
    conn.commit()
    iid = cur.lastrowid
    conn.close()
    return iid

def get_ideas(paper_id: int):
    conn = get_db()
    rows = conn.execute("SELECT * FROM idea WHERE paper_id=? ORDER BY id", (paper_id,)).fetchall()
    conn.close()
    return [dict(r) for r in rows]

def delete_idea(idea_id: int):
    conn = get_db()
    conn.execute("DELETE FROM idea WHERE id=?", (idea_id,))
    conn.commit()
    conn.close()
```

**验证:** 
```bash
python -c "from src.db import init_db; init_db(); print('DB initialized OK')"
```

---

### Task 6: GB/T 7714 参考文献格式化引擎

**目标:** 纯 Python 实现 GB/T 7714-2015 格式化，不依赖外部库

**文件: `src/reference.py`**

```python
"""GB/T 7714-2015 参考文献格式化引擎"""

def format_authors(authors_str: str) -> str:
    """格式化作者列表。"""
    if not authors_str:
        return ""
    # 尝试检测分隔符
    for sep in [";", "；", "、", "\n"]:
        if sep in authors_str:
            authors = [a.strip() for a in authors_str.split(sep) if a.strip()]
            break
    else:
        authors = [authors_str.strip()]

    if len(authors) > 3:
        return authors[0] + ", 等"
    return ", ".join(authors)


def format_journal(data: dict) -> str:
    """[J] 期刊论文: 作者. 题名[J]. 刊名, 年, 卷(期): 页码."""
    parts = []
    authors = format_authors(data.get("authors", ""))
    if authors:
        parts.append(authors + ".")
    parts.append(data.get("title", "") + "[J].")
    parts.append(data.get("journal", "") + "," if data.get("journal") else "")
    parts.append(data.get("year", "") + "," if data.get("year") else "")
    vol = data.get("volume", "")
    iss = data.get("issue", "")
    if vol and iss:
        parts.append(f"{vol}({iss}): ")
    elif vol:
        parts.append(f"{vol}: ")
    elif iss:
        parts.append(f"({iss}): ")
    else:
        parts.append("")
    parts.append(data.get("pages", "") + ".")
    return " ".join(p for p in parts if p)


def format_book(data: dict) -> str:
    """[M] 图书: 作者. 书名[M]. 出版地: 出版社, 年."""
    parts = []
    authors = format_authors(data.get("authors", ""))
    if authors:
        parts.append(authors + ".")
    parts.append(data.get("title", "") + "[M].")
    place = data.get("publisher", "")  # 简化处理，出版地常与出版社合并
    publisher = data.get("publisher", "")
    if publisher:
        parts.append(publisher + "," if publisher else "")
    parts.append(data.get("year", "") + ".")
    return " ".join(p for p in parts if p)


def format_thesis(data: dict) -> str:
    """[D] 学位论文: 作者. 题名[D]. 保存地: 保存单位, 年."""
    parts = []
    authors = format_authors(data.get("authors", ""))
    if authors:
        parts.append(authors + ".")
    parts.append(data.get("title", "") + "[D].")
    place = data.get("publisher", "")
    if place:
        parts.append(place + ",")
    parts.append(data.get("year", "") + ".")
    return " ".join(p for p in parts if p)


def format_online(data: dict) -> str:
    """[EB/OL] 电子资源: 作者. 题名[EB/OL]. (日期)[引用日期]. URL."""
    parts = []
    authors = format_authors(data.get("authors", ""))
    if authors:
        parts.append(authors + ".")
    parts.append(data.get("title", "") + "[EB/OL].")
    year = data.get("year", "")
    if year:
        parts.append(f"({year})")
    parts.append("[2025-01-01].")  # 默认引用日期
    url = data.get("url", "")
    if url:
        parts.append(url + ".")
    return " ".join(p for p in parts if p)


FORMATTERS = {
    "J": format_journal,
    "M": format_book,
    "D": format_thesis,
    "EB": format_online,
}


def format_gb7714(data: dict) -> str:
    """根据 ref_type 自动选择格式化函数。"""
    ref_type = data.get("ref_type", "J")
    formatter = FORMATTERS.get(ref_type, format_journal)
    try:
        return formatter(data)
    except Exception:
        # 降级：返回基础格式
        authors = format_authors(data.get("authors", ""))
        title = data.get("title", "")
        year = data.get("year", "")
        return f"{authors}. {title}. {year}."


def format_all_gb7714(literatures: list) -> str:
    """批量格式化，返回编号列表。"""
    lines = []
    for i, lit in enumerate(literatures, 1):
        formatted = lit.get("formatted", "") or format_gb7714(lit)
        lines.append(f"[{i}] {formatted}")
    return "\n".join(lines)
```

**验证:**
```bash
python -c "
from src.reference import format_gb7714
d = {'ref_type':'J','authors':'张三, 李四','title':'深度学习在NLP中的应用','journal':'计算机学报','year':'2024','volume':'47','issue':'3','pages':'500-520'}
print(format_gb7714(d))
"
# 期望输出: 张三, 李四. 深度学习在NLP中的应用[J]. 计算机学报, 2024, 47(3): 500-520.
```

---

### Task 7: 框架生成模块

**目标:** 调用 LLM 生成论文框架，解析为结构化大纲

**文件: `src/framework.py`**

```python
from src.llm import chat
from src.prompts import FRAMEWORK_PROMPT

def generate_framework(literatures: list, ideas: list) -> str:
    """生成论文框架（原始 Markdown 文本）。

    Args:
        literatures: [{"title": ..., "snippet": ...}, ...]
        ideas: [{"content": ...}, ...]
    Returns:
        LLM 返回的完整 Markdown 文本
    """
    # 构建用户消息
    parts = []

    if ideas:
        parts.append("## 我的研究想法")
        for i, idea in enumerate(ideas, 1):
            parts.append(f"{i}. {idea['content']}")

    if literatures:
        parts.append("## 文献素材")
        for i, lit in enumerate(literatures, 1):
            title = lit.get('title', f'文献{i}')
            snippet = lit.get('snippet', '')
            parts.append(f"### 文献{i}: {title}")
            parts.append(snippet)

    user_message = "\n\n".join(parts)

    if not ideas and not literatures:
        return "请先添加研究想法或文献素材。"

    return chat(FRAMEWORK_PROMPT, user_message, temperature=0.7)
```

**验证:** 待 Streamlit 集成后联调

---

### Task 8: 学术润色模块

**目标:** 调用 LLM 润色学术表达，并返回逻辑建议

**文件: `src/polish.py`**

```python
from src.llm import chat
from src.prompts import POLISH_PROMPT, LOGIC_CHECK_PROMPT

def polish_content(raw_text: str, section_title: str = "") -> str:
    """润色学术表达。

    Args:
        raw_text: 用户原始草稿
        section_title: 所在章节标题（用于上下文）
    Returns:
        LLM 返回的润色结果 Markdown
    """
    if not raw_text.strip():
        return "内容为空，无法润色。"

    context = f"## 章节: {section_title}\n\n" if section_title else ""
    user_message = context + raw_text

    return chat(POLISH_PROMPT, user_message, temperature=0.5)


def check_logic(content: str, section_title: str = "") -> str:
    """检查逻辑漏洞。

    Args:
        content: 待检查的文本
        section_title: 所在章节标题
    Returns:
        LLM 返回的审查结果 Markdown
    """
    if not content.strip():
        return "内容为空。"
    
    context = f"## 章节: {section_title}\n\n" if section_title else ""
    user_message = context + content

    return chat(LOGIC_CHECK_PROMPT, user_message, temperature=0.3)
```

---

### Task 9: Session State 管理

**目标:** 统一管理 Streamlit session state

**文件: `src/session.py`**

```python
import streamlit as st

KEYS = {
    "current_paper_id": None,
    "current_step": "select",  # select | input | framework | write_refine | export
    "papers": [],
}

def init_session():
    """初始化 session state。"""
    for key, default in KEYS.items():
        if key not in st.session_state:
            st.session_state[key] = default

def set_state(key, value):
    st.session_state[key] = value

def get_state(key):
    return st.session_state.get(key, KEYS.get(key))
```

---

### Task 10: Streamlit 主应用

**目标:** 构建完整的多步骤 UI，包含：
- Step 0: 论文选择/新建
- Step 1: 素材输入（文献片段 + 研究想法）
- Step 2: AI 生成框架 + 用户确认大纲
- Step 3: 逐章节填充内容 + AI 润色 + 逻辑检查
- Step 4: 参考文献管理与导出

**文件: `app.py`**

```python
import streamlit as st
import sys
sys.path.insert(0, ".")

from src.config import PROJECT_ROOT, DEEPSEEK_API_KEY
from src.db import (
    init_db, create_paper, list_papers, get_paper, update_paper_title, delete_paper,
    add_literature, get_literatures, delete_literature, update_literature_formatted,
    add_outline, get_outlines, clear_outlines, update_outline_content,
    add_idea, get_ideas, delete_idea,
)
from src.session import init_session, set_state, get_state
from src.framework import generate_framework
from src.polish import polish_content, check_logic
from src.reference import format_gb7714, format_all_gb7714

# --- 页面配置 ---
st.set_page_config(
    page_title="AI 论文写作助手",
    page_icon="",
    layout="wide",
    initial_sidebar_state="expanded",
)

# --- 自定义 CSS，浅灰白统一色调 ---
st.markdown("""
<style>
    .stApp { background-color: #f8f9fa; }
    .main-header { color: #2c3e50; font-size: 1.5rem; font-weight: 600; margin-bottom: 1rem; }
    .step-indicator { 
        display: inline-block; padding: 4px 12px; border-radius: 4px; 
        background: #e8eaed; color: #5f6368; margin-right: 6px; font-size: 0.85rem; 
    }
    .step-active { background: #1a73e8; color: white; }
    .section-card {
        background: white; border-radius: 8px; padding: 1.2rem; margin: 0.5rem 0;
        border: 1px solid #e0e0e0; box-shadow: 0 1px 3px rgba(0,0,0,0.05);
    }
    .polished-box {
        background: #f8f9fa; border-left: 4px solid #1a73e8; padding: 1rem;
        border-radius: 4px; margin: 0.5rem 0;
    }
    .ai-note {
        background: #fff8e1; border-left: 4px solid #ffa000; padding: 0.8rem;
        border-radius: 4px; margin: 0.5rem 0; font-size: 0.9rem;
    }
    hr { border-color: #e0e0e0; }
    .footer { color: #9e9e9e; font-size: 0.8rem; text-align: center; margin-top: 2rem; }
</style>
""", unsafe_allow_html=True)

# --- 初始化 ---
init_db()
init_session()

# --- 步骤定义 ---
STEPS = [
    ("select", "选择/新建论文"),
    ("input", "素材输入"),
    ("framework", "框架生成"),
    ("write_refine", "写作润色"),
    ("export", "导出"),
]

# --- 侧边栏 ---
with st.sidebar:
    st.markdown('<div class="main-header">AI 论文写作助手</div>', unsafe_allow_html=True)

    # API Key 检查
    if not DEEPSEEK_API_KEY:
        api_key = st.text_input("DeepSeek API Key", type="password", 
                                help="在 .env 文件中设置 DEEPSEEK_API_KEY，或在此临时输入")
        if api_key:
            import os
            os.environ["DEEPSEEK_API_KEY"] = api_key
        else:
            st.warning("请设置 DeepSeek API Key")
            st.stop()

    st.markdown("---")

    # 论文管理
    st.subheader("论文列表")
    papers = list_papers()
    
    if st.button("+ 新建论文", use_container_width=True):
        pid = create_paper()
        set_state("current_paper_id", pid)
        set_state("current_step", "input")
        st.rerun()

    for p in papers:
        col1, col2 = st.columns([4, 1])
        title_display = p["title"] if p["title"] else f"未命名论文 #{p['id']}"
        with col1:
            if st.button(title_display, key=f"select_{p['id']}", use_container_width=True):
                set_state("current_paper_id", p["id"])
                set_state("current_step", "input")
                st.rerun()
        with col2:
            if st.button("x", key=f"del_{p['id']}"):
                delete_paper(p["id"])
                if get_state("current_paper_id") == p["id"]:
                    set_state("current_paper_id", None)
                    set_state("current_step", "select")
                st.rerun()

    st.markdown("---")
    st.markdown('<div class="footer">Powered by DeepSeek</div>', unsafe_allow_html=True)

# --- 步骤指示器 ---
paper_id = get_state("current_paper_id")
current_step = get_state("current_step")

if paper_id:
    paper = get_paper(paper_id)
    cols = st.columns(len(STEPS))
    for i, (step_key, step_label) in enumerate(STEPS):
        with cols[i]:
            cls = "step-indicator step-active" if step_key == current_step else "step-indicator"
            st.markdown(f'<span class="{cls}">{step_label}</span>', unsafe_allow_html=True)
    st.markdown("---")
else:
    st.info("请在侧边栏选择或新建一篇论文开始")
    st.stop()

# ============================================================
# Step 0: 选择/查看
# ============================================================
if current_step == "select":
    st.markdown("## 论文概览")
    if paper:
        title = st.text_input("论文标题", value=paper.get("title", ""),
                              placeholder="输入论文标题...",
                              on_change=lambda: update_paper_title(paper_id, st.session_state.get(f"title_input_{paper_id}", "")))
        # 实时更新
        if title != paper.get("title", ""):
            update_paper_title(paper_id, title)
    
    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("文献素材", len(get_literatures(paper_id)))
    with col2:
        st.metric("大纲条目", len(get_outlines(paper_id)))
    with col3:
        st.metric("研究想法", len(get_ideas(paper_id)))
    
    if st.button("开始写作", type="primary"):
        set_state("current_step", "input")
        st.rerun()

# ============================================================
# Step 1: 素材输入
# ============================================================
elif current_step == "input":
    st.markdown("## 素材输入")

    # 论文标题
    title = st.text_input("论文标题", value=paper.get("title", ""),
                          placeholder="输入论文标题...", key="title_main")
    if title != paper.get("title", ""):
        update_paper_title(paper_id, title)

    tab1, tab2 = st.tabs(["文献素材", "研究想法"])

    with tab1:
        st.markdown("### 添加文献素材")
        st.caption("粘贴论文片段、书籍摘录等，可附带来源信息以便后续生成参考文献。")

        lit_title = st.text_input("文献标题", key="lit_title")
        lit_snippet = st.text_area("原文片段", height=150, key="lit_snippet",
                                   placeholder="粘贴文献的核心段落...")
        lit_authors = st.text_input("作者（多个用逗号分隔）", key="lit_authors")
        lit_ref_type = st.selectbox("文献类型", 
                                     ["J - 期刊论文", "M - 图书", "D - 学位论文", "EB - 电子资源"],
                                     key="lit_type")

        if st.button("添加文献", type="primary"):
            if lit_title.strip() and lit_snippet.strip():
                ref_type_map = {"J - 期刊论文": "J", "M - 图书": "M", "D - 学位论文": "D", "EB - 电子资源": "EB"}
                add_literature(paper_id, 
                              ref_type=ref_type_map[lit_ref_type],
                              title=lit_title,
                              authors=lit_authors,
                              snippet=lit_snippet)
                st.success("文献已添加")
                st.rerun()
            else:
                st.error("请填写文献标题和片段内容")

        # 已添加的文献
        lits = get_literatures(paper_id)
        if lits:
            st.markdown("---")
            st.markdown("### 已添加文献")
            for lit in lits:
                with st.expander(f"文献: {lit['title'][:50]}", expanded=False):
                    st.text(lit["snippet"][:300] + ("..." if len(lit.get("snippet","")) > 300 else ""))
                    if st.button("删除", key=f"del_lit_{lit['id']}"):
                        delete_literature(lit["id"])
                        st.rerun()

    with tab2:
        st.markdown("### 添加研究想法")
        st.caption("记录你的研究方向、假设、论证思路等。")

        idea_text = st.text_area("你的想法", height=120, key="idea_text",
                                 placeholder="例如：我认为现有研究忽略了 xxx 因素...")

        if st.button("添加想法", type="primary"):
            if idea_text.strip():
                add_idea(paper_id, idea_text)
                st.success("想法已记录")
                st.rerun()
            else:
                st.error("请输入你的想法")

        ideas = get_ideas(paper_id)
        if ideas:
            st.markdown("---")
            st.markdown("### 已记录想法")
            for idea in ideas:
                col1, col2 = st.columns([5, 1])
                with col1:
                    st.markdown(f"> {idea['content']}")
                with col2:
                    if st.button("删除", key=f"del_idea_{idea['id']}"):
                        delete_idea(idea["id"])
                        st.rerun()

    # 导航按钮
    col1, col2 = st.columns([1, 1])
    with col1:
        st.button("返回概览", on_click=lambda: set_state("current_step", "select"))
    with col2:
        if st.button("下一步: 生成框架 →", type="primary"):
            lits = get_literatures(paper_id)
            ideas = get_ideas(paper_id)
            if not lits and not ideas:
                st.error("请先添加至少一条文献素材或研究想法")
            else:
                set_state("current_step", "framework")
                st.rerun()

# ============================================================
# Step 2: 框架生成
# ============================================================
elif current_step == "framework":
    st.markdown("## AI 框架生成")

    lits = get_literatures(paper_id)
    ideas = get_ideas(paper_id)

    # 显示输入摘要
    with st.expander("查看已输入的素材", expanded=False):
        st.markdown(f"**文献素材 ({len(lits)} 条)**")
        for lit in lits:
            st.markdown(f"- {lit['title']}")
        st.markdown(f"**研究想法 ({len(ideas)} 条)**")
        for idea in ideas:
            st.markdown(f"- {idea['content'][:100]}")

    if st.button("生成论文框架", type="primary", key="gen_framework"):
        with st.spinner("AI 正在分析素材并生成框架..."):
            framework_text = generate_framework(lits, ideas)
            st.session_state["framework_text"] = framework_text

    if "framework_text" in st.session_state:
        st.markdown("---")
        st.markdown("### AI 生成的论文框架")
        st.markdown(st.session_state["framework_text"])

        # 手动编辑框架
        st.markdown("---")
        st.markdown("### 确认并编辑大纲")
        st.caption("AI 会根据你编辑后的框架来组织章节结构。你可以在此修改后保存为正式大纲。")

        # 解析框架中的大纲条目（简单按行解析）
        edited_framework = st.text_area(
            "大纲结构（一级用 一、 格式，二级用 1.1 格式）",
            value=st.session_state.get("framework_text", ""),
            height=300,
            key="edited_framework"
        )

        if st.button("保存为正式大纲", type="primary"):
            clear_outlines(paper_id)
            # 解析大纲行
            for line in edited_framework.split("\n"):
                line = line.strip()
                if not line:
                    continue
                # 检测一级标题: 一、 或 1. 
                if line.startswith(("一、", "二、", "三、", "四、", "五、", "六、", "七、", "八、", "九、", "十、")):
                    add_outline(paper_id, line, level=1, sort_order=len(get_outlines(paper_id)))
                # 检测二级: 1.1 或 (一) 格式
                elif line[0].isdigit() and "." in line[:5]:
                    add_outline(paper_id, line, level=2, sort_order=len(get_outlines(paper_id)))
                # 三级: 1.1.1
                elif line.count(".") >= 2 and line[0].isdigit():
                    add_outline(paper_id, line, level=3, sort_order=len(get_outlines(paper_id)))
            st.success(f"大纲已保存，共 {len(get_outlines(paper_id))} 条")
            st.rerun()

        # 显示已保存的大纲
        outlines = get_outlines(paper_id)
        if outlines:
            st.markdown("---")
            st.markdown("### 当前保存的大纲")
            for o in outlines:
                indent = "  " * (o["level"] - 1)
                st.markdown(f"{indent}- {o['title']}")

    # 导航
    col1, col2 = st.columns([1, 1])
    with col1:
        st.button("← 返回素材输入", on_click=lambda: set_state("current_step", "input"))
    with col2:
        outlines = get_outlines(paper_id)
        if outlines:
            if st.button("下一步: 写作润色 →", type="primary"):
                set_state("current_step", "write_refine")
                st.rerun()
        else:
            st.caption("请先生成并保存大纲")

# ============================================================
# Step 3: 写作润色
# ============================================================
elif current_step == "write_refine":
    st.markdown("## 写作与润色")

    outlines = get_outlines(paper_id)
    if not outlines:
        st.warning("没有大纲，请先生成框架")
        if st.button("去生成框架"):
            set_state("current_step", "framework")
            st.rerun()
        st.stop()

    # 选择章节
    section_titles = [f"{o['title']}" for o in outlines]
    selected_idx = st.selectbox("选择章节", range(len(section_titles)),
                                format_func=lambda i: section_titles[i],
                                key="section_select")
    selected_outline = outlines[selected_idx]

    st.markdown(f"### 章节: {selected_outline['title']}")

    # 内容输入区
    raw_content = st.text_area(
        "输入你的论文内容",
        value=selected_outline.get("content_raw", ""),
        height=250,
        key="section_content",
        placeholder="在此输入你的论文草稿..."
    )

    # 保存原始内容
    if raw_content != selected_outline.get("content_raw", ""):
        update_outline_content(selected_outline["id"], content_raw=raw_content)

    col1, col2, col3 = st.columns(3)
    with col1:
        if st.button("AI 学术润色", type="primary", key="polish_btn"):
            if not raw_content.strip():
                st.error("请先输入内容")
            else:
                with st.spinner("AI 正在润色..."):
                    result = polish_content(raw_content, selected_outline["title"])
                    update_outline_content(selected_outline["id"], content_polished=result)
                    st.rerun()

    with col2:
        if st.button("逻辑审查", key="logic_btn"):
            text_to_check = selected_outline.get("content_polished", "") or raw_content
            if not text_to_check.strip():
                st.error("请先输入内容或进行润色")
            else:
                with st.spinner("AI 正在审查逻辑..."):
                    result = check_logic(text_to_check, selected_outline["title"])
                    update_outline_content(selected_outline["id"], ai_note=result)
                    st.rerun()

    with col3:
        if st.button("清空本章", key="clear_btn"):
            update_outline_content(selected_outline["id"], content_raw="", content_polished="", ai_note="")
            st.rerun()

    # 显示润色结果
    polished = selected_outline.get("content_polished", "")
    if polished:
        st.markdown("---")
        st.markdown("### 润色结果")
        # 分离润色正文和修改说明
        if "## 修改说明" in polished:
            parts = polished.split("## 修改说明", 1)
            st.markdown('<div class="polished-box">' + parts[0] + '</div>', unsafe_allow_html=True)
            with st.expander("修改说明"):
                st.markdown(parts[1].split("## 逻辑建议")[0] if "## 逻辑建议" in parts[1] else parts[1])
        else:
            st.markdown('<div class="polished-box">' + polished + '</div>', unsafe_allow_html=True)

    # 显示逻辑建议
    ai_note = selected_outline.get("ai_note", "")
    if ai_note:
        with st.expander("AI 逻辑审查"):
            st.markdown(ai_note)

    # 导航
    col1, col2 = st.columns([1, 1])
    with col1:
        st.button("← 返回框架", on_click=lambda: set_state("current_step", "framework"))
    with col2:
        st.button("下一步: 导出 →", on_click=lambda: set_state("current_step", "export"), type="primary")

# ============================================================
# Step 4: 导出
# ============================================================
elif current_step == "export":
    st.markdown("## 导出")

    # 全文预览
    st.markdown("### 论文全文预览")
    outlines = get_outlines(paper_id)
    paper_title = paper.get("title", "未命名论文")

    full_text_parts = [f"# {paper_title}\n"]
    for o in outlines:
        prefix = "#" * o["level"]
        full_text_parts.append(f"{prefix} {o['title']}\n")
        content = o.get("content_polished", "") or o.get("content_raw", "")
        if content:
            # 去掉修改说明部分
            if "## 修改说明" in content:
                content = content.split("## 修改说明")[0]
            full_text_parts.append(content + "\n")

    full_text = "\n".join(full_text_parts)
    st.text_area("全文", full_text, height=400, key="full_text")

    st.download_button(
        label="下载 Markdown",
        data=full_text,
        file_name=f"{paper_title or '论文'}.md",
        mime="text/markdown",
    )

    # 参考文献
    st.markdown("---")
    st.markdown("### GB/T 7714 参考文献")

    lits = get_literatures(paper_id)

    # 手动添加参考文献
    with st.expander("手动添加/编辑参考文献", expanded=False):
        ref_raw = st.text_area("粘贴参考文献原始信息（AI 会自动解析）", 
                               height=100, key="ref_raw",
                               placeholder="例如: 张三, 李四. 深度学习综述[J]. 软件学报, 2023")
        if st.button("AI 解析并添加"):
            if ref_raw.strip():
                from src.llm import chat
                from src.prompts import REFERENCE_PARSE_PROMPT
                import json
                try:
                    result = chat(REFERENCE_PARSE_PROMPT, ref_raw)
                    data = json.loads(result)
                    data["raw_input"] = ref_raw
                    add_literature(paper_id, **{k: v for k, v in data.items() if k != "raw_input"})
                    st.success("已解析并添加")
                    st.rerun()
                except Exception as e:
                    st.error(f"解析失败: {e}")

    if lits:
        st.markdown("#### 已录入文献")
        for lit in lits:
            col1, col2 = st.columns([4, 1])
            with col1:
                formatted = lit.get("formatted", "")
                if not formatted:
                    formatted = format_gb7714(lit)
                st.markdown(f"- {formatted}")
            with col2:
                if st.button("删除", key=f"del_ref_{lit['id']}"):
                    delete_literature(lit["id"])
                    st.rerun()

        # 一键格式化
        if st.button("重新格式化全部参考文献"):
            for lit in lits:
                formatted = format_gb7714(lit)
                update_literature_formatted(lit["id"], formatted)
            st.success("已重新格式化")
            st.rerun()

        # 导出参考文献
        ref_list = format_all_gb7714(lits)
        st.download_button(
            label="下载参考文献 (GB/T 7714)",
            data=ref_list,
            file_name=f"{paper_title or '论文'}_参考文献.txt",
            mime="text/plain",
        )
    else:
        st.info("暂无文献，请在素材输入步骤中添加或在上面手动添加")

    # 导航
    st.button("← 返回写作", on_click=lambda: set_state("current_step", "write_refine"))


if __name__ == "__main__":
    pass  # streamlit run app.py 启动
```

**验证:** `streamlit run app.py` — 检查以下流程：
1. 新建论文
2. 输入文献素材 + 想法
3. 生成框架
4. 填充章节内容并润色
5. 导出全文和参考文献

---

### Task 11: 启动脚本与 .gitignore

**文件: `run.bat`** (Windows 快速启动)
```bat
@echo off
cd /d "%~dp0"
call .venv\Scripts\activate.bat 2>nul || echo 请先创建虚拟环境: python -m venv .venv && .venv\Scripts\pip install -r requirements.txt
streamlit run app.py
```

**文件: `.gitignore`**
```
.venv/
.env
__pycache__/
*.pyc
data/papers.db
.streamlit/
```

---

## 验证检查清单

- [ ] `pip install -r requirements.txt` 无报错
- [ ] 配置 `.env` 中 DEEPSEEK_API_KEY 后 `python -c "from src.llm import chat; print(chat('hi','hi'))"` 正常返回
- [ ] `python -c "from src.db import init_db; init_db(); print('OK')"` 建表成功
- [ ] `python -c "from src.reference import format_gb7714; ..."` 期刊/图书/学位论文格式化正确
- [ ] `streamlit run app.py` 启动后完成完整流程：新建 → 输入 → 框架 → 润色 → 导出
- [ ] 参考文献 GB/T 7714 格式符合标准

---

## 后续迭代方向（非 MVP）

1. **文献智能提取**：上传 PDF → AI 自动提取关键论点
2. **多轮对话润色**：对同一段落反复优化
3. **引用定位**：在润色后文本中自动标注引用位置
4. **BibTeX 支持**：导入/导出 BibTeX 格式
5. **多人协作**：论文项目共享
6. **模板系统**：不同学科/期刊的格式模板

---

*计划创建时间: 2026-07-12*
