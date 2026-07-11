"""AI论文写作助手 — 自动化功能测试套件。

用法: python tests/test_suite.py

覆盖:
  T01-T05  DB CRUD (paper/literature/idea/outline/style_profile)
  T06-T07  GB/T 7714 引用格式化 (4种类型)
  T08-T09  风格分析器
  T10-T11  Prompt 构建 (学科+个人风格注入)
  T12-T14  模块签名与导入
  T15-T16  润色历史与Schema迁移
  T17      API 集成冒烟测试 (需 DEEPSEEK_API_KEY)
"""

import sys, os, json, time, io, traceback

# === 环境准备 ===
PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(PROJECT_ROOT)
sys.path.insert(0, PROJECT_ROOT)

# 捕获 stdout 用于日志
log_buffer = io.StringIO()

class Tee:
    def __init__(self, *files):
        self.files = files
    def write(self, s):
        for f in self.files:
            f.write(s)
    def flush(self):
        for f in self.files:
            f.flush()

sys.stdout = Tee(sys.__stdout__, log_buffer)

# --- 测试框架 ---
results = []
def test(id_: str, name: str, fn):
    """运行单个测试，记录结果。"""
    start = time.time()
    try:
        fn()
        elapsed = time.time() - start
        results.append({"id": id_, "name": name, "status": "PASS", "elapsed": elapsed})
        print(f"  [{id_}] PASS  {name}  ({elapsed:.2f}s)")
    except Exception as e:
        elapsed = time.time() - start
        tb = traceback.format_exc()
        results.append({"id": id_, "name": name, "status": "FAIL", "elapsed": elapsed, "error": str(e), "traceback": tb})
        print(f"  [{id_}] FAIL  {name}  ({elapsed:.2f}s)")
        print(f"         {e}")

def assert_eq(a, b, msg=""):
    assert a == b, f"expected {b!r}, got {a!r}" + (f" — {msg}" if msg else "")

def assert_true(cond, msg=""):
    assert cond, msg

def assert_in(needle, haystack, msg=""):
    assert needle in haystack, f"{needle!r} not found" + (f" — {msg}" if msg else "")


# ================================================================
# 测试开始
# ================================================================
print("=" * 65)
print("  AI论文写作助手 — 自动化功能测试")
print(f"  时间: {time.strftime('%Y-%m-%d %H:%M:%S')}")
print(f"  Python: {sys.version.split()[0]}")
print(f"  项目: {PROJECT_ROOT}")
print("=" * 65)
print()

# === 加载测试数据 ===
data_path = os.path.join(PROJECT_ROOT, "tests", "test_data.json")
with open(data_path, "r", encoding="utf-8") as f:
    TD = json.load(f)

# ================================================================
# T01: 数据库初始化
# ================================================================
def t01():
    from src.db import init_db, get_db
    init_db()
    conn = get_db()
    tables = [r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name"
    ).fetchall()]
    conn.close()
    for t in ["paper", "literature", "outline", "idea", "style_profile"]:
        assert_in(t, tables, f"table {t} missing")

test("T01", "数据库初始化 (5张表)", t01)


# ================================================================
# T02: Paper CRUD
# ================================================================
def t02():
    from src.db import create_paper, get_paper, update_paper_title, list_papers, delete_paper
    pid = create_paper("测试论文-T02")
    assert_true(pid > 0)
    paper = get_paper(pid)
    assert_eq(paper["title"], "测试论文-T02")
    update_paper_title(pid, "更新后的标题")
    paper2 = get_paper(pid)
    assert_eq(paper2["title"], "更新后的标题")
    papers = list_papers()
    assert_true(any(p["id"] == pid for p in papers))
    delete_paper(pid)
    assert_true(get_paper(pid) is None)

test("T02", "Paper CRUD (创建/读取/更新/列表/删除)", t02)


