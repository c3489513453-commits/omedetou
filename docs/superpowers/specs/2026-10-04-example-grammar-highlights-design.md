# 例句语法高亮设计

## 目标

为每条日文例句保存经过后台确定和审核的语法高亮范围。Dify 只报告例句中实际出现的语法片段，后台负责定位、校验、生成正式范围并在不可信时阻断发布。移动端不得根据语法标题猜测，只消费正式发布范围并将其渲染为粉红色和下划线。

本功能贯穿候选生成、最终化、后台草稿和版本、人工审核、发布快照与学习端 API。它不改变移动端视觉样式，也不在本分支实现移动端渲染。

## 当前基线

- 分支：`feat/example-grammar-highlights`
- 工作树：`D:\02日语\おめでどう\.worktrees\example-grammar-highlights`
- 基线：本地 `main@c5a8870bb2d373b47644bc410123df163ebfd501`
- 仓库没有配置 Git 远端，因此“最新 main”指创建分支时的本地 `main`。
- 基线验证：Python `169 passed, 12 subtests passed`；后台前端 Node `23 passed`。
- 当前正式合同为 Grammar Card Schema 1.1。
- `docs/backend/contracts/learning-api.md` 尚未提交到当前正式 `main`，本功能需要新增。
- 移动端 `docs/frontend/features/card-learning.md` 目前只存在于 `feat/mobile-grammar-card` 的未提交内容中。该文档已用于核对需求，但本分支不复制移动端代码或把未提交文件当成正式合同。

## 版本决定

正式 Schema 升级为 1.2。

`example.highlights` 是正式发布数据、学习端响应和未来 iOS 客户端共同依赖的新字段。它不应在仍声明 1.1 的情况下被偷偷加入。仓库保留 1.0 和 1.1 Schema 用于旧数据识别、兼容导入和历史比对；新处理链路、重新发布和学习端当前响应使用 1.2。

处理任务版本同步从 `1.1-reading-v1` 升级为 `1.2-highlights-v1`，避免相同资料和参数复用不含高亮的成功任务或产物。

## 两阶段数据合同

### Dify 候选结构

Dify 在每个 `usage.example` 中增加 `grammar_matches`：

```json
{
  "ja": "これしか方法がないし、今しか時間がない。",
  "zh": "只有这个办法，而且只有现在有时间。",
  "grammar_matches": [
    {"surfaces": ["しか", "ない"]},
    {"surfaces": ["しか", "ない"]}
  ]
}
```

候选规则：

- Dify 不输出 `start`、`end`、`group` 或正式 `highlights`。
- 每个 `grammar_matches` 项表示一次实际语法匹配。
- `surfaces` 按该次匹配在例句正文中的出现顺序排列。
- 不连续语法使用多个 surface，例如 `～しか～ない`。
- 同一语法实际出现两次时输出两个 match，不能只输出一次并让后台推测数量。
- surface 必须逐字取自 `example.ja`，不得改成词典形、语法标题或解释文字。
- 连续语法也使用一个 surface，例如 `{"surfaces":["ようになりました"]}`。
- `ja` 为 `null` 时，`grammar_matches` 必须为空数组。
- 模型无法确认实际片段时输出空数组，并把原因写入候选 `review.issues`、将状态设为 `needs_review`。

候选字段只存在于 Dify 到本地最终化之间。它不会直接进入正式 Schema、数据库正式卡片或学习端响应。

### Schema 1.2 正式结构

Schema 1.2 的每个 `usage.example` 固定包含 `ja`、`reading`、`zh` 和 `highlights`：

```json
{
  "ja": "これしか方法がないし、今しか時間がない。",
  "reading": "これしかほうほうがないし、いましかじかんがない。",
  "zh": "只有这个办法，而且只有现在有时间。",
  "highlights": [
    {
      "kind": "grammar",
      "group": 0,
      "start": 2,
      "end": 4,
      "surface": "しか"
    },
    {
      "kind": "grammar",
      "group": 0,
      "start": 7,
      "end": 9,
      "surface": "ない"
    },
    {
      "kind": "grammar",
      "group": 1,
      "start": 12,
      "end": 14,
      "surface": "しか"
    },
    {
      "kind": "grammar",
      "group": 1,
      "start": 17,
      "end": 19,
      "surface": "ない"
    }
  ]
}
```

字段规则：

