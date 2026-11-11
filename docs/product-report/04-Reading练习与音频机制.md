# Reading、高亮、接续练习与音频机制

核查日期：2026-11-11。依据是 `D:/02日语/おめでどう` 当前工作树，包含大量既有未提交改动；不能把本文等同于某个 Git 提交或正在运行服务的验收结果。本次只新增本报告，没有编辑业务代码、配置、正式数据库，没有生成或发布正式内容。搜索了项目及上级目录，未发现适用的 `AGENTS.md`。

本文中的路径均相对该项目根目录，行号对应本次核查时的文件。先以当前代码判断实际行为，再用合同与交接说明解释沿革；旧设计中未落地或已被替代的内容单独列出。

## 1. 四条能力怎样协作

| 能力 | 输入 | 实际执行者 | 输出与边界 |
| --- | --- | --- | --- |
| 标题 Reading | Dify 给出的标题核心读音，缺失时使用清理后的 `grammar` | 本地 Python Reading 模块；有汉字时调用本地 Sudachi | `content.reading`，仍需人工确认读音 |
| 例句 Reading | `example.ja` | 本地 Python + Sudachi | `example.reading`，当前卡片合同允许选填 |
| 语法高亮 | Dify 标注的原文 `grammar_matches[].surfaces` | 本地字符串定位与 UTF-16 校验 | `example.highlights`；Dify 不决定权威坐标 |
| 接续选择题 | 已准备/发布的 usage、接续、例句、高亮和本地形态证据 | 本地 Sudachi → 独立接续 Dify → 本地最终化 | 独立练习版本、审核记录与发布快照，不塞进卡片内容 |
| 预制音频 | 标题 Reading；例句日文原文；必要时人工音频文本覆盖 | 本地 AivisSpeech HTTP 引擎 + FFmpeg + 后台队列 | WAV 制作源、MP3 发布文件、资产与任务记录；前端只播放 URL |

统一入口会先合并卡片，再补高亮、补 Reading，最后输出 Schema 1.2。普通 PDF、扫描 PDF、XMind 的下游共享这个最终化边界；不是在浏览器或 Dify 内运行 Sudachi。依据：`src/omedetou_cards/finalize.py:30`、`:52`、`:58`、`:75`；`src/omedetou_admin/processing_pipeline.py:111`、`:135`。

## 2. Reading：当前 Dify 与 Sudachi 的分工

### 2.1 标题字段与显示文本不同

`content.grammar` 保留正式语法标题；`content.reading` 用于读音显示，并作为默认标题音频来源。2026-11-10 的提取规则已经要求 Dify 产出标题核心读音，排除明确的词性接续说明和用途注释，无法确定时给 `null` 并标注复核。候选合同接受该字段，本地 enrichment 优先采用非空的提供值，再作保守净化和 Reading 处理；没有提供值才从标题生成。

这不是“完全跳过本地处理”：提供的值如仍含汉字，仍会经过本地 Sudachi；纯假名通常走原样返回的快速路径。人工已经修正的核心假名尽量保留。依据：`prompts/grammar-title-reading-v1.md:1`；`src/omedetou_cards/candidate.py:185`；`src/omedetou_cards/reading.py:117`、`:131`、`:155`。最近交接为 `docs/backend/handoffs/dify-title-reading-2026-11-10.md:3`。

例如 `名词+によって` 的读音核心是 `によって`；明确的 `（惯用句）` 等注释会清理，未知注释或真实语法组合不会一概删除。标题的假名可选音会展开，结构符号在 Reading 层尽量保留；真正面向 TTS 的停顿化在音频适配层完成。原始标题、ID 不因读音清理被改写。

### 2.2 Sudachi 在本地做什么

`_get_tokenizer()` 在 Python 进程内延迟加载 `sudachipy.dictionary.Dictionary().tokenizer()` 并缓存。依赖为 SudachiPy 与 `sudachidict_core`；本报告没有读取模型服务或向 Dify 请求分词。无汉字文本不调用 tokenizer；有汉字时按词典读音转平假名，保留原有假名、片假名与标点。混合汉字/片假名无法可靠对齐时保留原片段并出问题，而非强行改写。依据：`src/omedetou_cards/reading.py:35`、`:57`、`:77`；`pyproject.toml:24`。