# ================================================================
# T03: Literature CRUD + GB/T 7714
# ================================================================
def t03():
    from src.db import create_paper, delete_paper
    from src.db import add_literature, get_literatures, delete_literature, update_literature_formatted
    from src.reference import format_gb7714

    pid = create_paper("文献测试-T03")

    for i, lit_data in enumerate(TD["literature_samples"]):
        lid = add_literature(
            pid,
            ref_type=lit_data["ref_type"],
            title=lit_data["title"],
            authors=lit_data["authors"],
            journal=lit_data.get("journal", ""),
            year=lit_data.get("year", ""),
            volume=lit_data.get("volume", ""),
            issue=lit_data.get("issue", ""),
            pages=lit_data.get("pages", ""),
            publisher=lit_data.get("publisher", ""),
            url=lit_data.get("url", ""),
            snippet=lit_data.get("snippet", ""),
        )
        assert_true(lid > 0, f"add_literature[{i}] failed")

    lits = get_literatures(pid)
    assert_eq(len(lits), len(TD["literature_samples"]))

    # GB/T 7714 格式化验证
    for lit in lits:
        formatted = format_gb7714(lit)
        matching = [s for s in TD["literature_samples"] if s["title"] == lit["title"]]
        if matching and "expected_gb7714" in matching[0]:
            expected = matching[0]["expected_gb7714"]
            # [EB/OL] 类型含动态日期，用子串匹配
            if lit.get("ref_type") == "EB":
                assert_true(
                    formatted.startswith(expected[:30]),
                    f"GB/T 7714 EB mismatch: {formatted[:50]}",
                )
            else:
                assert_eq(formatted, expected,
                         f"GB/T 7714 mismatch for {lit['title'][:30]}")

        update_literature_formatted(lit["id"], formatted)

    # 验证 formatted 字段已写入
    lits2 = get_literatures(pid)
    for lit in lits2:
        assert_true(len(lit.get("formatted", "")) > 10, f"formatted not saved for {lit['id']}")

    delete_paper(pid)

test("T03", "Literature CRUD + GB/T 7714 格式化 (5条验证)", t03)


# ================================================================
# T04: Idea + Outline CRUD
# ================================================================
def t04():
    from src.db import create_paper, delete_paper
    from src.db import add_idea, get_ideas, delete_idea
    from src.db import add_outline, get_outlines, clear_outlines, update_outline_content

    pid = create_paper("想法大纲测试-T04")

    for idea_data in TD["idea_samples"]:
        iid = add_idea(pid, idea_data["content"])
        assert_true(iid > 0)

    ideas = get_ideas(pid)
    assert_eq(len(ideas), len(TD["idea_samples"]))

    outlines_data = [
        ("一、引言", 1),
        ("1.1 研究背景", 2),
        ("1.2 研究意义", 2),
        ("二、文献综述", 1),
        ("2.1 深度学习在NLP中的应用", 2),
        ("2.2 学术写作辅助工具现状", 2),
        ("三、方法论", 1),
    ]
    for i, (title, level) in enumerate(outlines_data):
        oid = add_outline(pid, title, level=level, sort_order=i)
        assert_true(oid > 0)

    outlines = get_outlines(pid)
    assert_eq(len(outlines), len(outlines_data))

    # 更新内容
    update_outline_content(outlines[0]["id"], content_raw="这是引言部分的草稿内容。")
    outlines2 = get_outlines(pid)
    assert_eq(outlines2[0]["content_raw"], "这是引言部分的草稿内容。")

    # 清空
    clear_outlines(pid)
    assert_eq(len(get_outlines(pid)), 0)

    delete_paper(pid)

test("T04", "Idea + Outline CRUD (含更新/清空)", t04)


# ================================================================
# T05: Style Profile CRUD
# ================================================================
def t05():
    from src.db import add_style_profile, list_style_profiles, get_style_profile, delete_style_profile
    from src.db import create_paper, get_paper, delete_paper, update_paper_style

    sid = add_style_profile(
        name="测试风格-T05",
        source="test.pdf",
        discipline="sciences",
        features={"voice": {"person": "third"}},
        instructions="使用第三人称。",
    )
    assert_true(sid > 0)

    profiles = list_style_profiles()
    assert_true(any(p["id"] == sid for p in profiles))

    full = get_style_profile(sid)
    assert_eq(full["features"]["voice"]["person"], "third")

    # 关联论文
    pid = create_paper("风格关联-T05")
    update_paper_style(pid, sid)
    paper = get_paper(pid)
    assert_eq(paper["style_profile_id"], sid)

    delete_paper(pid)
    delete_style_profile(sid)
    assert_true(get_style_profile(sid) is None)