- `kind` 当前固定为 `grammar`，保留未来与其他标注类型共存的空间。
- `group` 是从 0 开始的非负整数。同一个 group 表示同一次语法匹配中的连续或不连续片段；重复出现使用不同 group。
- `start` 包含起点，`end` 不包含终点，即半开区间 `[start, end)`。
- `start < end`，所有范围必须位于 `ja` 内。
- `surface` 必须与按正式偏移切出的正文逐字相等。
- 同一 group 内的范围按正文顺序排列且不得重叠。
- 全部 highlights 按 `group`、组内正文顺序排列；不同 group 的实际范围也不得相互重叠。
- group 必须从 0 连续编号，避免删除或编辑后留下含义不清的洞。
- `ja` 为 `null` 时 `highlights` 必须为 `[]`。
- `ja` 非空时 Schema 允许暂存 `[]`，但后台审核完成和发布服务会把没有可信高亮视为阻断问题。

## UTF-16 偏移标准

正式偏移采用 UTF-16 code unit，而不是 Python Unicode code point、UTF-8 字节或用户感知字素簇。

选择原因：

- JavaScript 字符串索引和 `slice(start, end)` 原生使用 UTF-16 code unit。
- iOS 可以通过 `NSString` 和 `NSRange` 直接按 UTF-16 范围处理。
- JSON 中只保存整数，跨端不依赖运行时内部 Unicode 表示。

Python 定位时先使用自身字符串索引寻找精确 surface，再把前缀和片段编码为 UTF-16 little-endian 计算 code unit 数：

```text
utf16_offset(text, codepoint_index)
= len(text[:codepoint_index].encode("utf-16-le")) / 2
```

后台正式校验不只检查整数范围，还必须按 UTF-16 边界重新切片并验证：

```text
slice_utf16(example.ja, start, end) == surface
```

落在代理项中间的 start/end 必须判定为非法，不能截断或修复。测试必须包含：

- BMP 平面日文字符；
- CJK 扩展区罕见汉字；
- emoji；
- emoji 与变体选择符或组合字符相邻的情况。

高亮范围可以覆盖一个完整的多 code unit 字符，但不得把代理对切开。本合同不承诺偏移按“屏幕上看到的一个字形”计数。

## 后台定位算法

新增一个独立高亮领域模块，职责分为候选解析、唯一定位、UTF-16 转换和正式范围校验。Dify、后台服务和学习 API 不各自维护一套算法。

对每个 usage 独立处理：

1. 读取 `example.ja` 和有序 `grammar_matches`。
2. 对每个 match 的每个 surface，在原文中枚举全部精确出现位置，不做 NFC/NFKC、大小写、空白或活用转换。
3. 枚举该 match 内满足 surface 顺序且不重叠的组合。
4. 将所有 match 联合求解，要求 group 按原文中的首次出现顺序分配，组间不得重叠。
5. 如果全局只有一个合法分配方案，按 UTF-16 转换为正式 highlights。
6. 如果没有方案或存在多个方案，返回空 highlights 和结构化阻断问题，不采用“最左”“最近”或语法标题辅助猜测。
7. 删除候选 `grammar_matches`，只把正式 highlights 写入最终卡片。

全局唯一解而不是逐 surface 贪心非常重要。例如正文含三处 `しか`，模型只报告一次 `しか`，后台无法知道哪一处是目标；即使最左匹配能够运行，也必须进入人工复核。若模型报告两个完整 `しか…ない` match，且正文中恰好只有两个满足顺序和不重叠条件的组合，则可以确定两个 group。

多条例句由换行连接时，换行属于正文并计入 UTF-16 偏移。每个 match 的片段不得跨越两个逻辑例句行；后台按 `\r\n` 和 `\n` 识别行边界。Dify 必须为每行中的实际出现分别报告 match。这样可以避免把上一条例句的 `しか` 和下一条例句的 `ない` 错拼成同一次语法。

## 问题、人工复核与阻断

高亮问题保存为数据库 `ReviewIssue`，同时在候选卡的 `review.issues` 中保留可追踪说明。问题类型至少包括：

