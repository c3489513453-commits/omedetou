# 后台整合状态

2026-11-06 统一语法生产/整体发布：`ready_for_integration`。审核通过即可后台自动生成，公共教材统一核对发布，私有自动开放规则保留；学习端只读完整live快照，修订中保留旧版本。标题reading正确同步，例句仍按ja合成；未审核来源409、旧任务结果丢弃、分项修改待整体更新、批量整体下架均验证。迁移0018仅新增空发布表，本机8766已备份后更新，旧业务表和学习记录不变。完整Python722+40子测试，Node601；只读统计追加专项23通过。真实PDF5卡/5接续/10音频从上传到整体发布通过；标题修订只追加1次TTS，轮次不变。详见 [统一语法发布交接](handoffs/unified-grammar-release-2026-11-06.md)。未提交、未合并、未对外发布。

2026-11-06 逐语法流程工作台：`ready_for_integration`。教材管理内按语法展示卡片／接续／默认音频状态、具体错误、编辑返回和分阶段恢复；只补未完成项。含义、例句翻译及读音修改后更新对应接续，旧发布撤回，未变化音频复用；归档／删除／移除／输入阻塞边界已复核。完整 Python688 项、40 个子测试，Node593 项通过。真实隔离 PDF 5卡／5接续／10音频验收：单槽位重试仅1次真实TTS，含义修正仅1次接续Dify、0次重提取／额外音频，测试账号可继续学习；本机8766备份后更新，实际后台只读验收通过，40表摘要启用前后不变。无新迁移，无提交／合并／对外发布。详情见 [逐语法流程工作台交接](handoffs/grammar-workflow-workbench-2026-11-06.md)。

2026-11-05 教材目录、计划和私有定制接入：`ready_for_integration`，当前main工作树待用户验收，基础／HEAD仍db1fc0a，无提交／合并／发布。迁移0014_textbook_registry新增目录、选择、计划，解析任务关联教材及多选覆盖范围；私人卡片与接续校验后自动发布，仅本人可见；本机后台提供教材管理与三类内容范围链接。合同见[教材目录与私有上传](contracts/textbooks.md)。完整前端554通过；完整Python589通过、20子测试通过（197.46秒）；静态缓存与文档专项10通过。已备份并迁移本机实际数据库，后端8766、前端4173已更新；实际后台目录与管理页可用，38个前端模块实际请求均成功，学习目录未登录401。真实库只有蓝宝书N2／8个用法，简介已保存；原用户2／卡片25／综合记录1／任务15数量及综合state均未变化。已登录手机／Safari上传解析全链路待用户验收，不把测试库Dify模拟结果称为真实外部服务验收。

2026-11-03 辅助练习教材筛选已接入待验收：迁移0013扩展原练习会话范围，按当前用户／练习类型／教材／等级组合恢复，校验题目属于正式发布范围；旧单等级会话保留。前端卡片、含义、接续共用教材多等级筛选，不选等级时含无等级内容。完整Python575通过及20子测试，前端469通过。正式浏览器已验证整本8卡／8含义／5接续、N2均4，以及刷新保持范围。未提交、未合并、未发布。

2026-11-03 教材综合学习已接入待用户验收：新增独立的用户／教材轮次表（迁移 0012）及 `/api/learning/comprehensive/start`、`/answer`。含义→知识卡→接续、延迟错题、缺题保留分母、版本冲突和账号隔离已测试；清空／账号删除覆盖新记录。辅助练习会话和拼图奖励规则未改变。详见 `docs/frontend/features/comprehensive-learning.md`。当前工作区未提交、未合并、未发布。

2026-10-23 账号与个人中心：`integrated`。经用户授权，本地 `main` 已更新到整合提交 `7481ae91512d38ef9f8d9fe1f187ac708289aa9c`；该提交的完整回归为Python568项及20个子测试、前端438项通过，包含主线卡片编辑器与按账号隔离的拼图日统计。保留主工作区其他未提交修改。未部署、未运行真实数据库迁移、未启用生产邮件；真机和运营验收待办不变。下方该模块的准备整合记录为历史。

本文件是后台功能分支的唯一整合看板。状态只能使用以下值：

- `planned`：已确定职责，尚未开始；
- `in_progress`：正在实现；
- `ready_for_integration`：功能分支已验证，等待后台总控整合；
- `integrated`：后台总控已合并并完成整体验证；
- `blocked`：存在明确阻塞条件。