空读音、可疑 OCR 控制符、异常拉丁文字、有限的古典表达/多音字规则、未登录汉字、残留汉字和结构符号变化会产生问题。它是候选生成与保守提示机制，不能保证上下文发音、专名、重音完全正确。

### 2.3 必填条件与人工复核

当前标题 Reading 仍须非空。例句 Reading 可以省略、为 `null` 或空字符串；类型不合法仍拒绝，没有日文例句时不能留下孤立的非空读音。例句音频默认读 `ja`，所以缺少例句 Reading 不再阻止卡片审核、发布或学习投影。依据：`schemas/grammar-card-v1.2.schema.json:98`、`:195`；`src/omedetou_admin/card_service.py:71`。

例句的部分生成读音警告已经改为参考提示：多音字、未登录、残留汉字、结构、空读音、古典、异常拉丁文字等，且消息必须明确限定“用法 N 日文例句”。标题读音问题、可疑 OCR、高亮及其他内容问题不因此放宽。旧数据库中对应 `blocking=true` 的警告通过共享策略动态降为参考，不要求改写历史问题记录。依据：`src/omedetou_cards/reading.py:182`；`src/omedetou_admin/review_policy.py:6`；`src/omedetou_cards/finalize.py:59`；交接 `docs/backend/handoffs/example-reading-advisories-2026-11-09.md:3`。

管理员保存修改会写入完整 `draft_payload`，递增版本并追加 `CardVersion`；已有 `published_payload` 不会在保存草稿时被覆盖。单独“审核完成”只确认卡片、冻结旧学习快照并关闭自动整体发布，不会顺带生成接续或音频。后续生成、发布是另外的动作。依据：`src/omedetou_admin/card_service.py:227`、`:435`；`docs/backend/handoffs/card-review-only-title-reading-2026-11-09.md:3`。Reading 生成成功或字段校验通过，都不能替代人工语言核验。

## 3. 高亮：模型交片段，本地决定坐标

Dify 候选用 `grammar_matches: [{"surfaces": ["しか", "ない"]}]` 表达一次语法出现；同一组可包含不连续片段。模型不得提交 `start/end/group` 权威坐标。本地枚举例句中片段的出现位置，要求按原文顺序、组内同一行、不重叠，且组合必须唯一；缺片段、顺序不对、跨行或多种合法定位会进入复核。依据：`src/omedetou_cards/candidate.py:230`；`src/omedetou_cards/highlights.py:49`、`:72`、`:113`。

正式高亮包括 `kind: "grammar"`、连续的 `group`、`start`、`end`、`surface`。坐标采用 **UTF-16 code unit 半开区间 `[start,end)`**，与浏览器字符串索引一致；Python 内部字符索引必须转换。表情及补充汉字通常占两个 UTF-16 单位，不能直接用 Python `len()` 当坐标。校验会拒绝切断代理对、越界、surface 与原文切片不同、倒序/重叠、group 不连续或同组跨行。依据：`src/omedetou_cards/highlights.py:23`、`:118`、`:144`。

后台既可输入数字范围，也可直接输入例句中的原文片段。唯一匹配时自动算坐标；多处出现必须结合指定起点，不能猜测；修改例句后会重新定位。这个便利输入仍受上述完整校验约束。依据：`docs/backend/handoffs/highlight-manual-input-2026-11-09.md:3`；隔离验证包含 `frontend/tests/highlight-input.test.js`。

高亮是“指定本题语法实际出现在哪里”，不是万能语法识别器。下游接续判断依赖该人工可校正的锚点，不能把任意字符串匹配称为完成了日语句法分析。

## 4. 接续练习生产线

### 4.1 什么 usage 可以成为来源

资格检查要求存在卡片发布快照、非空 `connection`、非空 `example.ja`、有效且非空的语法高亮。仓库再检查最新 `publish` 版本；生成任务也要求卡片处于 `PUBLISHED` 且候选绑定当前发布版本。仅有草稿或缺例句的总结卡不会凭空生成接续题。生成范围还受 `learning_modes` 中是否启用接续控制。依据：`src/omedetou_exercises/eligibility.py:17`；`src/omedetou_admin/connection_repository.py:12`、`:17`、`:105`。