- `grammar_highlight_matches_missing`：有日文例句但没有候选 match；
- `grammar_highlight_surface_missing`：surface 不在正文中；
- `grammar_highlight_ambiguous`：存在多个合法定位方案；
- `grammar_highlight_order_invalid`：同组或组间顺序不合法；
- `grammar_highlight_overlap`：范围重叠；
- `grammar_highlight_range_invalid`：负数、空范围、越界、代理对断裂等；
- `grammar_highlight_surface_mismatch`：正式范围切片与 surface 不一致；
- `grammar_highlight_legacy_missing`：旧 Schema 卡片没有正式高亮字段；
- `grammar_highlight_untrusted_model_output`：候选结构、数量或类型不可信。

出现以上问题时：

- 卡片仍导入数据库，避免整批丢失；
- 不可信自动结果统一写为 `highlights: []`，不能保留部分猜测结果；
- 卡片状态进入“存在问题”；
- 审核完成和发布均被阻断；
- 管理员修改并保存后，后台重新验证，只自动解决已实际修复的高亮问题；其他模型警告不自动解决。

发布时不能只依赖 JSON Schema。发布服务必须执行语义校验，因为 JSON Schema 无法证明 `surface` 等于正文切片，也无法完整表达 UTF-16 边界、跨 group 重叠和可信高亮要求。

## 管理后台

每个 usage 编辑卡增加两个区域：

1. 高亮预览：按当前正式范围展示整条日文例句及各 group，错误范围显示明确警告而不是尝试渲染。
2. 高亮编辑器：每行编辑 `group`、`start`、`end`、`surface`，支持添加和删除片段。

管理员修改例句正文后，原范围不会被静默平移。保存请求包含新的正文和高亮；后台重新校验。如果范围不再匹配，保存草稿仍然成功，但产生阻断问题，要求管理员重新定位。

管理员确认范围时可使用后台根据当前正文提供的 UTF-16 计数结果，但最终保存内容仍必须经过服务器校验。首期不实现根据鼠标选区自动换算范围，以保持编辑器简单并减少浏览器选区差异。

## 数据库与版本历史

不需要增加数据库列或 Alembic 迁移。现有 JSON 字段天然保存完整 1.2 卡片：

- `Card.original_payload` 保存导入时已经最终化的高亮或旧数据原貌；
- `Card.draft_payload` 保存管理员编辑中的 highlights；
- `CardVersion.payload` 为每次导入、草稿、审核完成、发布和恢复保留当时的 highlights；
- `Card.published_payload` 保存学习端唯一可读取的正式高亮快照；
- 删除备份继续保存上述 payload 和版本。

需要修改服务层验证和测试，证明这些 JSON 路径都不会丢字段。数据库模型本身不新增字段。

## 发布与学习端 API

发布流程：

1. 检查所有未解决的数据库阻断问题；
2. 执行 reading 完整性检查；
3. 执行高亮语义校验；
4. 使用 Grammar Card Schema 1.2 校验完整包装；
5. 清空正式 payload 中已解决的候选问题，将卡片写入 `published_payload`；
6. 写入 `publish` 版本记录。

`GET /api/learning/cards` 返回 Schema 1.2 文档，只组合能够单独通过 1.2 Schema 和高亮语义校验的已发布 payload。学习端收到的 `example.highlights` 已经是最终合同，不需要读取 `grammar_matches`，也不得再次匹配语法标题。

正式学习 API 合同将在 `docs/backend/contracts/learning-api.md` 中新增，明确：

- 只返回已发布、未归档、通过当前正式校验的卡片；
- 多 usage 仍由移动端展示层展开；
- highlights 不随 usage 展开而改变；
- API 不返回候选 `grammar_matches`；
- 客户端按 UTF-16 半开区间切分例句；
- 遇到客户端不能验证的范围时应安全显示未高亮正文，不得崩溃或猜测。

## 旧数据兼容

采用严格兼容策略：

- 1.0 和 1.1 文档仍可导入后台。
- 导入后为每个 example 建立可编辑的 `highlights`：`ja: null` 对应空数组；有日文正文的旧卡也暂存空数组。
- 有日文正文但没有可信高亮的旧卡创建 `grammar_highlight_legacy_missing` 阻断问题。
- 不根据 `content.grammar`、variants 或 reading 自动回填旧数据。
- 管理员补齐范围、解决问题并重新发布后，卡片成为 1.2 正式数据。
- 旧 1.1 `published_payload` 保留在数据库及历史版本中，不原地改写，也不冒充 1.2 数据返回。
- 学习端 1.2 响应暂时排除尚未重新发布的旧卡。因此部署前应安排旧卡复核和重新发布窗口，避免学习端卡片数量突然下降。