## 当前状态

2026-10-23 主线同步：`feat/personal-center` 从 `e18df89` 整合已提交的 `main@cff93c0107`，保留拼图历史／页面和卡片编辑器，同时将新增每日计数绑定当前有效账号。状态仍为 `ready_for_integration`；本次没有合回 `main`、部署或迁移真实数据库，也没有纳入主工作区未提交的接续练习界面修改。整合说明和最终验证见 [账号交接](handoffs/account-management.md)；下面各次验证为历史记录。

2026-10-23 最终审查修复：起点 `b7e8a82`，增加预览公开边界、凭证变更令牌撤销、设置顺序持久化和 `0010` 首次错答检查点。接口变更已同步账号/学习数据合同。最终验证见 [修复报告](../../.superpowers/sdd/2026-10-08-personal-center/final-fix-report.md)，下段保留 Task 12 历史验收。仍未合并、未部署，真机等缺口不变。

2026-10-23 账号里程碑：`feat/personal-center@2369c08` 的账号、学习归属、个人中心与设置消费者已完成跨模块自动验证；Task 12 交接/新增测试见本文件所在提交。状态为 `ready_for_integration`，**未合并、未部署**。完整 Python **556 passed、20 subtests passed**，前端 **401 passed**；18 项真实浏览器响应式检查覆盖 375/390/430px 六页面。独立 Cookie 会话替换、设置恢复、真实练习奖励、清空保留、注销撤销及禁用/恢复状态已记录；真机软键盘/非零安全区/实际读屏、管理原生确认弹窗仍未验证。仅开发邮件，不代表生产发信。详见 [账号与用户数据交接](handoffs/account-management.md)，其中列明命令、提交和本地证据路径。

| 工作项 | 状态 | 基线 | 分支 | 提交 | 依赖 | 验证 | 影响合同 |
| --- | --- | --- | --- | --- | --- | --- | --- |
| 后台协作文档体系 | integrated | `main@934ecb9` | `main` | `865518b` | 无 | 文档合同 4 项通过；完整 Python 25 项及 3 个子测试通过；格式检查通过 | 文档协作规则 |
| 后台总控 | integrated | `main@304b6e0` | `main` | `67dc4c6` | 后台协作文档体系 | Python 159 项及 6 个子测试通过；前端 Node 23 项通过；格式检查通过 | 全部后台合同 |
| 卡片审核 | integrated | `main@304b6e0` | `main` | `67dc4c6` | 后台总控 | 同上；Reading 展示、编辑、审核与发布阻断均纳入回归 | 卡片数据、审核发布 |
| 资料上传 | integrated | `feat/local-admin-backend@f333801` | `main` | `5fcca43`，经 `23be2b7`、`67dc4c6` 合入 | 后台总控；资料解析；Reading 审核 | 同上；XMind 多课次选择和资料来源管理纳入回归 | 处理任务、来源元数据；管理页派生 `documents` 响应 |
| 资料解析 | integrated | `feat/local-admin-backend@f333801` | `main` | `5fcca43`，经 `23be2b7`、`67dc4c6` 合入 | 资料上传；Dify 对接 | 同上；PDF 页数改由 pypdf 读取 | 处理任务、来源元数据 |
| Dify 对接 | integrated | `main@ce8f3d7` | `main` | `721f636`、`d96e127`（来源 `8a37a45`、`e54ef97`） | 资料解析；后台总控 | Python 192 项及 20 个子测试、Node 26 项；Dify #9；普通 PDF 任务 15 为 6 卡、0 问题／冲突 | 普通 PDF `candidate_json` 候选清理；公共 Schema／数据库／API 合同未修改 |
| Reading 审核 | integrated | `feat/grammar-reading@09354bc` | `main` | `a20ecdf`，经 `b4a96aa`、`67dc4c6` 合入 | Dify 对接；后台总控；卡片审核与学习端接口 | 同上；Schema 1.1 和 Sudachi reading 测试纳入完整回归 | 卡片数据、审核发布 |
| 学习端接口 | integrated | `main@304b6e0` | `main` | `67dc4c6` | 卡片审核、Reading 审核 | 同上；只向学习端返回已发布且 reading 完整的卡片 | 卡片数据、审核发布 |
| 例句语法高亮 | integrated | `main@c5a8870` | `main` | `3f4969b`（含审查测试修复 `7c74661`） | Dify 对接、卡片审核、学习端接口、移动端 | 完整回归通过；Dify 正式版 #8；普通 PDF 任务 11、XMind 任务 12、扫描 PDF 任务 13 均完成 Schema 1.2 真实导入 | 卡片数据、审核发布、学习 API |
| 接续练习生产线 | ready_for_integration | `main@c07215d` | `feat/connection-exercise-backend` | `6289f82..ca3ccfc` | 卡片审核、Dify 对接、学习端接口 | Python 253 项及 20 个子测试、Node 129 项；最终迁移与冒烟结果见交接 | 接续练习 Schema 1.0、审核发布、学习 API |
| 本地预制音频管理 | integrated | `main@f904b55` | `main` | `cedefd2`（来源 `9123b6d..2fd4e8d`） | 卡片发布、学习端接口、AivisSpeech、ffmpeg | 合并态 Python 314 项及 20 个子测试、Node 141 项；用户已验收；迁移与主后台冒烟见交接 | 新增音频资产内部表、整卡审核／发布、勾选批量生成、替换旧资产与可选学习 API 响应投影；Schema 1.2 不变 |
| 账号、用户数据与个人中心 | ready_for_integration | `main@6fe1c26` | `feat/personal-center` | 实现至 `2369c08`；本文件所在提交为 Task 12 交接 | 唯一 `learning_users` 身份；练习、学习日和拼图合同 | Python `556 passed`、20 subtests；前端401通过；浏览器证据和未验收项见账号交接 | 账号认证 API、用户学习数据、迁移依赖 |