当前资格函数没有以动词、名词、い形容词、な形容词、固定表达或小句建立允许列表。它可收录这些类别，但“符合字段资格”不等于“每个类别都能稳定生成自然且唯一的题目”。五类样本记录是 2026-10-07 的本地样本与人工复核，不能当成所有语言现象的覆盖证明；固定表达若无法在高亮之前找到可挖空成分仍会失败。依据：`docs/connection-exercise-sample-validation.md:3`；`src/omedetou_exercises/validation.py:118`。

### 4.2 正确项和三个干扰项怎样来

1. 本地 Sudachi 对完整例句分析，提供 surface、原形、规范形、词性层级、活用类型/形式、读音、OOV 与内部字符位置。
2. 独立的接续 Dify 工作流读取语法、接续、已发布原例句、高亮及上述形态证据，提出目标 group、原句真实答案片段、四个选项、词性/形式分析、解释、读音/翻译/意思和复核问题。已有读音、翻译、意思优先复用，缺失才补。
3. 本地重新定位答案，生成题干前后片段、UTF-16 答案坐标、稳定 option ID 和 `correct_option_id`，执行 Schema 及结构校验。Dify 原始响应保留在生成记录，不能直接成为已发布题目。

依据：`src/omedetou_exercises/morphology.py:35`、`:71`；`src/omedetou_admin/connection_jobs.py:163`、`:204`；`src/omedetou_admin/connection_dify_client.py:28`；`prompts/connection-exercise-generation-v1.md:3`；`src/omedetou_exercises/validation.py:101`。

正确项源于原句中的 `answer_surface`，不是由 Sudachi凭空“造题”；三个干扰项主要由 Dify 生成。程序检查四项非空、NFC/空白规范化后不重复，正确文本恰好出现一次，保存原始完整文本并按命中的 ID 判断正确。它不会穷举语义，无法自动证明另外三项在所有解读下均不成立。提示词要求遇到多解、干扰项也可能正确或无法凑出三个合理干扰项时标记复核；最终自然度、教学解释与唯一答案仍是人工审核重点。

题目读音、中文翻译、语法意思三项在练习最终化中仍要求非空：卡片例句 Reading 可选，不等于练习 `question.reading` 可选；来源缺少时需由接续候选补齐。依据：`src/omedetou_exercises/candidate.py:19`；`src/omedetou_exercises/validation.py:142`、`:167`。

### 4.3 答案边界及完整高亮兼容

一般答案必须在目标高亮之前、与目标同一行且能唯一定位；不得与语法高亮重叠，挖空前后片段加答案必须精确重建原句。重叠边界只有一个受限兼容：标题明确带词性说明和 `+ / ＋`，且高亮包含接续成分时，代码以语法核心的前两个字符在高亮中寻找唯一前缀；仅当答案恰好等于核心之前的完整成分，才把接续题高亮投影到核心。例如 `名词+によって` 中原高亮 `人によって` 可以挖 `人`、保留 `によって`。知识卡片原文和原高亮不被修改。

这是有限启发式兼容，不是对任意标题、核心内部挖空或任意重叠开放。依据：`src/omedetou_exercises/validation.py:75`、`:82`、`:121`；`docs/backend/handoffs/connection-highlight-boundary-2026-11-09.md:5`。

### 4.4 审核、发布、失败恢复

普通生成成功进入 `needs_review`，编辑、审核通过、发布各追加练习版本；`approved` 和 `published` 区别明确。修改操作携带 `expected_version`，冲突返回 409。发布建立独立快照和当前发布引用；归档撤回当前发布，保留历史，恢复后仍需发布。现有接口另外提供删除动作，会解除候选与练习关联；不能照旧设计笼统承诺“任何已发布练习都绝不允许删除”。依据：`src/omedetou_admin/connection_service.py:27`、`:45`、`:62`、`:74`、`:113`、`:123`。

任务以候选输入指纹和工作流版本构造幂等键；重复请求通常复用任务，明确重生成另建任务。失败保留错误和最近安全阶段。重试会重新校验缓存原始候选，有效结果可不再次调用 Dify，无效 JSON 才重新请求。外部调用前提交本地事务，调用后及落库前重新检查来源，防止生成过程中源卡改变而保存旧结果。依据：`src/omedetou_admin/connection_jobs.py:111`、`:139`、`:189`、`:204`。

