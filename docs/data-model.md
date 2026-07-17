# 数据模型

## Event

真实输入位于 `data/{account_id}/events.json`。必填字段：

| 字段 | 含义 |
| --- | --- |
| `product` | 产品名 |
| `title` | 草稿标题 |
| `claim` | 官方原文直接支持的事实 |
| `action` | 读者可执行的动作 |
| `limitation` | 未开放范围、未验证项或其他边界 |
| `source_name` | 官方来源名称 |
| `source_url` | 必须命中启用的官方 URL 白名单 |
| `published_at` | 带时区的 ISO 8601 发布时间 |
| `evidence` | 可回到来源核验的证据摘要 |
| `cover_text` | 六页轮播的封面文案 |
| `visual` | 六页视觉计划，包含各页标题、信息点、流程和边界 |
| `reader_problem` | 具体读者问题 |
| `opinion` | 克制、不虚构体验的判断 |
| `recommendation` | 基于事实的建议 |

`trust` 和 `demo` 由加载路径确定，真实事件不能自行把二手来源伪装为官方来源。

## Discovery

`output/{account_id}/YYYY-MM-DD/discovery.json` 是事实阶段快照，保存产品、标题、事实、限制、官方来源、发布时间和证据。它不生成小红书内容，也不修改输入事件。

## Analysis

`output/{account_id}/YYYY-MM-DD/analysis.json` 保存每条事件的分数、目标用户、建议角度、风险点、是否入选和明确拒绝原因。未入选不等于运行失败；超出时间窗、重复或超过每日数量上限都会如实记录。

## Post

运行时对象包含 `title`、`cover`、`body`、`tags`。它由 Event 和当前 `AccountContext` 确定性组装，不保存数据库。

## Manifest

`drafts/manifest.json` 保存账号、生成时间、模式、篇数、每篇图片数、阶段产物、排版问题、质量问题和人工审核要求。`check` 以它为批次校验入口。

## Run report

`output/{account_id}/YYYY-MM-DD/run-report.md` 保存账号、开始/结束时间、总耗时、输入、筛选、生成、跳过、质量问题、模型调用、Token、图片和 QA 状态。
