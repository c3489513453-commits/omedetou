# Dify 对接工作域交接

## 负责范围

Dify 工作流 DSL、模型提示词、本地连接、`candidate_json` 输出、包装清理、离线导出和重复工作流管理。

## 不负责

不生成 reading，不直接生成稳定 ID，不决定扫描等级或教材页码，不直接写 SQLite。

## 当前实现

后台通过 `dify_client.py` 上传中间 JSON 并调用工作流。`dify-local` 分支包含工作流 DSL、提示词、调试 API 和离线导出脚本，且已与公共 Reading finalization 整合。

## 验证方式

运行工作流 DSL、提示词、候选 API、导出清理和真实 Envelope 回归测试；真实连接只使用 Dify 工作流 `app-` 密钥。

## 未完成事项

确认 Dify 服务中重复导入的工作流已删除或停用；把唯一正式工作流名称和版本写入状态看板；重新验证后台上传入口。

例句高亮分支已把三个模型提示词升级为输出 `example.grammar_matches[].surfaces`，禁止模型输出 start/end/group。仓库 DSL 已更新，但正式 Dify 应用仍需导入、发布并用三类真实 Envelope 验证。

## 2026-10-04 普通 PDF 输出合同修复

- 本次修改的主要文件仅为 `dify/grammar-card-extraction-v1.yml`、`prompts/grammar-card-candidate-v1.md` 和 `tests/workflow/test_dify_dsl.py`。没有修改 pypdf、MinerU、Envelope 生成、PDF 上传、reading、稳定 ID、扫描等级或教材页码逻辑，也没有改动公共合同文档。
- 后台实际使用 `app-` 类型工作流密钥调用 Dify 应用 `39bb53ef-fd88-4b9a-ae9b-71b1cdcdb428`，名称为“日语语法提取-三资料分流”。当前已发布版本为 `#3`。
- 失败任务 3 的 Envelope 1.1 已正常上传并被文档提取节点读取；原工作流在资料类型分流后没有连接普通 PDF 模型，因此 Dify 以 `SUCCESS`结束但完整 `outputs` 为 `{}`，后台正确报告缺少 `candidate_json`。
- 已为实际应用补上 `route -> llm-pdf`连线，End 节点继续以 `candidate_json` 输出聚合结果。仓库 DSL 改为显式 `ordinary_pdf` 分支，并新增三种资料都必须连入对应 LLM 的回归测试。
- 首次真实重试已成功生成 `candidate_json`，并暴露普通 PDF 提示词未限定审核状态：6 张卡均输出了非法值 `approved`。该候选已保存为 `candidate-approved-regression.json`，没有丢失。
- 普通 PDF 提示词现明确限定 `review.status` 只能为 `ready` 或 `needs_review`，不得输出 `approved`。第二次重试使用同一 Envelope，Dify 返回合法候选，后台完成最终化和导入：6 张正式卡、0 复核候选、0 冲突，任务状态为 `completed`。
- 最终成功运行用时 11.879 秒，Dify 记录 4,832 tokens。密钥内容未写入日志、文档或仓库。
- 页面和数据行为变化：管理员页面不再对该普通 PDF 显示“Dify 工作流没有输出 candidate_json”；任务从已解析阶段恢复后能够接收候选、执行公共最终化并完成导入。本分支没有修改后台页面实现或最终化实现。
- 测试先行记录：先增加普通 PDF 必须连接 `llm-pdf` 的失败用例，再补 DSL 连线；随后先增加所有模型提示词必须限制候选审核状态的失败用例，再修正普通 PDF 提示词。最终 `tests/workflow` 29 项通过，另有 3 个子测试通过；与卡片合同测试合并运行共 86 项通过、6 个子测试通过。
- 真实资料验证：资料类型 `ordinary_pdf`，资料“第三册第10课语法”，任务编号 3；输入为 6 个块的 Envelope 1.1，解析警告 0。最终生成 6 张正式卡、0 张复核候选、0 个问题、0 个冲突，模型调用成功。输入和产物位于 `output/admin/generated/jobs/3/`：`intermediate.json`、`candidate.json`、`final.json`，第一次非法候选保留为 `candidate-approved-regression.json`。尚未完成人工逐卡语言核验。

