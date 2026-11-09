# 多用法卡片独立标题与拆分设计

日期：2026-10-05

## 1. 目标

管理员在后台审核同一父卡的多个 `usages[]` 时，可以为其中某个知识卡独立修改语法标题、语法 reading 和变体。当这三类父级字段不再一致时，后台将用法拆成真正独立的标准卡片，使学习端最终以独立卡片展示。

## 2. 现状和根因

Schema 1.2 将 `content.grammar`、`content.reading`、`content.variants` 放在父卡层，`content.usages[]` 只包含含义、接续、搭配、例句、高亮和注意。后台界面为了并排审核而重复显示父级字段，并用 `data-shared-field` 保持同步；保存时仅读取第一个剩余用法的共享字段。

因此，单纯取消前端联动会让第二张的修改在保存时丢失，必须同时建立后台拆分边界。

## 3. 设计决策

### 3.1 不改 Schema 和 Dify

- Dify 继续按当前合同输出“一张语法卡 + 多个 usages”。
- Schema 1.2 不增加 usage 级 grammar、reading 或 variants。
- 人工审核是拆分的唯一触发点；自动提取和候选最终化不复制拆分逻辑。

### 3.2 按共享字段分组

编辑器提交每个可见知识卡的：

- 原 usage 索引；
- grammar；
- reading；
- variants；
- 完整 usage 内容。

服务端对 grammar、reading 和 variants 做稳定化后分组。三者完全相同的用法仍保存为一张多用法卡；任一字段不同则成为独立卡片。

### 3.3 ID、版本和状态

- 包含页面上第一个剩余 usage 的分组保留原卡 ID，与现有允许修改标题但不改稳定 ID 的规则一致。
- 其余分组使用现有 `build_card_id(source, grammar, variants)` 生成新 ID。
- 新 ID 已存在时，整次操作返回 HTTP 409，不对原卡或任何新卡进行部分写入。
- 原卡增加 `draft_split` 版本；新卡以 `usage_split` 作为第 1 版。
- 新卡复用原 `source_file_id` 和 `import_batch_id`，保留来源和批次查询能力。
- 新卡根据 reading、highlight 和已有审核问题计算 `has_issues` 或 `edited_pending_confirmation`，不自动发布。

### 3.4 已发布数据

拆分操作只更改草稿。若原卡已发布，学习端继续读取旧 `published_payload`，直到管理员完成审核并分别发布拆分后的卡片。这避免一次草稿保存立即让学习端丢卡。

## 4. API 和页面

- 新增专用的多用法草稿保存请求，携带 `expected_version` 和按页面顺序的知识卡列表。
- 保留现有单卡 `PUT /api/cards/{id}/draft` 兼容能力；新页面使用拆分感知端点。
- 取消三个父级字段的输入联动。每张编辑卡可独立修改，卡片顶部预览只跟随本卡输入。
- 保存响应返回原卡详情和新建卡 ID，页面显示“已拆分为 N 张独立卡片”，随后刷新原卡详情。
- 删除某个用法的现有页面行为保留；最后一个用法仍不能移除。

## 5. 事务与失败处理

拆分在同一 SQLite 事务中完成：验证乐观并发版本、请求中的 usage 索引和字段结构、新 ID 冲突、reading 和 highlight 问题后，才同时写入原卡和新卡。任意检查失败均回滚。

## 6. 测试范围

- 界面不再同步 grammar、reading 和 variants；提交每个知识卡的独立值。
- 字段相同时不拆分，原多用法结构保持。
- 第二个标题改为 `～得ない` 时生成第二张卡，两张各只包含自己的 usage。
- 三个及以上 usage 可按共享字段稳定分组。
- 新 ID 冲突、版本冲突和非法 usage 索引均不产生部分写入。
- 原卡已发布时保留旧发布快照，拆分新卡不自动进入学习 API。
- 新卡的来源文件、导入批次、版本和问题记录正确。
- 完整 Python、后台 Node 和 `git diff --check` 回归。

## 7. 交接和整合

本项属于卡片审核工作域。实施完成后更新 `docs/backend/handoffs/card-review.md`、`docs/backend/integration-status.md` 和全项目总交接末尾摘要。功能分支只能标记 `ready_for_integration`；后台总控合并并完成整体验证后才能标记 `integrated`。
