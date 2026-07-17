# Codex 内容生产流程

1. 当前固定 `account_id=ai-programming`，读取 `accounts/ai-programming/sources.yaml`，只浏览 `enabled=true` 的厂商官方更新页。
2. 只选页面明确标注为过去 72 小时内发布的更新；没有就写入空事件列表，不凑数。
3. 把合格内容写入 `data/ai-programming/events.json`，数量不超过账号的 `daily_output_count`，结构见 `data/events.example.json`。事实和发布时间必须能从 `source_url` 直接核验，不写虚构体验；每条必须包含六页 `visual` 计划。
4. 运行 `python -m app run --account ai-programming --date YYYY-MM-DD`，再执行 `python -m app check output/ai-programming/YYYY-MM-DD/drafts`。

每篇生成 6 张连续的 1080×1440 工程实践型图片和 1 张审核预览图，不调用图片模型。不得登录或发布小红书。