仍未完成与风险：Dify 工作室仍有多个同名应用；删除或停用前需核对运行记录和密钥归属，不应直接删除。正式应用仍是 `39bb53ef-fd88-4b9a-ae9b-71b1cdcdb428` 的发布版本 `#3`，后台只应配置其 `app-` 工作流密钥。真实结果尚未做逐卡人工语言核验。

后台总控整合注意事项：仅从 `dify-local` 取上述三个 Dify 文件，并在合并后重跑 DSL、提示词、候选 API、清理与真实 Envelope 回归。该工作树同时存在其他工作域的未提交 XMind、资料处理和后台页面修改，不能随本项一并提交。合并前还需确认线上正式应用的 End 节点仍将聚合结果映射为 `candidate_json`，且版本为 `#3`；完成总控合并和整体验证前不得标记为 `integrated`。

当前状态：分支 `dify-local`，本次工作起点及当前 HEAD 均为 `f72501d`；上述三处修改为“未提交工作树修改”，等待后台总控整合。共享交接记录位于 `feat/backend-coordination` 工作树，同样尚未提交。

## 2026-10-04 XMind `extraction_method` 层级修复

- 现象：主工作树任务 5“综合2 1 第一课”在 Dify 显示运行成功，但后台候选 Schema 校验失败，报告 `Additional properties are not allowed ('extraction_method' was unexpected)`。
- 三方证据：任务 5 的 Envelope 1.1 正常进入 XMind 分支；Dify 19:22:08 运行的完整 `candidate_json` 在每张卡的 `source` 和 `review` 中都输出了 `extraction_method`；End 节点仍原样输出聚合器的 `candidate_json`。合同只允许该字段位于 `review`，因此后台拒绝是正确行为。
- 根因：XMind 提示词把 `document_type`、`extraction_method` 固定值和 `review` 结构写在同一句中，模型偶发把 `extraction_method` 同时复制到 `source`。同一资料此前成功运行说明这是提示约束歧义导致的非确定性输出，不是 XMind 解析、Envelope 或上传问题。
- 修复：三条模型提示词现在都明确 `extraction_method` 只能出现在 `review`，不得在 `source`、`content`、usage、卡片或其他对象重复。候选解析边界增加窄范围清理：只删除卡片中 `review` 以外的同名非法字段；不会补造缺失值、放宽 Schema、修改语义内容或进入最终化逻辑。
- 修改文件：`dify/grammar-card-extraction-v1.yml`、`prompts/grammar-card-candidate-v1.md`、`prompts/grammar-card-extraction-v1.md`、`src/omedetou_cards/candidate.py`、`tests/cards/test_candidate.py`、`tests/workflow/test_dify_dsl.py`。
- 测试先行：新增失败候选清理测试和三个模型节点的字段归属提示测试；修复前为 4 个失败（含 3 个子测试），修复后定向测试 13 项及 6 个子测试通过。卡片与工作流回归为 89 项及 9 个子测试通过；项目 `tests/` 完整回归为 157 项及 9 个子测试通过。唯一 warning 为既有 pytest 缓存目录写权限提示。
- 真实资料：类型 `xmind`，资料“综合2 1 第一课”，任务 5，无教材页码；版本 `#4` 使用原任务 Envelope 回归成功，输出 9 张候选卡，`source.extraction_method` 为 0，9 张卡的 `review.extraction_method` 均为 `xmind_direct`，状态仅有 `ready`／`needs_review`。Dify 运行耗时 73.216 秒、25,640 tokens。尚未执行后台最终导入，也未完成人工逐卡语言核验。
- 产物：原失败输出保留在主工作树 `output/admin/generated/jobs/5/candidate.json`；本地清理回归另存为 `candidate-cleaned-regression.json`，得到 9 张卡、0 个 Schema 错误。真实 `#4` 输出保存在 Dify 19:35:39 的成功运行记录中。
- 页面行为：发布后新调用不会再因模型把字段复制进 `source` 而失败；即使模型以后重复该已知非语义字段，候选边界也会在严格校验前删除重复项。当前运行中的后台需合入本次代码并重启后，才能对已保存的任务 5 候选使用该清理逻辑。
- 工作流信息：正式应用仍为 `39bb53ef-fd88-4b9a-ae9b-71b1cdcdb428`，密钥类型仍为 `app-`，End 输出变量仍为 `candidate_json`；发布版本升级为 `#4`。
- 当前状态：分支 `dify-local`，HEAD `b4a96aa`；本次六个文件均为未提交工作树修改，等待后台总控再次整合。此前 Dify 版本已由 `67dc4c6` 合入 `main`，但本节新增修复尚未进入 `main`。

