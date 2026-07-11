# AI 论文写作助手

AI 研究助理：梳理论证逻辑、找漏洞、改学术表达，观点判断你来定。

## 目录结构

```
├── 01-skill/                   # Hermes Agent Skill 完整包
│   ├── SKILL.md                # Skill 主文档
│   ├── scripts/                # 11个Python模块
│   ├── references/             # 测试数据 + 测试报告
│   └── templates/              # .env模板 + requirements + 启动脚本
├── 02-test-data/               # 测试数据集
│   └── test_data.json          # 文献/想法/风格样本 + GB/T 7714期望值
├── 03-test-records/            # 测试记录
│   ├── test_log.txt            # 完整执行日志
│   ├── test_results.json       # 结构化结果 (17项)
│   └── test_report.md          # 测试记录报告
└── 04-iteration-report/        # 迭代升级说明
    └── skill-iteration-report.md  # 5步迭代法, 3轮迭代
```
