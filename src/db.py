"""SQLite 数据库模块：建表 + CRUD 操作。"""
import json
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
    """初始化所有表（幂等）。"""
    conn = get_db()
    conn.executescript("""
        CREATE TABLE IF NOT EXISTS paper (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            title TEXT DEFAULT '',
            discipline TEXT DEFAULT '',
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
            FOREIGN KEY (paper_id) REFERENCES paper(id) ON DELETE CASCADE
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
            polish_history TEXT DEFAULT '[]',
            FOREIGN KEY (paper_id) REFERENCES paper(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS idea (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            paper_id INTEGER NOT NULL,
            content TEXT NOT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY (paper_id) REFERENCES paper(id) ON DELETE CASCADE
        );

        CREATE TABLE IF NOT EXISTS style_profile (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            source TEXT DEFAULT '',
            discipline TEXT DEFAULT 'general',
            features_json TEXT DEFAULT '{}',
            instructions TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        );
    """)
    # 迁移：为旧数据库添加新列
    _migrate(conn)
    conn.commit()
    conn.close()


def _migrate(conn: sqlite3.Connection):
    """增量迁移旧数据库结构。"""
    try:
        conn.execute("ALTER TABLE paper ADD COLUMN discipline TEXT DEFAULT ''")
    except sqlite3.OperationalError:
        pass
    try:
        conn.execute("ALTER TABLE outline ADD COLUMN polish_history TEXT DEFAULT '[]'")
    except sqlite3.OperationalError:
        pass
    try:
        conn.execute("ALTER TABLE paper ADD COLUMN style_profile_id INTEGER DEFAULT NULL")
    except sqlite3.OperationalError:
        pass


# ============================================================
# Paper CRUD
# ============================================================

def create_paper(title: str = "") -> int:
    conn = get_db()
    cur = conn.execute("INSERT INTO paper (title) VALUES (?)", (title,))
    conn.commit()
    pid = cur.lastrowid
    conn.close()
    return pid


def list_papers() -> list:
    conn = get_db()
    rows = conn.execute(
        "SELECT id, title, created_at, updated_at FROM paper ORDER BY updated_at DESC"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_paper(paper_id: int) -> dict | None:
    conn = get_db()
    row = conn.execute("SELECT * FROM paper WHERE id=?", (paper_id,)).fetchone()
    conn.close()
    return dict(row) if row else None


def update_paper_title(paper_id: int, title: str):
    conn = get_db()
    conn.execute(
        "UPDATE paper SET title=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
        (title, paper_id),
    )
    conn.commit()
    conn.close()


def update_paper_discipline(paper_id: int, discipline: str):
    conn = get_db()
    conn.execute(
        "UPDATE paper SET discipline=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
        (discipline, paper_id),
    )
    conn.commit()
    conn.close()


def delete_paper(paper_id: int):
    conn = get_db()
    conn.execute("DELETE FROM paper WHERE id=?", (paper_id,))
    conn.commit()
    conn.close()


# ============================================================
# Literature CRUD
# ============================================================

def add_literature(paper_id: int, ref_type: str = "J", **kwargs) -> int:
    conn = get_db()
    fields = [
        "paper_id", "ref_type", "title", "authors", "journal", "year",
        "volume", "issue", "pages", "publisher", "url", "doi",
        "snippet", "raw_input",
    ]
    values = {}
    for f in fields:
        if f in ("paper_id", "ref_type"):
            continue
        values[f] = kwargs.get(f, "")
    values["paper_id"] = paper_id
    values["ref_type"] = ref_type
    columns = ", ".join(values.keys())
    placeholders = ", ".join(["?" for _ in values])
    cur = conn.execute(
        f"INSERT INTO literature ({columns}) VALUES ({placeholders})",
        list(values.values()),
    )
    conn.commit()
    lid = cur.lastrowid
    conn.close()
    return lid


def update_literature_formatted(lit_id: int, formatted: str):
    conn = get_db()
    conn.execute(
        "UPDATE literature SET formatted=? WHERE id=?", (formatted, lit_id)
    )
    conn.commit()
    conn.close()


def update_literature_field(lit_id: int, **kwargs):
    """更新文献的任意字段。"""
    if not kwargs:
        return
    conn = get_db()
    sets = ", ".join(f"{k}=?" for k in kwargs)
    values = list(kwargs.values()) + [lit_id]
    conn.execute(f"UPDATE literature SET {sets} WHERE id=?", values)
    conn.commit()
    conn.close()


def get_literatures(paper_id: int) -> list:
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM literature WHERE paper_id=? ORDER BY id", (paper_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def delete_literature(lit_id: int):
    conn = get_db()
    conn.execute("DELETE FROM literature WHERE id=?", (lit_id,))
    conn.commit()
    conn.close()


# ============================================================
# Outline CRUD
# ============================================================

def add_outline(
    paper_id: int,
    title: str,
    parent_id: int | None = None,
    level: int = 1,
    sort_order: int = 0,
    ai_note: str = "",
) -> int:
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO outline (paper_id, parent_id, level, title, sort_order, ai_note) "
        "VALUES (?,?,?,?,?,?)",
        (paper_id, parent_id, level, title, sort_order, ai_note),
    )
    conn.commit()
    oid = cur.lastrowid
    conn.close()
    return oid