## 账号与用户数据合同（2026-10-09）

- 状态：`ready_for_integration`；后续数据库和 API 工作以 `docs/backend/contracts/account-auth-api.md` 与 `docs/backend/contracts/user-learning-data.md` 为共享接口基线。
- 基线：`main@6fe1c26`；分支：`feat/personal-center`。
- 唯一身份：扩展现有 `learning_users`；`default-local-user` 是临时迁移输入，保留既有外键归属，不是第二个账号，也不补造登录凭证。
- 依赖顺序：协调身份与旧数据映射 → 固化账号和用户数据合同 → 升级数据库与认证 → 绑定练习、错题、学习日和拼图 → 实现账号 API → 前端接入 → 跨模块验收。
- 数据边界：错题分别以 `card_id + usage_index` 和正式 `exercise_id` 标识；清空普通学习数据保留账号、设置、已获拼图奖励和奖励日依据；注销等待 14 天，到期删除个人身份信息及账号学习数据，只保留匿名安全审计证据。
- 管理边界：采用实现计划定义的 loopback 本地管理路径 `GET /api/users...`、用户详情／禁用／恢复，以及 `GET /api/dev-mail...`；非 loopback 服务不得注册这些页面或路由。
- 验证：`.venv\Scripts\python.exe -m pytest tests/docs/test_account_contract_docs.py -q` 为 1 项通过；完整 Python 套件 `366 passed, 20 subtests passed`。RED 首次运行因两份合同文件尚不存在而按预期失败。
- 影响合同：新增 `account-auth-api.md`、`user-learning-data.md`；没有更改练习、学习日或拼图 API 实现。

## 例句语法高亮详细状态（2026-10-04）

- 状态：`ready_for_integration`，等待后台总控整合，不得由功能分支合并到 `main`。
- 基线与分支：`main@c5a8870`，`feat/example-grammar-highlights`。
- 正式合同：Schema 1.2；UTF-16 code unit 半开区间；任务版本 `1.2-highlights-v1`。

### 后台总控整合记录（2026-10-05）

