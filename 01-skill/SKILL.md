---
name: paper-assistant
description: "Use when building, running, or troubleshooting the AI论文写作助手 (AI Paper Writing Assistant) — a Streamlit web app for academic paper writing with AI-powered framework generation, multi-round polish, GB/T 7714 references, discipline-specific styles, and personal style learning from uploaded thesis PDFs. Target users: undergraduate/graduate students writing theses and course papers."
version: 1.0.0
author: Hermes Agent
license: MIT
platforms: [windows, linux, macos]
metadata:
  hermes:
    tags: [paper-writing, academic, streamlit, deepseek, gb7714, style-learning]
    related_skills: [personal-kb, ocr-and-documents]
---

# AI 论文写作助手 (Paper Assistant)

> AI 研究助理：梳理论证逻辑、找漏洞、改学术表达，观点判断你来定。

## Overview

面向大三大四本科生和研究生的 AI 论文写作辅助系统。基于 DeepSeek API + Streamlit Web 界面，提供「素材输入 → 框架生成 → 写作润色 → 导出」四步工作流。核心差异化能力：(1) 上传你写的好论文让 AI 学习你的写作风格，避免千篇一律的 AI 腔；(2) 7 种学科风格 + 个人风格双重注入；(3) GB/T 7714 参考文献自动格式化；(4) 四维结构化论证体检。

## When to Use

触发词：
- "论文写作"、"写论文"、"论文助手"
- "帮我梳理论文框架"
- "润色这段学术表达"
- "生成 GB/T 7714 参考文献"
- "学习我的写作风格"、"上传论文学风格"
- "启动论文助手"

不用于：
- 非学术写作（小说、公众号、文案）
- 英文论文为主（当前中文优化为主，英文支持有限）
- 替代文献检索工具

## Architecture

```
用户输入(文献片段+想法) → [框架生成] → [逐章写作] → [多轮润色] → [导出MD+参考文献]
                                     ↑                         ↑
                              学科风格(7种)            个人风格(从PDF学)
```

**核心模块** (`scripts/`):

| 文件 | 职责 |
|---|---|
| `app.py` | Streamlit 主应用，5步骤流程+侧边栏管理 |
| `config.py` | 全局配置，DeepSeek API Key + 路径 |
| `llm.py` | DeepSeek Chat API 客户端封装 |
| `prompts.py` | System Prompt 模板，7种学科风格定义，个人风格注入 |
| `db.py` | SQLite CRUD（5张表）+ 增量迁移 |
| `reference.py` | GB/T 7714-2015 格式化引擎（4种文献类型） |
| `framework.py` | 框架生成：输入素材→输出标题建议+大纲+论证链+漏洞 |
| `polish.py` | 学术润色 + AI 初稿生成 + 四维论证体检 |
| `session.py` | Streamlit session state 管理 |
| `style_analyzer.py` | 6维写作风格特征提取+指令生成 |

**数据模型：** paper → literature / outline / idea，style_profile 独立表，outline.polish_history JSON 字段存多轮记录。

## Setup

### 1. 安装依赖

```bash
pip install -r requirements.txt
```

### 2. 配置 API Key

```bash
cp .env.example .env
# 编辑 .env，填入 DEEPSEEK_API_KEY=sk-xxxxxxxx
```

### 3. 启动

```bash
streamlit run app.py
# 或双击 run.bat (Windows)
```

访问 `http://localhost:8501`

## Usage

### 四步核心流程

**Step 1 — 素材输入：** 粘贴文献核心段落（支持期刊/图书/学位论文/电子资源四类），填写来源信息；记录研究想法。

**Step 2 — 框架生成：** AI 分析素材→生成标题建议+层级大纲+论证逻辑链+潜在漏洞。确认后保存为正式大纲。

**Step 3 — 写作润色：** 可选择「AI 生成初稿」让 AI 根据素材和想法自动撰写，也可手动输入。支持多轮迭代：AI 润色→你改观点→AI 再润色→...每轮保存历史。提供「论证体检」按钮进行四维结构化审查（论点-证据映射/逻辑跳跃/反例/补证建议）。

**Step 4 — 导出：** Markdown 全文 + GB/T 7714 参考文献一键下载。

### 学科风格

侧边栏选择，7 种可选：

| Key | 名称 | 核心特征 |
|---|---|---|
| `general` | 通用学术 | 标准学术规范 |
| `sciences` | 理工科 | 简洁直接、被动语态、数据驱动 |
| `humanities` | 人文社科 | 长句思辨、概念精确、辩证推进 |
| `medical` | 医学 | IMRaD 结构、循证表述、MeSH 术语 |
| `economics` | 经管类 | 假说-模型-实证、因果严谨 |
| `law` | 法学 | 三段论、法条标注、应然vs实然 |
| `education` | 教育学 | 理论-实践双向、案例去隐私化 |

### 个人风格学习

侧边栏「管理风格档案」→ 上传你的优秀论文 PDF → AI 提取 6 维风格特征（句长/语态/衔接词/词汇倾向/段落密度/引用风格）→ 生成可读的风格指令 → 保存为档案 → 选择应用到当前论文。此后所有 AI 输出（框架/初稿/润色）都会模仿你的写作风格。

### 参考文献格式

GB/T 7714-2015 标准，支持四种类型自动格式化：
- [J] 期刊：`作者. 题名[J]. 刊名, 年, 卷(期): 页码.`
- [M] 图书：`作者. 书名[M]. 出版社, 年.`
- [D] 学位论文：`作者. 题名[D]. 保存单位, 年.`
- [EB/OL] 电子资源：`作者. 题名[EB/OL]. (日期)[引用日期]. URL.`

中英文自动检测，>3 作者自动截断（中文"等"，英文"et al"）。

## Common Pitfalls

1. **API Key 未配置：** 所有 AI 功能（框架/初稿/润色/体检）需要 DeepSeek API Key。无 Key 时会显示中文提示而非崩溃。
2. **上传 PDF 需要 pymupdf：** 已经自动安装。如果失败，手动 `pip install pymupdf`。
3. **个人风格指令可能过长：** 风格指令会注入到每个 Prompt 中，如果论文文本过长导致指令过于详细，可能挤占 token 预算。风格提取器已做自动截断。
4. **EB/OL 引用日期动态变化：** 电子资源格式中包含当前日期，精确匹配测试需跳过此字段。
5. **大纲解析依赖固定格式：** 一级标题必须是「一、」开头，二级「1.1」开头。其他格式可能解析失败。
6. **项目打包为 Skill 需适配导入：** 源码从 `src/xxx` 变为扁平目录后，所有 `from src.xxx import` 需改为 `from xxx import`，`config.py` 的路径需从 `Path(__file__).parent.parent` 改为 `Path.cwd()`。详见 `references/bug-fixes.md` 第 5 条。

## Verification Checklist

- [ ] `pip install -r requirements.txt` 无报错
- [ ] `.env` 中 DEEPSEEK_API_KEY 已配置
- [ ] `streamlit run app.py` 启动正常，浏览器可访问
- [ ] 新建论文→输入文献+想法→生成框架→AI 初稿→润色→导出 全链路可用
- [ ] 上传 PDF → 学习风格 → 选择风格 → 后续输出体现个人风格
- [ ] GB/T 7714 四种类型格式化正确
- [ ] `python test_suite.py` 17/17 通过
