# 后台原始资料全链路处理设计

日期：2026-10-03

状态：用户已确认功能方向；本设计吸收扫描 PDF 页码范围与 N 等级的最新约定

## 1. 目标

在本地管理后台增加“资料解析”，让管理员直接上传普通 PDF、扫描 PDF 或 XMind，并自动完成：

```text
原始资料 → 本地解析 → ExtractionEnvelope 1.1 → Dify / DeepSeek
→ 最终卡片 JSON 1.0 → Schema 校验 → SQLite → 知识卡片人工审核
```

管理员不再需要让 AI 助手手工搬运文件、运行脚本或把最终 JSON 再次上传。所有中间产物仍保留，便于追溯和重试。

## 2. 页面与导航

左侧导航在“知识卡片”下方增加“资料解析”。该页面包含：

- 三种资料类型的上传表单；
- 本地 Dify 连接状态与首次配置入口；
- 最近处理任务列表；
- 每项任务的阶段、进度摘要、卡片数、待核验数和错误信息；
- 失败任务的“从失败步骤重试”；
- 成功任务的“查看知识卡片”和下载中间/最终 JSON。

切换页面不会中断任务。后台重启后，任务记录与安全产物仍可恢复；处于运行中的旧任务会标为“已中断，可重试”，而不是错误地显示完成。

## 3. 三种输入表单

### 3.1 普通 PDF

- PDF 文件，必填；
- 资料标题，默认使用文件名，可修改；
- PDF 起始页和结束页，可选；未填写表示整份文件。

普通 PDF 使用 MinerU 文本优先模式，生成 `ordinary_pdf` 中间包。

### 3.2 扫描 PDF

- PDF 文件，必填；
- 资料标题，默认使用文件名，可修改；
- PDF 起始页和结束页，必填，使用阅读器显示的 PDF 页序号，从 1 开始；
- N 等级，必填，只能是 N1、N2、N3、N4、N5。

N 等级是该批次的权威值。页眉识别只做冲突检查，不覆盖管理员输入。教材实际印刷页码由页脚 OCR 与相邻页连续性识别；不能确认时进入待核验，不能猜测。

### 3.3 XMind

- `.xmind` 文件，必填；
- 资料标题，默认使用文件名，可修改。

XMind 不经过 MinerU，直接读取 `content.json` 树结构，保留节点路径后生成 `xmind` 中间包。

## 4. 大 PDF、文件去重与处理批次

“文件去重”与“任务去重”分开处理：

- 原始文件以内容 SHA-256 识别。同一个大 PDF 无论上传多少次，后台只保存一份物理文件；
- 每一次“资料类型 + 页码范围 + N 等级 + 处理版本”形成独立处理批次；
- 同一个 PDF 可以先处理 1–20 页，再处理 21–40 页；两批互不阻塞；
- 允许页码范围重叠，因为管理员可能需要补扫边界页；最终稳定卡片 ID 与导入冲突机制负责防止覆盖已审核卡片；
- 只有文件指纹、资料类型、起止页、N 等级和处理版本完全相同，且已有成功结果时，后台才提示复用已有结果。管理员仍可明确选择“重新处理”；
- 更换了内容但文件名相同的 PDF 会得到新的内容指纹，不使用旧结果。

任务键建议为：

```text
sha256 + document_type + pdf_start + pdf_end + declared_level + pipeline_version
```

## 5. 后台任务阶段

任务状态使用数据库已有 `ProcessingJob`，并补充阶段产物和进度信息：

1. `queued`：已上传，等待执行；
2. `parsing`：MinerU 或 XMind 解析；
3. `generating`：生成中间 JSON 并调用 Dify；
4. `validating`：清理、补稳定 ID、Schema 校验；
5. `waiting_review`：最终结果已导入，包含待人工核验卡片；
6. `completed`：最终结果已导入且没有阻断错误；
7. `failed`：某阶段失败，可从 `last_safe_stage` 重试。

第一版使用本机单工作进程串行执行，避免同时运行多个 CPU OCR 任务导致电脑卡顿。普通解析和 Dify 调用也进入同一队列。后续部署到云端时可将执行器替换为独立队列，不改变页面与任务合同。

## 6. 处理器边界

后台新增统一 `ProcessingPipeline`，只负责编排，不在路由中直接运行长任务：

- `SourceStore`：流式保存上传文件、限制大小、计算 SHA-256、复用相同原文件；
- `SourceAdapter`：按资料类型调用 MinerU 或 XMind 适配器；
- `EnvelopeBuilder`：生成并校验 ExtractionEnvelope 1.1；
- `DifyClient`：上传中间 JSON，调用工作流 `/workflows/run`，取得 `candidate_json`；
- `Finalizer`：使用现有候选检查、来源补齐、稳定 ID、扫描页码分流和 JSON Schema 1.0 校验；
- `CardImporter`：复用现有 `CardService.import_document` 写入 SQLite；
- `JobRunner`：串行执行、持久化阶段与错误，并支持从安全阶段重试。