- 分支审查完成并以 `3f4969b` 合入 `main`；合并前补交 `7c74661`，仅修正既有 MinerU PowerShell 测试遗漏必填 `ContentSha256` 的问题，没有重写高亮实现。
- 合并后验证：Python `190 passed, 20 subtests passed`；后台 Node `26 passed`；9 个 PowerShell 合同与 MinerU 安装测试通过；后台实测 `/api/health` 为 `ok`，学习接口返回 Schema 1.2。
- 当前运行数据库中的旧 1.1 发布快照不会冒充 1.2，学习接口实测为 0 张卡；必须人工补齐并重新发布。
- 外部验证已完成：恢复 Docker Desktop 4.93.0 后原 Dify 数据完整可用；正式应用 `39bb53ef-fd88-4b9a-ae9b-71b1cdcdb428` 已导入仓库 DSL 并发布 #8，End 节点继续输出 `candidate_json`。
- 三资料真实链路：普通 PDF 任务 11 为 6 卡、0 问题、`completed`；XMind 任务 12 导入 9 卡（8 正式、1 复核候选）、高亮问题 0、因 reading 问题 `waiting_review`；扫描 PDF 任务 13 导入 9 卡（6 正式、3 复核候选）、高亮问题 0、OCR/页码/reading 问题按规则 `waiting_review`。
- 数据库影响：不增加列或迁移，现有 original/draft/version/published JSON 全链路保存 highlights；旧原始快照不改写。
- Dify：仓库 DSL 和提示词要求 surfaces、禁止 offsets；线上 #8 及三资料实测确认后台负责转换为 UTF-16 半开区间。XMind 实测包含同组多范围的不连续高亮。
- 前端依赖：移动端升级到 1.2 后只渲染后台范围，不再匹配标题。

## 状态记录模板

```markdown
### <工作项名称>

- 状态：planned | in_progress | ready_for_integration | integrated | blocked
- 基线：<创建分支时的总控提交>
- 分支：<分支名称>
- 提交：<待整合提交或提交范围>
- 依赖：<依赖工作域或“无”>
- 验证：<真实执行的命令和结果>
- 影响合同：<修改的 docs/backend/contracts 文件或“无”>
- 整合说明：<冲突、迁移、运行方式或阻塞原因>
```

### 资料解析：普通 PDF 启动依赖修复

- 状态：`ready_for_integration`；仅表示资料解析修复已验证，尚未合并。
- 基线：`feat/local-admin-backend@f333801`。
- 分支：`feat/local-admin-backend`。
- 提交：未提交工作树修改。
- 依赖：资料上传提供原件；Dify 对接需要修复任务 3 的 `candidate_json` 输出。
- 验证：`.venv` 对应后台 Python 执行完整 `pytest -q` 为 94 项通过、另有 3 个子测试通过；`tests/parse-file-pages.ps1` 为 PASS；`git diff --check` 为 0。
- 影响合同：无。Envelope 仍为 1.1，页码、任务阶段、API 和数据库含义未改变。
- 整合说明：新增 `pypdf>=6,<7` 后必须更新运行环境并重启后台；只整合 `pyproject.toml`、`source_adapters.py`、`test_source_adapters.py` 中本修复差异，避免带入同工作树内其他未提交改动。

## Reading 审核详细状态（2026-10-04）

- 状态：`ready_for_integration`。
- 基线：`feat/local-admin-backend@f333801`。
- 分支：`feat/grammar-reading`。
- 提交：`09354bc`；另有 `processing_service.py` 和 `test_processing_api.py` 两处未提交工作树修改，用于任务指纹 `1.1-reading-v1`。
- 依赖：Dify 对接保持“不生成 reading”的边界；后台总控负责整合；卡片审核共同确认详情和发布操作；学习端接口共同确认 Schema 1.1 响应。
- 验证：Python `104 passed, 1 warning, 3 subtests passed`；后台前端 Node `22 passed, 0 failed`；`git diff --check` 退出码 0，仅有 Windows 换行提示。
- 真实资料：本分支未重新运行真实普通 PDF、XMind、扫描 PDF、Dify 或 MinerU；没有新增真实任务与产物，逐卡语言核验未完成。
- 影响合同：`docs/backend/contracts/card-data.md`、`docs/backend/contracts/review-publish.md` 已描述 Schema 1.1、草稿、版本历史和发布阻断，本次没有继续改变合同。
- 整合说明：总控应先固化 Reading 分支的两处未提交任务版本修改，再与 `feat/local-admin-backend` 的资料解析和页面改动解决同文件冲突；完成全套后台回归与真实上传到发布冒烟后，才可改为 `integrated`。

## Dify 对接详细状态（2026-10-04）