后台总控整合注意事项：只提取本节六个文件的 Dify 候选边界修改；不要带入测试产生的临时目录。整合后应重启主后台，对任务 5 从已生成阶段重试，确认生成 `final.json`、导入数量和问题／冲突数量，再决定是否清理旧失败卡片。完成这些整体验证前，本次增量保持 `ready_for_integration`。

测试命令说明：项目测试必须限定为 `pytest tests -q`；仓库中的 `runtime/dify/` 是本地 Dify 服务源码及插件运行卷，直接执行裸 `pytest -q` 会额外收集其上游测试并因未安装 Flask、Redis、dify-agent 等开发依赖产生 118 个收集错误。这不属于本项目测试失败，也不应通过安装整套 Dify 开发依赖来规避。

## 2026-10-04 普通 PDF 空文本与候选／最终边界修复

- 现象：主工作树任务 8“【新日本语能力考试N1-N5文法详解 冲鸭教育最新汇编版】”在 Dify 成功生成候选后，被后台以三条 `None is not of type 'string'` 拒绝。
- 三方证据：任务 8 的 Envelope 1.1 和 Dify 完整 `outputs.candidate_json` 均存在，End 节点仍输出 `candidate_json`；原候选的 9 张卡均为 `source.display: null`，另有“～限り(は)/限りでは”的 `meaning: null`。后者已经正确标为 `needs_review` 并附缺失说明，因此不是应丢弃整批的最终卡。
- 根因：提示词笼统要求“缺失文本使用 null”，与必填非空的 `source.display` 冲突；候选检查又直接复用了最终卡的 `meaning: string` 约束，越过了“候选可进入人工复核、最终卡必须完整”的边界。
- 修复：三条模型提示词明确 `grammar` 和最终 `source.display` 必须非空；`meaning` 缺失只能输出 `null`、同时进入 `needs_review` 并写明 issue。候选边界仅允许这种已标记待审核的空 `meaning`；未标记待审核仍报错。最终 Schema 完全未放宽，后续公共最终化仍会把该卡送入复核候选。历史空 `source.display` 使用既有共享 `build_source` 规则重建，没有复制 reading、稳定 ID、扫描等级或教材页码逻辑。
- 修改文件：`dify/grammar-card-extraction-v1.yml`、`prompts/grammar-card-candidate-v1.md`、`prompts/grammar-card-extraction-v1.md`、`src/omedetou_cards/candidate.py`、`tests/cards/test_candidate.py`、`tests/workflow/test_dify_dsl.py`。
- 测试先行：先新增空 display 重建、待审核空 meaning 接受、无审核空 meaning 拒绝和三模型提示约束测试；修复前 5 个失败，修复后定向测试 17 项及 9 个子测试通过。项目正式命令 `.venv\\Scripts\\python.exe -m pytest tests -q` 最终为 161 项通过、12 个子测试通过；唯一 warning 为既有 pytest 缓存目录写权限提示。误用 grammar-reading 虚拟环境时因未安装 PyYAML 在收集阶段失败，随后改用本工作树 `.venv` 完成验证。
- 离线真实 Envelope 回归：任务 8 原始候选经新候选边界清理后为 9 张、0 个候选错误、0 个空 display；最终合同通过 8 张，1 张因空 meaning 保持为复核候选。产物为 `output/admin/generated/jobs/8/candidate-cleaned-regression.json`。
- 线上真实回归：正式应用版本 `#5` 使用任务 8 的同一普通 PDF Envelope，成功输出 9 张候选、0 个空 display、1 个空 meaning；该卡为唯一 `needs_review`，issue 明确说明原资料只有接续、缺少说明和例句。Dify 日志 2026-10-04 20:09:46 为 Success，耗时 67.925 秒、22,066 tokens。尚未在主后台执行最终导入，也未完成人工逐卡语言核验。
- 工作流信息：正式应用 `39bb53ef-fd88-4b9a-ae9b-71b1cdcdb428`，发布版本 `#5`，密钥类型 `app-`，End 输出变量 `candidate_json`。密钥内容未写入仓库或交接。
- 页面行为：合入并重启后台后，任务 8 从失败步骤重试应导入 8 张最终卡并保留 1 张复核候选，不再因可复核的缺失项使整批失败。当前主后台尚未使用本次未提交代码，因此任务 8 仍显示旧失败状态。
- 当前状态：分支 `dify-local`，HEAD `b4a96aa`；上述六个文件均为未提交工作树修改，等待后台总控整合。公共合同未修改。

