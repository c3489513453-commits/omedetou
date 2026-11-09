# 接续练习后台生产线设计

日期：2026-10-07

状态：设计已确认，等待书面规范审阅

目标分支：`feat/connection-exercise-backend`

基线：`main@c07215d`

## 1. 目标与边界

本功能在现有 Grammar Card Schema 1.2、SQLite 管理后台、Sudachi Reading、高亮定位和发布快照机制之上，新增独立的“接续练习后台生产线”。它以已经完成人工内容审核的卡片 usage 为唯一内容来源，完成候选收集、Sudachi 形态分析、独立 Dify 生成、本地最终化、人工审核、发布和学习端只读输出。

练习数据不进入 Grammar Card Schema 1.2，不改变现有卡片发布语义。知识卡片审核或发布不等待练习生成；练习生成失败也不阻止知识卡片继续流转。本分支不实现正式学习端答题 UI、学习记录、积分、错题本、间隔重复或服务端判题。

## 2. 已确认的产品决策

知识卡片审核时提供三个动作：

- “仅完成知识卡片审核”：不创建候选记录，但合格 usage 仍可在“可加入候选”列表中发现。
- “审核并加入候选库”：创建 usage 级候选记录，不立即调用 Dify。
- “暂不生成接续练习”：创建或更新为 `skipped`，普通候选列表不再显示，管理员可筛选并恢复。

历史已审核卡片不在迁移时批量写入候选表；候选页面动态发现符合资格的历史 usage，管理员可按来源、导入批次或卡片批量加入。

学习 API 返回稳定 option ID 和 `correct_option_id`。本地学习端可以安全随机排列选项，但本分支不新增服务端答题接口。

## 3. 总体架构

采用“独立关系模型 + 共享基础能力”方案。练习使用独立表、状态机、版本、Dify 配置和学习 API，只复用现有数据库会话、Sudachi tokenizer、UTF-16 工具、高亮语义和后台应用外壳。

数据流如下：

```text
已审核 Grammar Card 1.2
        │
        ▼
资格与失效检测
        │
        ▼
usage 级候选库 ──────► 跳过／恢复
        │
        ▼
持久化生成任务
        │
        ├──► Sudachi 形态分析
        │
        └──► 独立 Dify 工作流
                    │
                    ▼
              原始候选留档
                    │
                    ▼
        本地定位、UTF-16 与结构校验
                    │
                    ▼
              不可变练习版本
                    │
          ┌─────────┴─────────┐
          ▼                   ▼
       待人工审核          生成失败
          │
          ▼
       已审核待发布
          │
          ▼
       发布快照
          │
          ▼
独立只读学习 API
```

建议模块边界：

- `connection_eligibility`：资格、身份匹配、指纹和失效。
- `connection_morphology`：Sudachi 形态证据。
- `connection_candidate`：Dify 输入输出合同和候选清理。
- `connection_validation`：答案定位、UTF-16、选项和重建校验。
- `connection_service`：状态转换、版本、审核、发布和归档。
- `connection_jobs`：幂等队列、Dify 调用、失败与恢复。
- 独立管理 API、学习 API 和后台页面组件。

## 4. 生成资格

usage 必须同时满足：

- 来源卡片的当前版本已完成内容审核；该事实由最新卡片版本动作和版本号判断，不能只依赖当前复用了 `archived` 的页面状态；已发布的当前版本同样视为已审核；
- 当前草稿是 Grammar Card Schema 1.2；
- `connection` 去除空白后非空；
- `example.ja` 去除空白后非空；
- `example.highlights` 通过当前语义校验并至少包含一个语法 group；
- 没有活动中的同输入生成任务；
- 尚无当前有效练习，或现有练习已经过期，或管理员明确请求重新生成。

卡片完成审核的三个接续练习选择与既有 `review_complete` 在同一数据库事务中记录。后续再次保存卡片草稿会使“当前版本已审核”失效，直到管理员再次完成审核；练习发布快照是否失效仍由第 6 节的精确来源指纹决定。

资格判断不按动词、名词、形容词、助动词、固定表达或小句类型预先过滤。无法可靠判断的项目进入人工审核，不静默删除。

## 5. usage 身份与来源快照

Grammar Card Schema 1.2 不新增 `usage_id`。练习子系统首次接收 usage 时生成不可变 `source_usage_key`，并保存：