不能把“必须人工逐条通过”描述成所有当前路径的硬门槛：`automatic_card()` 覆盖私有教材、统一管理的语法以及显式自动流程导入；该路径可在本地阻断校验通过后自动审核并发布。形态不一致及 Dify issues 在最终化中被记为 **non-blocking**，而自动路径只拒绝 blocking 问题。因此模型的 `needs_review`/`suitability` 并非已实现的统一人工拦截开关；存在“有参考风险仍自动发布”的实际边界。普通人工路径应检查原句、答案、四选项、目标组、形态证据和解释。依据：`src/omedetou_admin/automatic_content.py:6`；`src/omedetou_exercises/validation.py:155`、`:180`；`src/omedetou_admin/connection_jobs.py:259`。这项核查只报告事实，没有调整策略。

### 4.5 源卡修改和学习端可见性

稳定 usage 身份来自 card ID 与语法/接续/日文例句/高亮四类规范化指纹；同内容调整索引可以保留身份。当前另计算 meaning、例句 Reading、中文翻译的语义上下文指纹。重新准备/发布时，四类内容变动会建立新的身份或让旧候选失效；语义上下文变动也会把现有题标 stale、撤回其当前发布并使活动任务失败。只写“改意思、读音、中文永不影响接续”已不符合当前代码。依据：`src/omedetou_exercises/fingerprints.py:38`、`:59`；`src/omedetou_admin/connection_repository.py:36`、`:51`、`:65`。

需要区分内部当前内容与学习端当前版本。纳入 `GrammarRelease` 管理后，学习接口优先使用冻结的 `live_snapshot` 中的卡片、练习和音频；草稿或新准备内容可以变化，而旧学习版继续使用，直到显式整体发布切换或收起。未纳入该管理的兼容路径才直接检查练习当前发布、归档/过期状态及来源指纹。不能对所有路径简单宣称“源卡一改，学习端旧题马上消失”。依据：`src/omedetou_admin/grammar_release.py:41`、`:51`、`:176`；`src/omedetou_admin/api/learning.py:210`。

学习数据保留稳定 option ID，前端可打乱四项而不改变正确答案身份；答题后重绘保持当轮顺序，不能把“第几个选项”当答案。依据：`frontend/data/connection-exercises.js`；`frontend/tests/connection-option-order.test.js`。

## 5. 音频：当前采用什么，怎样保存和更新

### 5.1 当前实现与历史选型

当前后台实例化的适配器是 `AivisSpeechEngine`，默认连接本机 `10101`。源码默认预设记录 AivisSpeech Engine 1.2.0、“にせ / Normal”、标题速度 0.9、例句 1.0、音高 0；后台声音列表还允许已批准的 fumifumi、TANAKA 风格，实际可选项取决于引擎当前安装模型。客户端通过 `/audio_query`、`/synthesis` 请求 WAV，再由本地 FFmpeg 转 MP3。依据：`src/omedetou_admin/app.py:151`；`src/omedetou_admin/config.py:19`；`src/omedetou_admin/audio_assets.py:20`；`src/omedetou_admin/api/audio.py:18`；`src/omedetou_admin/tts_engine.py:52`。

历史评估讨论过 AivisSpeech、Style-Bert-VITS2、VOICEVOX，以及设备 TTS 降级；这不表示当前存在三套可切换生成实现。最早设计倾向 AAC/M4A，当前落盘和交付是 MP3。当前播放器文件没有设备 Web Speech 合成实现，不能声称缺 MP3 就会自动调用手机声音。源码预设中的版本号也不证明本机此刻运行的引擎版本；本次没有连接真实引擎或试听。历史来源：`docs/tts/design.md:15`、`:38`；`docs/tts/model-evaluation.md:7`；当前文件保存见 `src/omedetou_admin/audio_storage.py:27`、`:63`。

### 5.2 标题与例句的输入必须分开

| 音频槽位 | 追踪原文 `source_text` | 实际默认合成文本 `adapted_text` |
| --- | --- | --- |
| `title` | `content.reading` | 借助原标题清除明确说明，再展开可选音、将结构符号转为停顿并清理重复停顿 |
| `example:{usage_index}` | `example.ja` | 日文原句；不会默认替换成 `example.reading` |