后台总控整合注意事项：只提取本节六个文件中 Dify 工作域差异，重启主后台后对任务 8 从已生成阶段重试，核对 8 张最终卡、1 张复核候选、问题／冲突数和 `final.json`。在主后台完成该验证前保持 `ready_for_integration`，不得写成 `integrated`。

## 2026-10-04 普通 PDF 重复用法清理

- 现象：任务 7“第三册第10课语法”的卡片详情中，同一张卡显示两个内容相同的“知识卡”。截图中的“〜たことになる”两个 usage 的含义、接续、搭配和注意完全相同，仅分别承载不同例句。
- 根因证据：重复最早出现在任务 7 的 Dify `candidate.json`，不是数据库、稳定 ID 或审核页面生成。该候选的 6 张卡均被拆成两个同语义 usage，共 12 个 usage；任务 3 对同一资料的旧候选曾正确输出 6 张卡、每卡一个 usage，并用换行保留多条例句。根因是普通 PDF 提示词只说明“不同含义放入 usages”，没有禁止模型按例句复制 usage。
- 修复：普通 PDF 提示词明确只有不同含义才能生成多个 usage；同一含义的多组例句合并到同一 example 字段并以换行分隔。候选结果清理按 `meaning + connection + collocations + notes` 的完全一致签名合并仅例句不同的 usage，按原顺序去重拼接日文和中文例句；不同含义不会合并。
- 同次真实回归发现模型输出字符串内未转义英文双引号。提示词已要求合法 JSON；由于模型连续两次忽略，候选提取增加窄范围回退：仅首次 JSON 解析失败时，转义字符串内部且后继不是 JSON 结构分隔符的裸英文双引号，然后再次使用标准 JSON 解析。不会猜测修复字段结构或语义内容。
- 修改文件仍限于 Dify 工作域：`dify/grammar-card-extraction-v1.yml`、`prompts/grammar-card-candidate-v1.md`、`prompts/grammar-card-extraction-v1.md`、`src/omedetou_cards/candidate.py`、`tests/cards/test_candidate.py`、`tests/workflow/test_dify_dsl.py`。
- 测试先行：重复 usage 清理和普通 PDF 提示约束先出现 2 个预期失败；实现后通过。裸引号回退测试先以 `JSONDecodeError` 失败，随后通过。定向测试最终 20 项及 9 个子测试通过；完整 `pytest tests -q` 首轮 163 项通过、1 项因旧提示合同仍要求“第一组完整例句”失败，补回兼容且不冲突的表述后为 164 项通过、12 个子测试通过。唯一 warning 为既有 pytest 缓存目录写权限提示。
- 离线真实回归：任务 7 原候选共 6 卡、12 usages；新清理后为 6 卡、6 usages、0 个候选校验错误。“〜たことになる”变为 1 个 usage，两组日中例句均按原顺序保留。
- 线上真实回归：正式工作流 `#7` 使用任务 7 原 Envelope 输出 6 卡、总计 6 usages、没有多 usage 卡；目标语法为 1 个 usage 并完整保留两组日中例句。模型输出仍含裸英文引号，新的候选清理回退可恢复为合法 JSON。Dify 日志 2026-10-04 20:24:53 为 Success，耗时 30.058 秒、9,587 tokens。尚未在主后台重试导入，也未完成人工逐卡语言核验。
- 工作流信息：正式应用 `39bb53ef-fd88-4b9a-ae9b-71b1cdcdb428`，发布版本 `#7`，密钥类型 `app-`，End 输出变量 `candidate_json`。
- 当前状态：分支 `dify-local`，HEAD `b4a96aa`；本节六个文件是未提交工作树修改，等待后台总控整合。公共合同未修改。

