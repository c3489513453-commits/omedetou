# Dify 输出标题核心读音，详情读音恢复

## 当前实现

此前语法 Dify 三个提取分支只输出 grammar/variants/usages，后台 enrich_card_readings 统一生成 reading；仅在 TTS 前清洗不能让卡片字段从源头正确。本轮修改为 Dify 输出 content.reading，后台候选合同接受该字段，最终卡片优先保留提供的读音，缺失/null 时才从 grammar 补生成。例句仍按既有规则处理，例句 TTS 使用 ja。

三个 Dify 提取分支加入统一规则 `prompts/grammar-title-reading-v1.md`：只读语法核心，排除词性接续说明、说明性注释；保留语法本身可选音；无法确定返回 null 并标记 review。工作流同时明确 review 层级和 extraction_method 固定映射。正式语法标题保持原样。

本地 DSL 和通用候选提示词已同步。真实 Dify 应用 39bb53ef-fd88-4b9a-ae9b-71b1cdcdb428 已更新到发布版本 5c20929a-7358-4029-a487-ab854ccea9f1（图 hash 6e0f782bf5e259718ac9377da5bb5af6dd4e1fa8e99074e78d9017e046570200），原发布版本保留。只将经过隔离验证的三个提取节点提示词变更合入，输入检查、模型配置、接续工作流及密钥保持。

列表详情显式显示语法 reading（此前会因 show_reading=false 被隐藏），不改变个人设置或其它练习的显示设置。已用关闭全局 Reading 的模拟账号验证此详情仍显示读音，单含义拆卡及收藏不变。

## 验证

- 新建独立测试 Dify 应用运行真实 API，4 条标题分别得到「になくてはならないものである」「によって」「のではない」「ずみ」。候选 Schema 通过，最终卡片读音与 Dify 输出相同。真实运行是 ordinary_pdf 分支，其余分支进行了同规则配置及 DSL 合同检查，未声称全部分支真实材料验收。
- 首次真实验收发现模型生成 pdf_text_extraction 和错放 content.review；收紧约束后复测通过。
- cards/workflow/processing/audio reading policy：156 项 + 40 子测试通过；完整前端 628 项通过；隔离 Chromium 375/390/430px 通过。
- 备份 `.tmp/dify-title-reading-20261110/before.yaml`；测试与启用报告同目录，不存明文 API 密钥。
- 本地后台已重启启用，健康正常。42 张现有数据库表无改变，核验 `.tmp/dify-reading-enable-20261110/report.json`。没有批量重解析现有教材、改写旧卡片 reading 或生成正式音频。

旧卡片和旧音频不会随工作流配置追溯变化；后续新解析或明确重新处理时才使用新规则。上轮 TTS 输入兜底清洗仍保留用于旧数据，不能替代本轮从源头输出正确字段。