def get_outlines(paper_id: int) -> list:
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM outline WHERE paper_id=? ORDER BY sort_order, id",
        (paper_id,),
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def update_outline_content(
    outline_id: int,
    content_raw: str | None = None,
    content_polished: str | None = None,
    ai_note: str | None = None,
    polish_history: str | None = None,
):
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
    if polish_history is not None:
        sets.append("polish_history=?")
        values.append(polish_history)
    if sets:
        values.append(outline_id)
        conn.execute(
            f"UPDATE outline SET {', '.join(sets)} WHERE id=?", values
        )
        conn.commit()
    conn.close()


def clear_outlines(paper_id: int):
    conn = get_db()
    conn.execute("DELETE FROM outline WHERE paper_id=?", (paper_id,))
    conn.commit()
    conn.close()


def add_polish_round(outline_id: int, before: str, after: str) -> int:
    """追加一轮润色记录到 polish_history JSON。

    Returns:
        新轮次编号 (1-based)
    """
    conn = get_db()
    row = conn.execute(
        "SELECT polish_history FROM outline WHERE id=?", (outline_id,)
    ).fetchone()
    history = json.loads(row["polish_history"]) if row else []
    round_num = len(history) + 1
    history.append({
        "round": round_num,
        "before": before[:2000],  # 截断以防过大
        "after": after[:2000],
    })
    conn.execute(
        "UPDATE outline SET polish_history=? WHERE id=?",
        (json.dumps(history, ensure_ascii=False), outline_id),
    )
    conn.commit()
    conn.close()
    return round_num


def get_polish_history(outline_id: int) -> list[dict]:
    """获取某章节的完整润色历史。"""
    conn = get_db()
    row = conn.execute(
        "SELECT polish_history FROM outline WHERE id=?", (outline_id,)
    ).fetchone()
    conn.close()
    if not row or not row["polish_history"]:
        return []
    try:
        return json.loads(row["polish_history"])
    except (json.JSONDecodeError, TypeError):
        return []


# ============================================================
# Idea CRUD
# ============================================================

def add_idea(paper_id: int, content: str) -> int:
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO idea (paper_id, content) VALUES (?,?)", (paper_id, content)
    )
    conn.commit()
    iid = cur.lastrowid
    conn.close()
    return iid


def get_ideas(paper_id: int) -> list:
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM idea WHERE paper_id=? ORDER BY id", (paper_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def delete_idea(idea_id: int):
    conn = get_db()
    conn.execute("DELETE FROM idea WHERE id=?", (idea_id,))
    conn.commit()
    conn.close()


# ============================================================
# Style Profile CRUD
# ============================================================

def add_style_profile(name: str, source: str = "", discipline: str = "general",
                      features: dict = None, instructions: str = "") -> int:
    conn = get_db()
    cur = conn.execute(
        "INSERT INTO style_profile (name, source, discipline, features_json, instructions) "
        "VALUES (?,?,?,?,?)",
        (name, source, discipline,
         json.dumps(features or {}, ensure_ascii=False),
         instructions),
    )
    conn.commit()
    sid = cur.lastrowid
    conn.close()
    return sid


def list_style_profiles() -> list:
    conn = get_db()
    rows = conn.execute(
        "SELECT id, name, source, discipline, instructions, created_at "
        "FROM style_profile ORDER BY created_at DESC"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def get_style_profile(profile_id: int) -> dict | None:
    conn = get_db()
    row = conn.execute(
        "SELECT * FROM style_profile WHERE id=?", (profile_id,)
    ).fetchone()
    conn.close()
    if not row:
        return None
    d = dict(row)
    try:
        d["features"] = json.loads(d.pop("features_json", "{}"))
    except (json.JSONDecodeError, TypeError):
        d["features"] = {}
    return d


def delete_style_profile(profile_id: int):
    conn = get_db()
    conn.execute("DELETE FROM style_profile WHERE id=?", (profile_id,))
    # 取消关联
    conn.execute(
        "UPDATE paper SET style_profile_id=NULL WHERE style_profile_id=?",
        (profile_id,),
    )
    conn.commit()
    conn.close()


def update_paper_style(paper_id: int, style_profile_id: int | None):
    conn = get_db()
    conn.execute(
        "UPDATE paper SET style_profile_id=?, updated_at=CURRENT_TIMESTAMP WHERE id=?",
        (style_profile_id, paper_id),
    )
    conn.commit()
    conn.close()
