# AI 论文写作助手 (Paper Writing Assistant)

AI 研究助理：梳理论证逻辑、找漏洞、改学术表达，观点判断你来定。

面向大三大四本科生和研究生的 AI 论文写作辅助系统。基于 DeepSeek API + Streamlit Web 界面。

## 快速开始

```bash
pip install -r requirements.txt
cp .env.example .env    # 编辑填入 DEEPSEEK_API_KEY
streamlit run app.py    # 访问 http://localhost:8501
```

## 核心功能

- **框架生成**: 输入文献片段+研究想法 → AI 输出标题建议、层级大纲、论证逻辑链、潜在漏洞
- **学术润色**: 口语转学术书面语，支持多轮迭代（AI 润色→你改观点→AI 再润色→…）
- **GB/T 7714 引用**: 自动格式化 [J]/[M]/[D]/[EB] 四种文献类型
- **学科风格**: 7 种学科（理工/人文/医学/经管/法学/教育/通用）
- **个人风格学习**: 上传你的论文 PDF，AI 学习你的写作风格，后续输出模仿你的风格

## 项目结构

```
├── app.py                 # Streamlit 主应用
├── src/                   # 核心模块
│   ├── config.py          # 全局配置
│   ├── llm.py             # DeepSeek API
│   ├── prompts.py         # Prompt 模板 (7学科+个人风格)
│   ├── db.py              # SQLite CRUD (5表)
│   ├── reference.py       # GB/T 7714 格式化引擎
│   ├── framework.py       # 框架生成
│   ├── polish.py          # 润色 + 初稿 + 逻辑审查
│   ├── session.py         # Streamlit 状态管理
│   └── style_analyzer.py  # 6维风格特征提取
├── tests/                 # 测试
│   ├── test_data.json     # 测试数据集
│   ├── test_suite.py      # 17项自动化测试
│   └── test_report.md     # 测试记录报告
└── docs/
    └── skill-iteration-report.md  # 迭代升级说明 (5步法)
```

## 测试

```bash
python tests/test_suite.py   # 17项自动化测试
```

## Skill

本项目也封装为 Hermes Agent skill，见:
- Skill 文件: `~/.hermes/skills/productivity/paper-assistant/`
- Skill 文档: `skill_view('paper-assistant')`