因此修改例句 Reading 或中文释义不会改变例句音频输入；修改日文原句会替换该例句槽位；修改标题 Reading 会改变标题输入。旧 Reading 中如有明确的 `めい词＋`、`（惯用く）`，标题适配可清除对应说明，但 `source_text` 与卡片内容仍用于追踪、不被适配层改写。管理员明确保存 `synthesis_text_override` 后，实际引擎优先使用覆盖文本。依据：`src/omedetou_admin/audio_assets.py:72`、`:90`；`src/omedetou_admin/audio_jobs.py:115`；`src/omedetou_admin/api/audio.py:351`。

### 5.3 保存、任务与失败

音频不是存进卡片 JSON 的二进制。数据库保存槽位、原文、适配文本、覆盖文本、输入指纹、声音配置、状态、文件相对路径、时长/大小/校验摘要等；文件保存在独立音频根目录下。文件名含输入指纹和资产 ID；存储层验证 WAV、有管理根目录边界，先写临时文件、成功后替换到制作源 WAV 和公开 MP3。

输入指纹包含 kind、原文、适配文本和全局预设。相同输入可复用资产；显式换声/覆盖/重生成建立新输入或新资产。任务串行处理，各项失败独立，连接或超时类错误按重试次数恢复，非法响应/转码失败不会伪装成功。任务可为 completed、partial、failed、cancelled；进程中断会留下可重试状态。生成前后都比较卡片来源及合成参数，拒绝中途变更。依据：`src/omedetou_admin/audio_assets.py:79`、`:119`；`src/omedetou_admin/audio_storage.py:41`、`:63`；`src/omedetou_admin/audio_jobs.py:28`、`:85`、`:163`、`:171`。

批量“提交成功”只代表服务端接收/排队，真实生成需看任务和各资产状态。当前界面已把旧材料解析错误折叠为独立记录，避免误以为本次补音频失败。依据：`docs/backend/handoffs/audio-batch-feedback-2026-11-11.md:7`。

### 5.4 人工试听、自动路径与卡片发布门槛

普通音频路径是 pending → queued/generating → generated（待试听）→ approved → published。可试听、驳回、改实际合成文本或整卡换声音重生成；整卡通过/发布先检查所有当前槽位，任一项不满足不会只发布一部分。已发布音频不能直接覆盖文本，版本冲突及生成中编辑会被拒绝。旧版在新版本可用前继续服务；过时文件可被清理，但统一学习快照仍引用的资产受 `audio_is_live()` 保护。当前没有可依赖的历史音频回滚产品入口。依据：`src/omedetou_admin/api/audio.py:153`、`:199`、`:215`、`:351`；`src/omedetou_admin/audio_assets.py:35`、`:52`。

自动流程可发布未被人工接管的默认音频；修改声音、设置覆盖文本或特定版本状态会阻止自动调度/替换，要求管理员接手。`private_audio.py` 文件名及旧注释称“私有”，当前是否自动还由 `automatic_card()` 决定，并不严格限定私有教材。统一 release gate 还可在管理员整体发布时把就绪的 generated/approved 音频纳入正式快照，因此“所有已发布声音均逐条人工听过”不是当前代码能证明的事实。依据：`src/omedetou_admin/private_audio.py:46`、`:75`；`src/omedetou_admin/automatic_content.py:6`；`src/omedetou_admin/grammar_release.py:149`、`:176`。

当前开放“知识卡片”学习类型时，标题音频必需，有日文例句的 usage 也必须有例句音频；无例句资料不强制编造例句。含义或接续可独立选择。整体发布检查所需音频状态、路径，带 storage 的发布路径还验证文件实际存在。补音频动作会先校验并准备当前已保存卡片，冻结旧学习快照，只排未完成音频，不顺带运行语法 Dify 或接续；字段错误、材料拒绝、归属/版本冲突仍阻止。依据：`src/omedetou_admin/learning_modes.py`；`src/omedetou_admin/grammar_workflow.py:242`、`:285`；`src/omedetou_admin/grammar_release.py:149`；`docs/backend/handoffs/card-audio-required-2026-11-10.md:9`。