这项兼容策略优先保证不展示错误高亮。若业务要求上线期间旧卡继续可见，应保留旧应用版本或在部署前先完成后台复核，不能由服务端把未知高亮伪装成正式空高亮。

## 测试范围

测试先行覆盖：

- 连续语法：`ようになりました`；
- 分离语法：`しか……ない`；
- 同一例句重复出现并生成不同 group；
- 相同文字多处出现但只有一处是目标语法，必须判定歧义；
- 活用或变形，Dify surface 与正文实际形式一致；
- 多条例句由 `\n` 或 `\r\n` 连接；
- BMP 日文、CJK 扩展汉字、emoji、组合字符的 UTF-16 偏移；
- surface 不存在；
- 无法唯一定位；
- 候选片段顺序错误；
- 候选或管理员范围重叠；
- surface 与正式范围不一致；
- Dify 候选 Schema、三条工作流提示词和修复提示词；
- 正式 Schema 1.2 合法和非法夹具；
- 管理后台展示、编辑、保存、版本恢复和问题重新计算；
- original/draft/version/published/deletion backup 全链路字段保留；
- 发布阻断和成功发布；
- 学习端只返回合法 1.2 payload；
- 1.0/1.1 旧卡导入、人工补齐和重新发布；
- 处理管线版本变化防止旧任务复用。

## 文档与交接

实施时更新：

- `docs/backend/contracts/card-data.md`
- `docs/backend/contracts/review-publish.md`
- 新增 `docs/backend/contracts/learning-api.md`
- `docs/backend/handoffs/dify-integration.md`
- 新增 `docs/backend/handoffs/example-grammar-highlights.md`
- `docs/backend/handoffs/card-review.md`
- `docs/backend/handoffs/learning-api.md`
- `docs/backend/integration-status.md`
- 在 `docs/project-complete-handoff-2026-09-29.md` 末尾追加阶段总结，不删除或重写历史。

移动端工作树后续需要接入 Schema 1.2、保留 highlights，并按 UTF-16 范围渲染现有粉红色和下划线视觉。本分支只记录依赖，不修改移动端视觉代码。

## 用户需要执行的步骤

### 实施前

1. 复核并确认本文，特别是 Schema 1.2、UTF-16 和严格旧数据策略。
2. 若不能接受上线后旧 1.1 卡暂时从学习 API 消失，应在实施前说明希望采用的发布窗口或旧客户端保留方式；不能通过自动猜测高亮解决。

### 后台功能完成后

1. 在后台测试环境重新处理至少一份普通 PDF、一份 XMind 和一份扫描 PDF，确认 Dify 实际输出 `grammar_matches`。
2. 在管理后台逐卡检查自动高亮，重点检查分离语法、活用、重复出现和多条例句。
3. 对阻断卡手工修改 group、UTF-16 start/end 和 surface，直到后台允许审核完成。
4. 先发布少量卡片，通过 `/api/learning/cards` 检查 Schema 1.2 和 highlights，再批量处理旧卡。
5. 在切换学习端前完成现有 1.1 已发布卡的高亮复核和重新发布，或安排旧版本服务继续供旧客户端使用。
6. 把该功能分支交给后台总控整合；不要直接合并到 `main`。

### 移动端接入时

1. 移动端分支升级消费合同到 1.2。
2. 保留后台返回的 group、start、end、surface，不重新匹配语法标题。
3. 使用 UTF-16 `NSRange`／等价方式切分例句并应用既有粉红色和下划线样式。
4. 对非法范围采用安全降级：显示完整未高亮正文并记录错误，不崩溃、不猜测。
5. 用后台提供的 CJK 扩展字符和 emoji 夹具做跨端一致性测试。

## 非目标与风险

本分支不修改移动端样式，不实现音频，不改变 reading 生成，不引入自动旧数据猜测，也不自行合并到 `main`。

主要风险：

- Dify 漏报实际出现次数会产生歧义或缺失问题，需要人工复核。
- UTF-16 对 Python 开发者不直观，必须集中使用公共转换和校验函数，禁止各层自行计算。
- 当前 14 张已发布测试卡如仍是 1.1，在严格切换后会被 1.2 API 排除，直到重新发布。
- 多条例句拼接需要保证 Dify 与后台对换行的原文保持完全一致。
- 管理员修改例句后必须同步重做高亮，否则发布会被阻断。