- 状态：`ready_for_integration`；仅表示 Dify 分支已完成本工作域验证，尚未被后台总控合并或整体验证。
- 基线：历史 `dify-local` 创建基线未在现有交接中留存，不能补写猜测值；本次修改起点为 `dify-local@f72501d`。
- 分支：`dify-local`。
- 提交：未提交工作树修改，当前 HEAD `f72501d`。本项应只纳入 `dify/grammar-card-extraction-v1.yml`、`prompts/grammar-card-candidate-v1.md`、`tests/workflow/test_dify_dsl.py`。
- 依赖：资料解析提供 Envelope 1.1；后台总控负责选择正式 Dify 应用、配置 `app-` 工作流密钥并完成合并验证。Dify 不生成 reading，不实现稳定 ID、扫描等级或教材页码逻辑。
- 验证：`tests/workflow` 为 `29 passed`、`3 subtests passed`；`tests/cards tests/workflow` 合并回归为 `86 passed`、`6 subtests passed`。真实 ordinary PDF 任务 3 使用“第三册第10课语法”Envelope 完成，得到 6 张正式卡、0 复核候选、0 问题、0 冲突；Dify 成功调用 11.879 秒、4,832 tokens。尚未完成人工逐卡语言核验。
- 影响合同：修复 Dify 工作流内部 `candidate_json` 输出路径，并收紧候选 `review.status` 为 `ready | needs_review`；没有修改 `docs/backend/contracts/processing-job.md` 或 `card-data.md`。
- 整合说明：后台当前实际调用应用 `39bb53ef-fd88-4b9a-ae9b-71b1cdcdb428`，发布版本 `#3`，密钥类型 `app-`。总控应确认 End 节点变量仍为 `candidate_json`，只合并本项三个文件，并避开同一工作树中属于资料解析/XMind/后台页面的其他未提交修改。Dify 工作室的同名重复应用必须在核对运行记录和密钥归属后再停用或删除。

### XMind 候选字段层级增量（2026-10-04 19:35）

- 状态：`ready_for_integration`。此前 Dify 实现已经 `67dc4c6` 合入 `main`；本状态只针对随后发现的 `source.extraction_method` 增量修复。
- 基线：后台已整合基线为 `main@944a821`；实际修改位于既有 `dify-local` 工作树，当前 HEAD `b4a96aa`。
- 分支与提交：`dify-local`，未提交工作树修改。
- 依赖：资料解析只提供 Envelope 1.1；后台总控需合入候选清理并重启主后台。没有修改 XMind 解析、reading、稳定 ID、扫描等级或教材页码。
- 验证：定向测试 13 项及 6 个子测试通过；`tests/cards tests/workflow` 为 89 项及 9 个子测试通过；`pytest tests -q` 为 157 项及 9 个子测试通过。裸 `pytest -q` 会误收集 `runtime/dify/` 上游源码并产生 118 个缺开发依赖的收集错误，不是项目测试命令。真实 XMind“综合2 1 第一课”任务 5 使用工作流版本 `#4` 成功输出 9 张候选卡，错误层级 `extraction_method` 为 0，运行 73.216 秒、25,640 tokens；尚未完成后台最终导入和逐卡人工语言核验。
- 影响合同：不修改公共合同。继续严格执行 `extraction_method` 仅属于 `review`；结果清理只移除 `review` 以外的重复非法同名字段，不放宽候选 Schema。
- 整合说明：本次文件为 `dify/grammar-card-extraction-v1.yml`、两份提示词、`src/omedetou_cards/candidate.py` 及两份对应测试。正式应用 ID `39bb53ef-fd88-4b9a-ae9b-71b1cdcdb428`，发布版本 `#4`，密钥类型 `app-`，End 变量 `candidate_json`。整合和主后台任务 5 重试完成前不得恢复为 `integrated`。

### 普通 PDF 空文本候选边界增量（2026-10-04 20:09）

