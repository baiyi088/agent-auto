# 系统架构

```text
accounts/ai-programming/ 配置、Prompt、风格、知识库
                    |
                    v
             AccountContext
                    |
data/ai-programming/events.json -> 来源白名单 -> 选题评分/QA -> 六页视觉计划与渲染
                    |
                    v
output/ai-programming/{date}/{discovery, analysis, daily-summary, topic-ranking, run-report, drafts}
```

`AccountContext` 是当前 Java AI 账号的运行上下文。事件加载、评分、文案组装、QA、图片主题和输出都显式接收它。Prompt 按公共规则、任务规则、账号规则与风格、本次选题与来源、输出结构分层加载。

`discovery.json` 保存本次输入的可核验事实，`analysis.json` 保存每条事件的评分、目标用户、建议角度、入选状态和拒绝原因。当前仍由 Codex 一次性写入 `events.json`，阶段产物先用于审计，不新增 Agent 间调用。

当前只运营 `ai-programming`，不设计多账号共享和隔离。采集仍由 Codex 浏览账号配置中的官方页面，Python 不隐式联网；等无人值守采集成为真实需求时，再增加最小采集能力。

视觉由一个 Pillow 轮播渲染器完成，每篇固定六页：封面、问题、事实、Java 流程、行动和结论；另生成六图审核预览。