启动时的同步会尽量保留旧槽位及原存储策略，新标题清洗/Dify 规则不会自动改写所有旧卡片或批量重生成音频。显式补齐可以复用原文/适配文本一致的已成功资产，保留人工选声与覆盖；真实来源改变才准备新输入。

### 5.5 学习端播放器

学习页面消费标题和例句的发布 URL，生成方法、模型与本机路径不会交给播放器。媒体接口同时检查用户访问与已释放的音频可见性，不能只凭 URL 获取任意未发布文件。统一学习快照引用的旧音频在更新中仍可播放。依据：`src/omedetou_admin/api/audio.py:422`、`:451`；`src/omedetou_admin/grammar_release.py:62`。

`createAudioPlayer` 同时只播放一段：点别处先停旧段，重复点当前段停止；结束、error 或 play Promise 拒绝均恢复状态；递增 token 防止旧回调污染新播放。切卡、切 usage、换路由会停止，停止也取消待播队列。音量映射为 0–100%，总声音关闭或音量 0 时不启动。

当前已经支持自动播放：按标题/例句偏好筛选片段并依次排队，某些练习展示路径会强制开启标题自动播放，但仍服从总声音开关和音量。答题正确/错误与结束提示使用另外的本地 WAV。它们不属于 Dify/TTS 生成的语法音频。依据：`frontend/lib/audio-player.js:1`、`:23`、`:61`、`:73`；`frontend/app.js:190`、`:473`、`:876`。浏览器的自动播放限制、设备兼容与真实日语发音仍需实际设备验证。

## 6. 以「〜に違いない」走一遍（假设示例）

以下仅说明机制，**不是从当前数据库读出的卡片，不是本次真实 Dify/TTS 运行结果，也不代表已经通过语言或发音验收**。

假设资料包含标题 `〜に違いない`，接续为“动词普通形＋に違いない”，例句 `彼はもう帰ったに違いない。`，中文意思为“他一定已经回去了”。

1. 提取 Dify 给出标题核心 Reading `〜にちがいない`，例句匹配片段 `に違いない`。本地最终化定位高亮 `[7,12)`，`surface` 为 `に違いない`；纯 BMP 汉字假名例句此处字符位置恰好等于 UTF-16 单位数。
2. 本地为例句产生候选 Reading，例如 `かれはもうかえったにちがいない。`；管理员可修正。卡片保存后字段仍区分原标题、读音、日文原句、翻译与高亮。
3. 准备/发布当前卡片并启用接续后，本地形态分析提供 `帰った` 等证据。假设接续 Dify 提议答案 `帰った`、选项 `帰った / 帰って / 帰り / 帰れば`，并给出原形 `帰る`、past_plain 及解释。
4. 本地确认 `帰った` 在高亮之前唯一出现，答案范围 `[4,7)`，题干为 `彼はもう` + 空白 + `に違いない。`；正确项由稳定 ID 指向，前端打乱后仍正确。自然度、三个干扰项是否均不成立和解释准确性仍需审核。
5. 默认标题音频以 Reading 为源，TTS 适配去掉前导结构符号后读 `にちがいない`；例句音频读 `彼はもう帰ったに違いない。` 原文，不能因为例句 Reading 是假名就默认改用假名合成。
6. 例句日文更正会准备新例句音频、使接续来源重核；只改例句 Reading 不换默认例句音频，但会影响接续语义上下文。统一管理下旧学习版仍保持到管理员正式切换整条发布快照。

该例的坐标依据本文所列 UTF-16 算法手工说明；本次未把示例写入业务系统。

## 7. 新旧说明冲突、限制与未核验事项