- 状态：`ready_for_integration`；线上工作流已验证，候选清理代码尚未合入或重启主后台。
- 基线：后台已整合基线 `main@944a821`；实际修改位于 `dify-local@b4a96aa`。
- 分支与提交：`dify-local`，未提交工作树修改。
- 依赖：资料解析仅提供 Envelope 1.1；后台总控需合入、重启并重试任务 8。没有修改普通 PDF 解析、MinerU、上传、reading、稳定 ID、扫描等级或教材页码。
- 验证：测试先行的 5 个失败修复后，定向测试 17 项及 9 个子测试通过；正式 `pytest tests -q` 为 161 项及 12 个子测试通过。真实普通 PDF 任务 8 的原 Envelope 在工作流 `#5` 输出 9 张候选、0 个空 `source.display`、1 个空 `meaning`，该卡同时为唯一 `needs_review` 并带缺失 issue；运行 67.925 秒、22,066 tokens。离线候选检查为 0 错误，最终合同保留 8 张并将 1 张送审。尚未完成后台最终导入及人工逐卡语言核验。
- 影响合同：公共合同无变化。候选边界允许“有明确待审核状态和 issue 的空 meaning”，最终卡 Schema 仍要求非空字符串；空 `source.display` 仅通过共享来源规则清理。
- 整合说明：六个修改文件与上一增量相同。正式应用 ID `39bb53ef-fd88-4b9a-ae9b-71b1cdcdb428`，发布版本 `#5`，密钥类型 `app-`，End 变量 `candidate_json`。总控整合后须从已生成阶段重试任务 8，核对预计 8 张最终卡和 1 张复核候选后才能标记 `integrated`。

### 普通 PDF 重复用法增量（2026-10-04 20:24）

- 状态：`ready_for_integration`；线上工作流已验证，本地候选清理尚未合入或重启主后台。
- 基线：后台已整合基线 `main@944a821`；修改位于 `dify-local@b4a96aa`。
- 分支与提交：`dify-local`，未提交工作树修改。
- 依赖：资料解析仅提供 Envelope 1.1；后台总控负责合入、重启并从已生成阶段重试任务 7。不修改 PDF 解析、MinerU、上传、reading、稳定 ID、扫描等级或教材页码。
- 验证：定向 20 项及 9 个子测试通过；正式 `pytest tests -q` 为 164 项及 12 个子测试通过。任务 7 旧候选从 6 卡／12 usages 清理为 6 卡／6 usages、0 个候选错误；工作流 `#7` 真实输出同为 6 卡／6 usages、无多 usage 卡，“〜たことになる”两组日中例句完整保留在单一 usage。Dify 运行 30.058 秒、9,587 tokens；尚未执行后台最终导入及人工逐卡语言核验。
- 影响合同：公共合同无变化。候选结果清理只合并除 example 外语义字段完全一致的 usage；不同含义保留。JSON 回退只处理字符串内部裸英文双引号。
- 整合说明：正式应用 ID `39bb53ef-fd88-4b9a-ae9b-71b1cdcdb428`，版本 `#7`，密钥类型 `app-`，End 变量 `candidate_json`。整合后重试任务 7，核对详情、最终卡数、问题／冲突数和 `final.json`，完成前不得标记 `integrated`。

### 普通 PDF 单例句增量（2026-10-05）

- 状态：`ready_for_integration`；代码和自动测试已完成，尚未由后台总控合并、发布 Dify 工作流或重跑真实资料。
- 基线：`main@ce8f3d7`。
- 分支与提交：`dify-local`，`8a37a45`。
- 依赖：资料解析继续提供 Envelope；后台总控负责合入、发布 DSL、重启和真实任务重试。不依赖卡片审核页面改动。
- 验证：两类回归在修复前分别以预期断言失败；修复后定向测试 `26 passed, 12 subtests passed`，完整 `.venv\\Scripts\\python.exe -m pytest tests -q` 为 `192 passed, 20 subtests passed`，`node --test frontend/tests/*.test.js` 为 `26 passed`，`git diff --check` 通过。
- 真实资料：本次未重跑普通 PDF、MinerU 或 Dify；无新任务编号、模型调用、卡片数、问题／冲突数或新产物，未人工逐卡核验。
- 影响合同：不改 Schema 1.2、数据库或 API；收紧普通 PDF 的 Dify 候选行为，每个 usage 仅保留第一组日中例句及其高亮候选。XMind 和扫描 PDF 候选清理不变。
- 整合说明：总控合入 `8a37a45` 后必须导入并发布新 DSL，重启后台，对受影响普通 PDF 重试或重新处理。旧 SQLite 草稿不会自动改写；完成真实回归和人工核验前不得标记 `integrated`。

#### 后台总控整合结果