test("T05", "Style Profile CRUD (创建/关联/删除)", t05)


# ================================================================
# T06: GB/T 7714 — 4种文献类型 + 边界情况
# ================================================================
def t06():
    from src.reference import format_gb7714, format_all_gb7714

    # 期刊 [J] 标准
    d = {"ref_type": "J", "authors": "张三, 李四", "title": "深度学习综述",
         "journal": "软件学报", "year": "2023", "volume": "34", "issue": "2", "pages": "100-120"}
    r = format_gb7714(d)
    assert_in("深度学习综述[J]", r)
    assert_in("34(2)", r)

    # 期刊 无期号
    d2 = {"ref_type": "J", "authors": "Wang", "title": "ML Methods", "journal": "Nature", "year": "2020", "volume": "580", "pages": "1-10"}
    r2 = format_gb7714(d2)
    assert_in("ML Methods[J]", r2)
    assert_in("Nature", r2)

    # 图书 [M]
    d3 = {"ref_type": "M", "authors": "李航", "title": "统计学习方法", "publisher": "清华大学出版社", "year": "2019"}
    r3 = format_gb7714(d3)
    assert_in("统计学习方法[M]", r3)
    assert_in("清华大学出版社", r3)

    # 学位论文 [D]
    d4 = {"ref_type": "D", "authors": "赵六", "title": "知识图谱研究", "publisher": "浙江大学", "year": "2023"}
    r4 = format_gb7714(d4)
    assert_in("知识图谱研究[D]", r4)
    assert_in("浙江大学", r4)

    # 电子资源 [EB]
    d5 = {"ref_type": "EB", "authors": "OpenAI", "title": "GPT-4 Report", "year": "2024", "url": "https://arxiv.org/abs/2303.08774"}
    r5 = format_gb7714(d5)
    assert_in("GPT-4 Report[EB/OL]", r5)
    assert_in("https://arxiv.org", r5)

    # >3 作者截断 (英文)
    d6 = {"ref_type": "J", "authors": "A;B;C;D;E", "title": "T", "journal": "J", "year": "2024", "pages": "1"}
    r6 = format_gb7714(d6)
    assert_in("et al", r6)

    # 批量格式化
    lits = [d, d3, d4]
    batch = format_all_gb7714(lits)
    assert_in("[1]", batch)
    assert_in("[2]", batch)
    assert_in("[3]", batch)

test("T06", "GB/T 7714 — 4种类型 + 边界(无期号/>3作者/批量)", t06)


# ================================================================
# T07: 参考文献格式化 — 期望值精确匹配
# ================================================================
def t07():
    from src.reference import format_gb7714

    for sample in TD["literature_samples"]:
        formatted = format_gb7714(sample)
        expected = sample["expected_gb7714"]
        if sample["ref_type"] == "EB":
            assert_true(formatted.startswith(expected[:30]),
                       f"EB mismatch: {formatted[:50]}")
        else:
            assert_eq(formatted, expected,
                     f"mismatch: {sample['title'][:30]}")

test("T07", "GB/T 7714 — 测试数据5条精确匹配", t07)


# ================================================================
# T08: 风格分析器 — 特征提取
# ================================================================
def t08():
    from src.style_analyzer import extract_style

    text = TD["style_text_sample"]
    profile = extract_style(text)

    traits = TD["expected_style_traits"]
    features = profile["features"]

    assert_eq(features["voice"]["person"], traits["voice"])
    assert_true(features["voice"]["avoid_i"])
    assert_eq(features["vocabulary"]["tone"], traits["tone"])
    assert_true(features["sentence"]["avg_length"] < traits["avg_sentence_upper"])

    # 关键术语检查
    for term in traits["key_terms"]:
        assert_in(term, features["vocabulary"]["top_academic_terms"])

    assert_in("第三人称", profile["style_instructions"])
    assert_in("数据驱动", profile["style_instructions"])
    assert_in("本研究", profile["style_instructions"])