- `card_id`；
- 当前 `usage_index`；
- 卡片 `version_number`；
- grammar、connection、example.ja、highlights 的规范化值和指纹；
- 综合生成输入指纹；
- 来源文件和导入批次关联。

卡片更新后，系统使用规范化内容指纹重新匹配：

- 唯一内容匹配但索引变化：保留 `source_usage_key` 并迁移当前索引。
- 没有匹配：标记现有练习 `stale`。
- 出现多个匹配：标记 `stale` 并生成身份歧义问题。
- 拆卡后能以唯一来源内容匹配：迁移到新 `card_id`；否则进入人工确认。

## 6. 指纹与精确失效

分别保存以下 SHA-256 指纹：

- `grammar_fingerprint`
- `connection_fingerprint`
- `example_fingerprint`
- `highlights_fingerprint`
- `generation_input_fingerprint`

以下变化立即使当前练习和发布快照过期，并从学习 API 撤出：

- 语法标题；
- connection；
- 日文例句；
- 语法高亮；
- usage 被删除；
- usage 身份无法唯一匹配。

只修改 meaning、中文例句、reading、notes、collocations 或来源展示字段时，不自动失效。工作流版本升级本身不使旧发布内容过期；只有新版本被明确声明为不兼容时才批量标记 `stale`。

旧发布快照始终保留在历史中。来源相关变化时，旧快照立即停止返回；新版本重新生成、审核和发布后才恢复可见。来源未变化的主动重新生成允许旧发布快照继续可见，直到新版本发布。

## 7. 数据模型

新增独立表：

### 7.1 `connection_candidates`

每个 `source_usage_key` 一条当前绑定记录。保存卡片和 usage 关联、来源批次、当前资格状态、全部来源指纹、跳过原因、创建与更新时间。`source_usage_key` 唯一。

### 7.2 `connection_generation_jobs`

逐 usage 的持久化生成任务。保存候选 ID、输入指纹、工作流版本、幂等键、状态、重试次数、最近安全阶段、错误摘要、请求摘要和时间戳。活动幂等键必须唯一。

### 7.3 `connection_raw_candidates`

不可变保存每次 Dify 原始文本、解析后的候选 JSON、候选 Schema 版本、工作流版本和接收时间。不得含 API Key。

### 7.4 `connection_exercises`

练习逻辑实体。保存 `exercise_id`、`source_usage_key`、当前状态、当前草稿版本 ID、当前发布快照 ID、归档和过期信息。一个来源 usage 同时只有一个活动练习实体。

### 7.5 `connection_exercise_versions`

不可变保存每次生成或人工编辑后的完整练习文档、Sudachi 摘要、本地校验结果、风险问题、生成方法、工作流版本、作者动作和时间。版本号在单个练习内唯一。

### 7.6 `connection_publications`

不可变发布快照。保存已审核版本、发布时来源指纹、发布时间和撤出时间。重新发布创建新记录，不覆盖旧记录。

### 7.7 `connection_review_issues`

保存结构化 issue code、消息、严重程度、是否阻断、是否解决及解决时间。版本历史中的问题快照仍不可变。

迁移 downgrade 只删除上述练习子系统表，不修改知识卡片、卡片版本或导入批次表。

## 8. 状态机

主要状态：

```text
eligible
  → queued
  → generating
  → generation_failed
  → needs_review
  → approved
  → published
  → stale
```

旁路状态为 `skipped` 和 `archived`。

规则：

- 批量生成只是逐项状态转换，不要求整批事务成功。
- `generation_failed` 可安全重试。
- `needs_review` 允许人工修改，修改产生新版本。
- `approved` 表示已审核待发布。
- 发布只能从 `approved` 进行，快捷动作“审核并立即发布”仍先记录审核，再记录发布。
- `published` 在来源相关变化后转为 `stale`，学习端立即不可见。
- 已发布练习只能归档，不能从普通界面物理删除。
- 未发布草稿或失败候选删除前写入可恢复备份。

所有修改使用乐观并发版本号。非法状态转换返回 409，不做部分写入。

## 9. Sudachi 形态分析

复用项目现有 SudachiPy 0.7.0、`sudachidict_core` 和缓存 tokenizer，不安装第二套分词系统。

对完整日文例句按当前默认 split mode 分析，向 Dify 提供每个 morpheme 的：

