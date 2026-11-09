# 卡片数据合同

## 稳定合同

- 权威 Schema 位于 `schemas/grammar-card-v1.2.schema.json`；旧 1.0、1.1 只用于兼容导入和历史比对。
- 正式文档使用 `schema_version: "1.2"`，每张卡保留稳定 `id`、`source`、`content` 和 `review`。
- `source.book_title` 为新增的非空教材名称。为兼容已存档的 1.0–1.2 JSON，Schema 暂允许缺失；新建后台解析任务会填写并写入最终卡片，学习端优先使用该字段分组。
- `content.reading` 为非空字符串。存在日文例句时，`example.reading` 为非空字符串；没有日文例句时二者均为 `null`。
- `content.usages` 中每个用法在 App 中是一张独立学习卡，但后台可在同一语法详情中并排审核。
- 稳定 ID 由本地规则生成，Dify 和管理员编辑均不得随意改写。
- 每个 `example` 必须含 `highlights`。正式偏移为 UTF-16 code unit 半开区间；surface 必须与正文范围一致，group 表示一次语法匹配。

## 兼容规则

- 1.0、1.1 JSON 可以进入后台人工处理；缺少 reading 或可信 highlights 时不得作为 1.2 发布。
- 空字段候选必须保留进入后台，并生成阻断问题；不能因单卡不完整丢弃整批数据。
- 旧数据只补可编辑空数组并产生阻断问题，不根据语法标题猜测。学习端只返回能通过当前正式 Schema 和高亮语义校验的已发布 payload。

## 变更流程

修改字段、必填性或多用法含义前，先更新 Schema、合法和非法样例及本合同，再通知卡片审核、Reading 审核和学习端接口工作域。兼容性破坏必须升级 Schema 版本。