test("T08", "风格分析器 — 特征提取 + 指令生成", t08)


# ================================================================
# T09: 风格分析器 — 边界情况
# ================================================================
def t09():
    from src.style_analyzer import extract_style

    # 空文本
    p1 = extract_style("")
    assert_true("features" in p1)
    assert_eq(p1["features"]["sentence"]["total_sentences"], 0)

    # 纯英文
    p2 = extract_style("This study examines the effect of X on Y. The results show significant correlation.")
    assert_true("features" in p2)

    # 第一人称（"我"优先于"我们"）
    p3 = extract_style("我认为这个问题很重要。我们采用了问卷调查法。")
    assert_eq(p3["features"]["voice"]["person"], "first_singular")

test("T09", "风格分析器 — 边界(空文本/英文/第一人称)", t09)


# ================================================================
# T10: Prompt 构建 — 7种学科风格
# ================================================================
def t10():
    from src.prompts import DISCIPLINE_STYLES, build_polish_prompt

    for key in ["general", "humanities", "sciences", "medical", "economics", "law", "education"]:
        assert_in(key, DISCIPLINE_STYLES)
        p = build_polish_prompt(key, 1)
        name = DISCIPLINE_STYLES[key]["name"]
        assert_in(name, p, f"discipline '{key}' name not in prompt")

    # 未知学科回退
    p = build_polish_prompt("nonexistent", 1)
    assert_in("通用学术", p)

test("T10", "Prompt — 7种学科风格 + 未知回退", t10)


# ================================================================
# T11: Prompt 构建 — 个人风格注入
# ================================================================
def t11():
    from src.prompts import build_polish_prompt, build_framework_prompt, build_draft_prompt

    style = "使用第三人称，句子简洁，以数据驱动论述为主。"

    p = build_polish_prompt("sciences", 1, personal_style=style)
    assert_in("个人写作风格", p)
    assert_in("使用第三人称", p)

    p2 = build_polish_prompt("general", 3, personal_style=style)
    assert_in("个人写作风格", p2)
    assert_in("第 3 轮", p2)

    f = build_framework_prompt("economics", personal_style=style)
    assert_in("个人写作风格", f)

    d = build_draft_prompt("medical", "T", "S", ["idea"], "lit", "methods", personal_style=style)
    assert_in("个人写作风格", d)

    # 空风格 = 不注入
    e = build_polish_prompt("general", 1, personal_style="")
    assert_true("个人写作风格" not in e)

test("T11", "Prompt — 个人风格注入 (polish/framework/draft/空值)", t11)


# ================================================================
# T12: 模块导入完整性
# ================================================================
def t12():
    modules = [
        "src.config", "src.llm", "src.prompts", "src.db",
        "src.reference", "src.framework", "src.polish",
        "src.session", "src.style_analyzer",
    ]
    for mod in modules:
        __import__(mod)
        # 确保可重复导入
        import importlib
        importlib.reload(sys.modules[mod])

test("T12", "所有9个模块可导入 + 可reload", t12)


# ================================================================
# T13: API Key 守卫
# ================================================================
def t13():
    from src.framework import generate_framework
    from src.polish import polish_content, check_logic

    # 无 API Key 时不应抛异常
    r1 = generate_framework([], [])
    assert_true(isinstance(r1, str) and len(r1) > 0)

    r2 = polish_content("", "")
    assert_in("为空", r2)

    r3 = check_logic("", "")
    assert_in("为空", r3)

test("T13", "API Key 守卫 — 无Key不崩溃", t13)