- 状态：`integrated`。来源提交已进入 `main`，正式 Dify 已发布 #9。
- 真实任务 15：资料“第三册第10课语法”，6 卡、6 usages、0 问题、0 冲突；Dify Success，34.748 秒，10,435 tokens。
- 结构核验：6/6 usage 的日文、中文和 reading 均只对应第一组例句；高亮 surface 全部属于保留的日文例句。旧 SQLite 快照仍不会被自动改写。

## 资料上传详细状态（2026-10-04）

- 状态：`ready_for_integration`。
- 基线：`main@39af3c4`。
- 分支：`feat/local-admin-backend`。
- 提交：当前 HEAD `f333801`；本次为未提交工作树修改。
- 依赖：后台总控负责解决共享页面和模型冲突；资料解析消费 PDF／XMind 任务参数；Reading 审核要求管线版本保持 `1.1-reading-v1`。
- 验证：资料看板定向 Python `7 passed, 1 warning`；前端 Node `22 passed, 0 failed`；`git diff --check` 退出码 0。此前完整 Python 回归为 `108 passed, 3 failed, 3 subtests passed`，3 项失败属于 Reading／处理管线环境或夹具，整合前仍需关闭。
- 真实资料：`第三册第10课语法.pdf`，任务 3，批次 2，6 张卡，0 个问题／冲突；实时资料管理接口只返回该看板。本次未重新调用 MinerU 或 Dify，未新增模型产物，也未逐卡人工核验。
- 影响合同：不改变 `processing-job.md` 和 `source-metadata.md` 的既有语义；数据库新增可空 `xmind_lesson_path`，管理 API 兼容新增 `documents` 派生视图，失败／无批次记录及空看板不展示。
- 整合说明：先保存其他工作域已有未提交修改，再整合迁移 `0004_xmind_lesson_jobs.py`、XMind 多课次表单与资料看板；执行完整 Python、全部前端测试、迁移验证和真实浏览器删除最后批次冒烟。完成前不得改为 `integrated`。

### 卡片审核：多用法卡片独立编辑

- 状态：`ready_for_integration`；功能分支已完成自动验证，尚未由后台总控合并或在真实数据库完成浏览器冒烟。
- 基线：`main@cfed3d0`。
- 分支：`feat/card-usage-splitting`。
- 提交：实现提交 `c8d1503`、审查修复 `af3e848`；设计与计划提交 `fe3edf5`、`9ae9b85`。
- 依赖：后台总控负责合入、重启及真实页面验证。Dify、资料解析、Reading 生成和学习端接口无代码依赖，继续消费既有 Schema 1.2。
- 验证：审查修复后的定向卡片 API／版本历史 `28 passed`；完整 Python `200 passed, 20 subtests passed`；后台前端 `26 passed`；`git diff --check` 通过。
- 真实资料：未重新处理 PDF、MinerU 或 Dify；无新任务、模型调用、卡片数、问题／冲突数、产物或人工逐卡核验结果。
- 影响合同：不修改 `card-data.md`、`review-publish.md`、Schema 1.2 或学习端响应。新增后台内部 `PUT /api/cards/{id}/split-draft`；数据库无迁移，新增卡片行和 `draft_split`／`usage_split` 版本动作。
- 整合说明：页面取消标题、reading、变体跨用法联动；保存时按三项分组拆卡。新卡继承来源和批次但不继承发布状态，原卡旧 `published_payload` 不变；reading-only 或首卡改名使用确定性拆分 ID，真正的稳定 ID 冲突返回 409 且不部分保存；422／409 会在原页面显示且保留输入。合入后须用真实双用法卡人工验证拆分、列表、审核和分别发布，验证完成前不得标记 `integrated`。

#### 后台总控运行实例校正

- 状态：`integrated`。代码已由 `576dd42` 合入 `main`；本次只校正运行实例。
- 证据：旧 8766 实例返回的 `app.js` 含 `data-shared-field` 且不含 `/split-draft`，与主分支源码不一致。
- 处理与验证：从主目录使用 `.venv-admin` 重启后，健康检查为 `ok`，实时静态脚本已取消联动并包含拆分保存调用，OpenAPI 也包含 split-draft 端点。
- 数据与合同：无数据库、Dify、解析或公共合同变化；现有浏览器标签可能需要强制刷新。

#### 后台总控整合结果（2026-10-05）