| 旧说明或容易误读的表述 | 当前应采用的结论 |
| --- | --- |
| 10-04 Reading 设计/交接：Dify 不生成 Reading；例句 Reading 必填；新结果为 1.1 | 11-10 标题核心读音优先从 Dify 来，本地兜底；11-09 例句 Reading 选填；当前 finalize 输出 1.2 |
| 接续早期设计：只改 meaning、中文、Reading 不失效 | 当前语义上下文指纹覆盖三者；重新准备/发布时可使题与任务失效 |
| 旧合同：来源一变旧练习立即不显示 | 未管理兼容路径有指纹排除；统一管理路径冻结并优先返回旧 live_snapshot，切换发布后才更新 |
| 旧设计：知识卡片绝不等待练习或音频 | 学习类型可独立选；开放卡片当前要求标题和已有例句的音频；选择完整接续时发布也等待该环节就绪 |
| 接续与音频一定逐条人工审核 | 普通人工流程具备审核；自动流程与统一发布存在自动通过路径；不能据状态证明逐条人工确认 |
| 所有形态冲突都会阻止自动发布 | 当前 compare_analysis 是有限检查，输出在 finalization 中降为 non-blocking；需单独评估人工复核政策 |
| 音频历史版本始终可回滚；或替换时必定删除所有旧文件 | 当前旧文件可清理、无普通回滚入口；live_snapshot 引用的旧资产有保护，不能一概承诺保留或删除 |
| 最早 TTS 设计：不自动播放、设备 TTS 降级、AAC/M4A 优先 | 当前播放器已支持自动播放队列，当前文件是 MP3；未发现当前播放器自动设备 TTS 降级实现 |
| `private_audio.py` 注释只适用于私有教材 | 当前自动范围由 automatic_card 决定，还包括统一管理及显式自动导入 |

历史合同和设计用于理解原因，不能覆盖较新的代码：主要对照了 `docs/backend/contracts/connection-exercise-{data,review-publish,learning-api}.md`、Reading/接续/音频交接、`docs/tts/design.md` 与 `model-evaluation.md`、接续三份操作/部署/样本指南，以及 `docs/superpowers/specs/2026-10-04-grammar-and-example-reading-design.md`、`2026-10-07-connection-exercise-backend-design.md`、`2026-10-07-audio-management-design.md` 和同主题 plans/本地开源 TTS 计划。

本次没有复验真实 Dify 已部署版本、当前运行服务加载的未提交代码、真实引擎健康与已装声音、正式音频文件完整率、日语逐卡发音质量、手机 Safari 播放/自动播放或真实材料端到端发布。文档中既有成功数量和部署记录只作为历史证据，没有冒充本次验收。接续候选的语言正确性、自动审核策略及有限词法检查覆盖，是当前最值得继续人工确认的边界。

## 8. 本次隔离验证

Python 检查范围：Reading、高亮、`tests/exercises` 全目录、接续任务/服务、音频资产/任务/Reading 策略、自动音频管线与 Aivis 客户端。先阅读了 `tests/admin/conftest.py:9`，确认每项基于 `tmp_path/admin-runtime` 建 SQLite；测试进程删除继承的 `OMEDETOU_*` 环境变量，避免正式数据库/目录配置覆盖，并使用项目外独立临时目录。音频测试使用 FakeEngine/替代转码器，Dify 使用 FakeDify，HTTP 引擎合同使用 MockTransport；另在进程内阻止真实 socket 连接。

- 首轮：`110 passed, 2 failed`。两个失败均是隔离拦截过严，误拦 Windows asyncio 创建内部 socketpair，发生于 TestClient 初始化，尚未运行业务请求。
- 修正验证器，仅允许标准库 `_fallback_socketpair` 内部连接后，针对该两项复测：`2 passed, 5 deselected`。没有改业务或测试文件。因没有在最终拦截器下一次性重跑全组，准确表述为“110 项首次通过，另 2 项修正隔离器后复测通过”，不是声称一条全量命令 112 项全绿。
- Node：`audio-player`、`connection-option-order`、`connection-groups`、`highlight-input` 四个专项，`27 passed, 0 failed`。

具体测试参数如下；Python 的 `pytest.main()` 由 `.venv-admin/Scripts/python.exe -` 的临时进程运行，前置删除继承配置并安装上述 socket 拦截器，不是直接在正式环境执行无隔离命令。没有把该验证器写入业务仓库。