# ================================================================
# T14: 润色历史 JSON 轮次追踪
# ================================================================
def t14():
    from src.db import create_paper, delete_paper, add_outline, clear_outlines
    from src.db import add_polish_round, get_polish_history

    pid = create_paper("历史测试-T14")
    oid = add_outline(pid, "测试章节", level=1, sort_order=0)

    r1 = add_polish_round(oid, "v1 before", "v1 after")
    assert_eq(r1, 1)

    r2 = add_polish_round(oid, "v2 before", "v2 after")
    assert_eq(r2, 2)

    r3 = add_polish_round(oid, "v3 before", "v3 after")
    assert_eq(r3, 3)

    history = get_polish_history(oid)
    assert_eq(len(history), 3)
    assert_eq(history[0]["round"], 1)
    assert_eq(history[2]["round"], 3)
    assert_in("v2 after", history[1]["after"])

    clear_outlines(pid)
    delete_paper(pid)

test("T14", "润色历史 — 3轮JSON追踪", t14)


# ================================================================
# T15: Schema 迁移兼容性
# ================================================================
def t15():
    from src.db import get_db
    conn = get_db()

    paper_cols = [r[1] for r in conn.execute("PRAGMA table_info(paper)").fetchall()]
    for col in ["discipline", "style_profile_id"]:
        assert_in(col, paper_cols, f"paper.{col} missing")

    outline_cols = [r[1] for r in conn.execute("PRAGMA table_info(outline)").fetchall()]
    assert_in("polish_history", outline_cols, "outline.polish_history missing")

    # style_profile 表存在
    tables = [r[0] for r in conn.execute(
        "SELECT name FROM sqlite_master WHERE type='table'"
    ).fetchall()]
    assert_in("style_profile", tables)

    conn.close()

test("T15", "Schema 迁移 — 所有列和表正确", t15)


# ================================================================
# T16: Session State
# ================================================================
def t16():
    # session 模块依赖 streamlit runtime，仅验证代码可导入
    import importlib
    import src.session
    importlib.reload(src.session)
    assert_true(hasattr(src.session, "init_session"))
    assert_true(hasattr(src.session, "get"))
    assert_true(hasattr(src.session, "set_"))

test("T16", "Session State 模块可导入", t16)


# ================================================================
# T17: API 集成冒烟测试 (需 DEEPSEEK_API_KEY)
# ================================================================
def t17():
    from src.config import DEEPSEEK_API_KEY
    if not DEEPSEEK_API_KEY or DEEPSEEK_API_KEY == "your_api_key_here":
        print("         (跳过 — 未配置 DEEPSEEK_API_KEY)")
        return

    from src.llm import chat
    response = chat("回复 'OK' 即可。", "hello", temperature=0.1)
    assert_true(len(response) > 0)
    print(f"         API响应: {response[:80]}")

test("T17", "DeepSeek API 冒烟测试", t17)


# ================================================================
# 汇总
# ================================================================
print()
print("=" * 65)
passed = sum(1 for r in results if r["status"] == "PASS")
failed = sum(1 for r in results if r["status"] == "FAIL")
total_elapsed = sum(r["elapsed"] for r in results)
print(f"  结果: {passed} 通过 / {failed} 失败 / {len(results)} 总计")
print(f"  耗时: {total_elapsed:.2f}s")
print("=" * 65)

# 保存 JSON 结果
report_path = os.path.join(PROJECT_ROOT, "tests", "test_results.json")
with open(report_path, "w", encoding="utf-8") as f:
    json.dump({
        "timestamp": time.strftime("%Y-%m-%d %H:%M:%S"),
        "python_version": sys.version.split()[0],
        "project_root": PROJECT_ROOT,
        "summary": {"passed": passed, "failed": failed, "total": len(results), "elapsed_s": round(total_elapsed, 2)},
        "results": results,
    }, f, ensure_ascii=False, indent=2)

# 保存日志
log_path = os.path.join(PROJECT_ROOT, "tests", "test_log.txt")
with open(log_path, "w", encoding="utf-8") as f:
    f.write(log_buffer.getvalue())

print(f"\n  报告: {report_path}")
print(f"  日志: {log_path}")
print()

sys.exit(1 if failed > 0 else 0)