- surface；
- dictionary form；
- normalized form；
- 词性层级；
- 活用类型；
- 活用形；
- reading；
- 是否未登录词；
- Python 字符索引仅作为内部诊断信息，不作为正式前端偏移。

Sudachi 只提供证据和矛盾检查，不单独决定教学接续或最终答案。保存到练习版本的是必要摘要；完整内部细节不得进入学习 API。

## 10. 独立 Dify 工作流

新建独立应用 `接续练习生成 v1`，保存独立 DSL、提示词、候选 JSON Schema、样例、测试和部署说明。它与“日语语法提取-三资料分流”共用本地 Dify 和模型供应商，但使用不同应用 ID 和单独的 `app-` 密钥配置槽。

输入至少包含：卡片 ID、usage key、usage 索引、卡片版本、grammar、connection、日文例句、正式高亮、Sudachi 形态证据和工作流版本。

Dify 输出候选包含：

- `suitability`；
- `target_highlight_group`；
- `answer_surface`；
- dictionary form、词性和实际接续形式；
- 四个候选选项；
- explanation；
- `needs_review`；
- issues。

Dify 不输出或控制权威 start/end，不直接发布，不写 SQLite。候选无法确认时必须显式 `needs_review`，不能伪造答案。

后台分别保存知识卡片提取和接续练习工作流密钥；浏览器、日志、错误和仓库中都不返回完整密钥。

## 11. 本地最终化与校验

本地最终化按固定顺序执行：

1. 校验 Dify 候选 JSON Schema。
2. 验证 `target_highlight_group` 存在。
3. 确定该 group 的最早语法高亮起点。
4. 只在该语法实例之前、同一例句行内查找 `answer_surface`。
5. 要求只有一个可信定位；多个定位不得自动选择。
6. 将 Python 字符范围转换为 UTF-16 code unit 半开区间。
7. 禁止答案范围与任何语法高亮重叠。
8. 禁止跨行、跨代理对或越界。
9. 校验四个选项均非空，按 NFC 和空白规范化后互不重复。
10. 校验正确答案文本存在于 options，且只有一个 `correct_option_id`。
11. 使用 Sudachi 检查候选原形、词性、活用类型和活用形是否明显矛盾。
12. 验证 `sentence_before + answer_surface + sentence_after` 精确重建原句。

结构错误会拒绝创建可审核草稿，并把任务置为 `generation_failed` 或结构无效。语义风险但结构安全的候选进入 `needs_review`。

重点人工审核包括：定位不唯一、多 group 歧义、允许多个答案、干扰项可能正确、Dify 与 Sudachi 矛盾、长小句边界、OCR/OOV、例句与 connection 冲突以及无法形成三个合理干扰项。

管理员修改答案时优先输入或选择 `answer_surface`，服务端重新定位并计算范围。无法唯一定位时，管理员必须明确选择目标 group 和具体文本位置；保存仍须通过重建、重叠和 UTF-16 校验，不能直接绕过偏移校验。

## 12. Connection Exercise Schema 1.0

正式练习文档独立版本化，包含：

- `schema_version` 和 `exercise_type`；
- 稳定 `exercise_id`；
- 来源卡片、usage key、索引、卡片版本和全部来源指纹；
- grammar 与 connection；
- 原句、前后文本、答案 surface 和 UTF-16 范围；
- 四个稳定 option ID 与文本；
- `correct_option_id`；
- 对学习有用的原形、词性和接续形式；
- explanation；
- 生成和审核元数据。

Sudachi 完整分析、Dify 原始候选、内部风险详情和后台任务状态不属于学习端 Schema。

## 13. 后台管理

后台新增独立导航区域：

- 接续练习候选库；
- 生成任务；
- 接续练习待审核；
- 已审核待发布；
- 已发布、已过期、已跳过和已归档。

候选库支持按来源、导入批次、卡片和 usage 筛选及全选，显示 grammar、connection、日文例句、来源和状态。支持加入、批量生成、跳过、恢复、失败重试和重新生成。

审核页显示原句、挖空预览、正确答案、三个干扰项、connection、Dify 解释、Sudachi 摘要、本地校验、风险、来源卡片链接和版本历史。管理员可以修改答案、group、选项、正确项和解释，或重新生成、跳过、归档、审核通过、发布以及审核并立即发布。

审核和发布始终记录为两个独立动作。

