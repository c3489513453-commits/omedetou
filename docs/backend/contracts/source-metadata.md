# 来源元数据合同

## 稳定合同

- `source.document_title` 是资料名称，`document_type` 只能是三种受支持类型。
- `source.book_title` 是教材名称，用于将不同页、课的卡片归入同一本教材；新建解析任务由管理员填写，既有 JSON 缺失时可按旧合同导入。
- 扫描 PDF 的 N 等级由管理员填写，是权威值；模型或页眉 OCR 只能生成冲突提示，不能覆盖。
- `pdf_page` 是 WPS/PDF 阅读器从 1 开始的页序号，只用于处理与溯源。
- `source.page` 是教材实际印刷页码，供后台和 App 展示；不得写入 PDF 页序号。
- `source.display` 由本地确定性逻辑生成，稳定 ID 使用同一套规范化来源。
- 教材名称不替代 `display`，也不参与现有稳定卡片 ID 的计算。

## 兼容规则

- `detected` 可直接使用；`inferred` 必须进入人工复核；`unresolved` 只能进入候选卡。
- 普通 PDF 和 XMind 不适用的字段保留为 `null`，不要伪造页码或等级。
- 页图、OCR 原文和置信信息属于审核产物，不得混入最终 App Schema。

## 变更流程

新增来源类型或重新解释页码字段前，先更新 Envelope、Schema、适配器测试和本合同，并通知资料上传、资料解析、卡片审核和学习端接口工作域。
