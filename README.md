# Java AI 小红书内容生产 Pipeline

面向有经验的 Java 开发者的审核前内容流水线，专注把 AI 工具更新转成真实研发场景里的用法、边界和判断。每篇本地生成六页工程实践型 PNG，不登录或发布小红书，也不调用图片模型。

## 快速开始

```powershell
py -3.12 -m pip install -e .
py -3.12 -m app validate-account --account ai-programming
py -3.12 -m app run --account ai-programming --date 2026-07-14
py -3.12 -m app check output/ai-programming/2026-07-14/drafts
```

`daily --account <id>` 是兼容入口。离线检查可追加 `--demo` 或 `--dry-run`。

真实事件写入 `data/ai-programming/events.json`。输出位于：

```text
output/ai-programming/{date}/
├── discovery.json
├── analysis.json
├── daily-summary.md
├── topic-ranking.json
├── run-report.md
└── drafts/
```

每篇草稿目录包含 `visual-plan.json`、六张发布图片和仅供审核的 `contact-sheet.png`。

## 验证

```powershell
py -3.12 -B -m unittest discover -s tests
py -3.12 -m ruff check .
```