## 14. 管理 API 与学习 API

管理 API 按资源划分候选、任务、练习版本、审核、发布、归档和批量操作。批量接口返回每项成功或失败结果，不因单项失败回滚其他项。

稳定学习入口为：

`GET /api/learning/connection-exercises`

只返回：

- 有当前发布快照；
- 未归档；
- 未过期；
- 仍与来源卡片一致；
- 通过当前 Connection Exercise Schema；
- 其来源卡片仍存在且未归档；

的记录。

学习响应包含 `correct_option_id`，但不保证正确选项位置。不得返回 Dify 原始候选、Sudachi 内部分析、草稿、审核问题、后台状态或生成任务信息。合法空结果返回 HTTP 200 和空 exercises 数组。

## 15. 后台任务、幂等与恢复

点击生成后立即创建持久化任务并返回。任务使用单工作线程或明确限流队列，以免并发 Dify 调用和 Sudachi 分析挤占本机资源。

幂等键由候选 ID、生成输入指纹和工作流版本组成。同一幂等键同时只允许一个活动任务。任务按以下安全阶段推进：

```text
queued → morphology_ready → dify_candidate_saved → finalized → persisted
```

每个阶段先原子保存产物或数据库记录，再更新阶段。进程重启后从最近安全阶段恢复；已保存 Dify 候选不重复调用模型。超时、网络错误和服务端错误可重试，结构无效候选保留原始内容并进入失败或人工处理。

## 16. 测试策略

所有实现使用测试先行。至少覆盖：

- connection 为空、例句为空或高亮不可信时不具备资格；
- 一卡多 usages 独立候选和生成；
- 历史已审核 usage 动态发现；
- usage 重排、拆卡、身份歧义和删除；
- 相关字段变化导致失效，不相关字段不误失效；
- Sudachi 形态证据完整传入 Dify；
- Dify 合法、非法、超时、失败和安全重试；
- 答案在目标高亮之前唯一定位；
- 不连续高亮、多个 group、重叠和跨行；
- UTF-16、emoji、扩展汉字和代理对边界；
- 选项去重、正确答案关系和多个可能正确选项；
- 原句精确重建；
- 幂等生成和重启恢复；
- 草稿、版本、审核、发布、重新发布、归档、恢复和删除备份；
- 学习 API 只返回当前合法发布快照；
- 现有知识卡片、资料处理、Reading、高亮和学习 API 回归。

自动测试完成后，使用动词、名词、い形容词、な形容词和复合小句／固定表达各至少一题进行真实语言验收，并明确记录技术校验与人工内容验收的区别。

## 17. 文档与交付

新增并维护：

- Connection Exercise Schema 与合法／非法样例；
- 审核发布合同；
- 学习 API 合同；
- 工作域 handoff；
- Dify DSL、提示词、样例和部署说明；
- 数据库迁移和回滚说明；
- 后台操作说明；
- 真实样本验证记录。

同步更新后台 README、整合状态、分支提示词和项目总交接。项目总交接只追加跨模块摘要和文档链接，详细过程写入本工作域 handoff。

功能分支完成后状态只能是 `ready_for_integration`，不得自行合并到 `main` 或标记 `integrated`。

## 18. 明确不做

- 不重新读取 PDF、XMind 或 MinerU 产物；
- 不修改原始资料提取规则；
- 不重写 Reading 或高亮算法；
- 不修改 Grammar Card Schema 1.2；
- 不让 Dify 写 SQLite 或决定权威偏移；
- 不绕过人工审核自动发布；
- 不提交真实密钥；
- 不实现正式学习端答题 UI、学习记录、积分、错题本或间隔重复；
- 不自行合并到 `main`。

## 19. 验收标准

完成时必须能够证明：

1. 合格 usage 可独立加入、跳过、恢复和批量生成；
2. Dify 与本地最终化边界清晰，原始候选可追溯；
3. 所有正式答案范围是本地验证的 UTF-16 半开区间；
4. 草稿、审核与发布快照相互隔离；
5. 来源相关变化会精确撤出过期练习；
6. 学习 API 不泄露后台数据且不返回失效内容；
7. 数据库迁移可升级和回滚；
8. 自动回归全部通过；
9. 五类真实日语样本有人工验收记录；
10. 分支以 `ready_for_integration` 和完整整合说明交付。