- 状态：`integrated`；`feat/card-usage-splitting` 已合入 `main`，分支与工作树保留。
- 合并后验证：Python `200 passed, 20 subtests passed`，Node `26 passed`，格式检查通过。
- 隔离浏览器冒烟：Schema 1.2 双用法卡把第二项改为 `～得ない`／`～えない` 后成功拆为两张；新卡继承来源并保持未发布，学习 API 为 0 张。正式 SQLite 未被测试写入。

### 卡片审核：拆卡保存与例句高亮编辑修复（2026-10-23）

- 工作项：拆分成功后保留双卡上下文和新卡入口；例句高亮自动回填原文片段、实时预览并给出精确错误。
- 状态：`ready_for_integration`；等待用户在隔离端口验收，未合入 `main`。
- 基线：`main@dbd0d2f`。
- 分支与提交：`fix/card-editor-ux-fixes`；设计 `4789603`、计划 `fea6900`、实现 `210abc9`，本次交接更新提交见该分支后续提交。
- 依赖：仅依赖既有卡片拆分接口和卡片数据合同。Dify、资料解析、Reading 生成、资料上传和学习端接口无代码依赖。
- 测试：完整 Python `368 passed, 20 subtests passed`；后台前端完整测试 `218 passed, 0 failed`；卡片 API／导入版本定向 Python 测试 `29 passed`。独立审查指出的拆分后过期审核／发布动作和空数值字段转 `0` 均已补测修复。前端受限环境首次仅 dev-server 4 项因回环端口 `EACCES` 失败，放行本机临时端口后全部通过。
- 公共合同：无变化；不改 Schema 1.2、API 请求／响应、数据库结构、状态机或发布合同。
- 验收：`http://127.0.0.1:8777/` 使用正式 SQLite 的隔离副本，正式 8766 和正式库不受影响；未复制 Dify 密钥。
- 总控整合注意：用户验收通过后合入分支、重启 8766 并强制刷新静态资源。拆分成功页不再刷新，且会禁用旧页面保存；管理员应通过新卡链接分别继续编辑。不要将验收库更改迁回正式库。
- 2026-10-23 验收反馈增量：人工 UTF-16 起止点改为高亮唯一标准，surface 自动派生并只读；即使分组仍有提示，有效范围也会在上方继续划线预览。前端完整测试更新为 `219 passed, 0 failed`。状态仍为 `ready_for_integration`，未合入 `main`。

#### 后台总控整合结果（2026-10-23）

- 状态：`integrated`。用户已完成 8777 验收并明确授权合并；`fix/card-editor-ux-fixes@fb0a07a` 已快进进入本地 `main`。
- 验证：整合后完整前端 `220 passed, 0 failed`；完整 Python `368 passed, 20 subtests passed`，仅有 1 条 pytest 缓存目录权限警告；`git diff --check` 通过。
- 合同与数据：不修改 API、Schema 1.2、数据库、发布状态机、Dify、资料解析、Reading 或学习端合同；正式数据库未用于验收写入。
- 运行注意：正式 8766 需重启或确认已提供 `2026-10-23-card-editor-ux-3` 静态版本，浏览器旧标签需刷新。主工作树原有未提交修改已原样保留。


### 2026-11-06 后台教材工作区整理

本机 8766 已启用：Dify 配置收拢页头右上，任务记录 5／10／20 分页；上传明确新建／补充已有教材 ID，材料名称默认文件名；教材管理精简为分类分页目录、折叠元数据和内容／材料入口。新增轻量教材选项及管理员私有材料关联。无迁移，启用前备份、启用后 40 表摘要全一致。578 项前端、637 项 Python＋20 子测试、定向 23 项及隔离 Chromium 创建／补充／保存／延迟响应验收通过。交接：`docs/backend/handoffs/admin-textbook-workspace-2026-11-06.md`。


### 2026-11-06 输入检查与恢复入口

本机已启用新版语法Dify输入门：格式／空文本先本地检查，相关性与内容检查通过后才提取，原文中间JSON为唯一事实来源；无关拒绝，不确定后台核对且源SHA绑定。知识卡片页重复导入区移除，已删除批次不再列入任务记录。DIY学习接口统一完整就绪；已有成功内容、轮次与人工修改保留。独立真实上传5卡／5接续／10音频及ready恢复零重复调用通过；582前端、660后端＋40子测试通过。本机启用前后40表不变，无迁移。交接 `docs/backend/handoffs/input-check-and-recovery-2026-11-06.md`。