后台总控整合注意事项：合入并重启主后台后，从已生成阶段重试任务 7，确认最终详情只显示一个“〜たことになる”用法且两条例句都在；同时核对 6 张卡、问题／冲突数和 `final.json`。旧数据库记录不会自动改变，重试或重新导入前页面仍显示旧重复内容。

## 交接要求

交付候选 JSON 合同、工作流版本、密钥类型、真实调用结果和模型成本信息；不得复制第二套 reading 算法。

## 2026-10-05 普通 PDF 仅保留第一组例句

- 现象与证据：后台详情中同一个普通 PDF 用法的 `example.ja`、`example.reading` 和 `example.zh` 同时显示两组例句。数据最早来自 Dify 候选；普通 PDF 提示词明确要求用换行拼接多组例句，候选清理也会追加仅例句不同的重复 usage。不是 MinerU、SQLite 或后台表单重复生成。
- 修复行为：普通 PDF 的每个 usage 只保留第一组日文例句及对应中文翻译。普通 PDF 提示词禁止拼接后续例句；候选清理同时处理“一个 example 中已有多行”和“多个同语义 usage 各带一条例句”两种输出，保留第一组并删除后续例句的 `grammar_matches`。
- 范围：候选清理只对 `source.document_type = ordinary_pdf` 启用新行为；XMind 和扫描 PDF 既有清理行为不变。没有修改 MinerU、Envelope、reading 生成、稳定 ID、Schema、数据库结构或后台页面。
- 主要文件：`dify/grammar-card-extraction-v1.yml`、`prompts/grammar-card-candidate-v1.md`、`prompts/grammar-card-extraction-v1.md`、`src/omedetou_cards/candidate.py`、`tests/cards/test_candidate.py`、`tests/workflow/test_dify_dsl.py`。
- 测试先行：普通 PDF 重复 usage 和单 example 多行两类回归分别先失败；修复后定向测试 `26 passed, 12 subtests passed`，项目完整 Python 回归 `192 passed, 20 subtests passed`，后台前端 Node `26 passed`，`git diff --check` 通过（仅 Windows LF/CRLF 提示）。
- 真实资料：本次没有重新调用真实普通 PDF、MinerU 或 Dify，没有新任务号、模型 token、候选卡数、问题数或产物，也未完成逐卡人工语言核验。
- 数据影响：已存在的 SQLite 草稿、版本和发布快照不会自动改写。整合并发布新 Dify 工作流后，需重新处理或重试受影响普通 PDF，才会在后台看到单例句结果。
- 状态：分支 `dify-local`，创建时基线 `main@ce8f3d7`，代码提交 `8a37a45`，状态 `ready_for_integration`，尚未合并到 `main`。

后台总控整合注意事项：合入 `8a37a45` 后导入并发布新的 Dify DSL，重启后台；使用用户截图对应的普通 PDF 重试，确认日文例句、reading、中文翻译和高亮都只对应第一组；记录任务号、卡数、问题／冲突数、Dify 版本与 token，再决定是否标记 `integrated`。

### 后台总控整合结果（2026-10-05）

- `8a37a45` 与 `e54ef97` 已分别以 `721f636`、`d96e127` 整合进 `main`，没有带入工作树的额外文件。
- 正式 Dify 应用 `39bb53ef-fd88-4b9a-ae9b-71b1cdcdb428` 已覆盖导入仓库 DSL 并发布为 **#9**；End 仍输出 `candidate_json`。
- 主后台已从合并后的 `main` 重启，并用原始资料“第三册第10课语法”创建全新任务 15；未复用旧候选或旧 final。
- 任务 15 使用 `1.2-highlights-v1`，状态 `completed`：6 张卡、6 个 usages、0 问题、0 冲突、0 reading 复核、0 highlight 复核。Dify 日志为 Success，耗时 34.748 秒，10,435 tokens。
- 对任务 15 的 `final.json` 逐 usage 结构检查：6/6 日文例句、中文翻译和 reading 均只有一行；所有高亮 surface 均可在所保留的第一组日文例句中找到，没有残留后续例句高亮。
- 合并基线完整 Python 回归为 `192 passed, 20 subtests passed`；后台 Node 为 `26 passed`；`git diff --check` 通过。真实内容仍需用户逐卡语言审核，但本工作项的技术整合状态可标为 `integrated`。