已有 Dify 分支的解析、候选校验、最终化和扫描来源代码应合并复用，不能在后台复制一份不同规则的实现。

## 7. Dify 配置与安全

本机 Dify 当前可访问，但管理后台尚未配置工作流 API Key。资料解析页显示连接状态，并提供一次性配置入口：

- 浏览器只在提交配置时把 Key 发送到 `127.0.0.1` 后台；
- 页面之后只显示“已配置”和 Key 尾部掩码，不回传完整 Key；
- 本地 Windows 版本使用当前用户范围的加密存储保存；
- 日志、数据库任务记录和错误信息不得包含 Key；
- 云端部署时改用环境变量或云密钥服务，`DifyClient` 接口不变。

未配置 Key、Dify 未启动或 DeepSeek 不可用时，任务停在可重试状态，并给出中文处理建议；已完成的 MinerU/中间 JSON 阶段不得重复运行。

## 8. 文件与产物目录

建议目录：

```text
data/admin/uploads/<sha256>/source.<ext>
output/admin/jobs/<job-id>/intermediate.json
output/admin/jobs/<job-id>/candidate.json
output/admin/jobs/<job-id>/final.json
output/admin/jobs/<job-id>/review-candidates.json
output/admin/jobs/<job-id>/pages/*.jpg
```

数据库只保存状态、元数据和产物路径，不把大 PDF、页图或完整中间文件塞进 SQLite。

## 9. 导入与冲突规则

- 最终正式卡和待核验候选都可进入后台人工检查；
- 缺失字段转成明确问题，不因局部空值丢弃整张卡；
- 相同稳定 ID 不覆盖数据库现有草稿、审核结果或发布版本，而是写入 `import_conflicts`；
- 任务结果记录新增数、问题数和冲突数；
- 导入成功后，“知识卡片”页面立即能检索到新卡。

## 10. 错误与重试

- 上传格式、页码范围或 N 等级错误：任务创建前直接提示；
- MinerU 失败：保留原文件，从解析阶段重试；
- Dify/DeepSeek 失败：保留中间 JSON，只重试生成阶段；
- 最终 JSON 校验失败：保留候选输出，只重试清理/校验；
- 数据库导入失败：保留最终 JSON，只重试导入；
- 后台关闭或电脑重启：运行中任务标为中断，从 `last_safe_stage` 恢复。

任何错误都必须显示当前阶段和可采取的操作，不只显示技术堆栈。

## 11. API 草案

- `POST /api/sources`：上传或复用原始文件；
- `POST /api/processing-jobs`：按资料类型与元数据创建任务；
- `GET /api/processing-jobs`：任务列表；
- `GET /api/processing-jobs/{id}`：任务详情与阶段；
- `POST /api/processing-jobs/{id}/retry`：从安全阶段重试；
- `GET /api/processing-jobs/{id}/artifacts/{kind}`：下载允许的产物；
- `GET /api/integrations/dify`：只返回连接/配置状态；
- `PUT /api/integrations/dify`：保存或更换本地工作流 API Key。

接口仅监听回环地址。文件名、路径和下载种类均由后台校验，不能接受任意本地路径。

## 12. 测试与验收

- 三种表单只显示各自需要的字段；
- 扫描 PDF 强制填写起止页和 N 等级；
- 同一 PDF 的不同页码范围能创建并完成不同任务；
- 完全相同的成功任务会提示复用，也能手动重新处理；
- 同名但内容不同的 PDF 不会复用旧结果；
- XMind 不调用 MinerU；普通/扫描 PDF 使用正确模式；
- Dify Key 不出现在读取接口、日志或错误中；
- Dify 失败后重试不会重新跑 MinerU；
- 最终 JSON 通过 Schema 1.0 后自动导入 SQLite；
- 待核验、重复冲突和空字段卡片均按既定后台规则展示；
- 后台关闭再启动后，任务和安全产物仍可恢复；
- 全链路使用去水印新扫描 PDF 的小页范围做真实验收，不复用旧 PDF 输出。

## 13. 范围边界

第一版仅供本机管理员使用，不增加普通用户账号、并行多租户、云存储或定时批处理。App 用户自行上传资料属于后续功能，但将复用本设计的 `SourceAdapter`、`ProcessingPipeline` 和任务 API，不直接暴露本地文件系统或 Dify Key。