```text
首轮 pytest.main 参数：
-q -p no:cacheprovider
--basetemp=D:/02日语/reading-report-verify-20261111
tests/cards/test_reading.py
tests/cards/test_highlights.py
tests/exercises
tests/admin/test_connection_jobs.py
tests/admin/test_connection_service.py
tests/admin/test_audio_assets.py
tests/admin/test_audio_jobs.py
tests/admin/test_audio_reading_policy.py
tests/admin/test_private_audio_pipeline.py
tests/admin/test_tts_engine.py

仅两项复测的 pytest.main 参数：
-q -p no:cacheprovider
--basetemp=D:/02日语/reading-report-verify-20261111-b
tests/admin/test_private_audio_pipeline.py -k upload_to_private_ready

Node（项目根目录）：
node --test frontend/tests/audio-player.test.js frontend/tests/connection-option-order.test.js frontend/tests/connection-groups.test.js frontend/tests/highlight-input.test.js
```

`tests/exercises` 当时包含 `test_candidate.py`、`test_eligibility.py`、`test_morphology.py`、`test_schema.py`、`test_validation.py`；首轮两个失败和复测两个通过是同一个 `test_upload_to_private_ready_runs_grammar_connections_and_default_audio` 的 public=False/True 参数。

这些结果证明合成样本下的代码合同和部分状态流转，不证明真实模型、语言判断、音频听感或正式数据库运行状态。本报告不修改、不提交任何已有工作树变更。运行入口、只读服务探测、综合验证及尚未完成的外部验收统一参见[运行操作与当前边界](05-运行操作与当前边界.md)；即使 `/version` 或 Dify 应用页返回成功，也不能代替真实生成验收。

## 9. 关键代码定位索引

下列链接便于从报告跳转文件，精确位置使用后面的行号；行号以本次未提交工作树为准。

| 证据 | 路径与行号 |
| --- | --- |
| 本地 Sudachi、Reading 生成和标题优先级 | [reading.py](../../src/omedetou_cards/reading.py) `:35`、`:57`、`:131`、`:155` |
| 候选禁止权威偏移；统一最终化 | [candidate.py](../../src/omedetou_cards/candidate.py) `:230`；[finalize.py](../../src/omedetou_cards/finalize.py) `:52`、`:58` |
| UTF-16 高亮定位与校验 | [highlights.py](../../src/omedetou_cards/highlights.py) `:23`、`:72`、`:144` |
| 资格、形态证据与来源指纹 | [eligibility.py](../../src/omedetou_exercises/eligibility.py) `:17`；[morphology.py](../../src/omedetou_exercises/morphology.py) `:35`、`:71`；[fingerprints.py](../../src/omedetou_exercises/fingerprints.py) `:38`、`:59` |
| 接续本地答案重建与非阻断提示 | [validation.py](../../src/omedetou_exercises/validation.py) `:101`、`:142`、`:155` |
| 独立接续 Dify 调用、任务恢复、自动审核 | [connection_dify_client.py](../../src/omedetou_admin/connection_dify_client.py) `:28`；[connection_jobs.py](../../src/omedetou_admin/connection_jobs.py) `:111`、`:192`、`:259` |
| 接续身份失效和人工版本发布 | [connection_repository.py](../../src/omedetou_admin/connection_repository.py) `:36`、`:65`；[connection_service.py](../../src/omedetou_admin/connection_service.py) `:45`、`:74` |
| 冻结学习版本与统一发布门槛 | [grammar_release.py](../../src/omedetou_admin/grammar_release.py) `:41`、`:51`、`:115`、`:176`；[learning.py](../../src/omedetou_admin/api/learning.py) `:210` |
| 音频源文本与输入指纹 | [audio_assets.py](../../src/omedetou_admin/audio_assets.py) `:72`、`:79`、`:90` |
| Aivis 调用、任务、文件保存 | [tts_engine.py](../../src/omedetou_admin/tts_engine.py) `:52`；[audio_jobs.py](../../src/omedetou_admin/audio_jobs.py) `:85`；[audio_storage.py](../../src/omedetou_admin/audio_storage.py) `:63` |
| 自动音频保护与管理员覆盖 | [private_audio.py](../../src/omedetou_admin/private_audio.py) `:46`、`:75`；[audio.py](../../src/omedetou_admin/api/audio.py) `:351`、`:422` |
| 只补音频的准备边界与播放器 | [grammar_workflow.py](../../src/omedetou_admin/grammar_workflow.py) `:285`；[audio-player.js](../../frontend/lib/audio-player.js) `:1`、`:61` |
