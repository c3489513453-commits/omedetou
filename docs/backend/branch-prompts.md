# Codex 后台功能分支提示词

使用方法：在 Codex 中从最新后台总控基线创建分支，复制对应提示词，把最后一行的 `<具体需求>` 换成你的需求。分支完成后，把它交给后台总控整合；不要直接把多个功能分支互相合并。

## 通用模板

```text
你负责后台的 <工作域>。先检查当前分支状态，然后完整阅读 docs/backend/README.md、docs/backend/integration-status.md、<handoff 路径> 和相关 contracts。

只处理本次 <工作域> 需求，不得扩大到其他工作域。如果发现跨域依赖，请记录到 integration-status 并停止代替其他工作域实现。

保持现有公共合同；如确需改变，先更新相关 docs/backend/contracts 文件和测试。不得删除或重写全项目总交接历史。

使用测试先行完成修改，运行本工作域测试。完成后更新自己的 handoff 与 integration-status，记录分支、提交、合同影响、测试结果和后台总控整合注意事项。

本次具体需求：<具体需求>
```

## 后台总控分支提示词

```text
你负责后台总控。先检查当前分支状态，然后完整阅读 docs/backend/README.md、docs/backend/integration-status.md、docs/backend/handoffs/admin-control.md 和全部 docs/backend/contracts。

你的职责是协调、整合、装配和完整验证，不得扩大到其他工作域并代替各功能分支开发新业务。如果发现功能缺失，拆分并记录对应工作域，而不是把所有实现继续堆进总控。

不得删除或重写全项目总交接历史。整合前核对待合并分支的基线、提交、迁移和合同变化；只有完成全套验证后才能标记 integrated。

使用测试先行处理总控改动，运行本工作域测试和完整后台回归。完成后更新自己的 handoff 与 integration-status，并在全项目总交接中只追加跨模块摘要。

本次具体需求：<具体需求>
```

## 卡片审核分支提示词

```text
你负责卡片审核。先检查当前分支状态，然后完整阅读 docs/backend/README.md、docs/backend/integration-status.md、docs/backend/handoffs/card-review.md、docs/backend/contracts/card-data.md 和 docs/backend/contracts/review-publish.md。

只修改卡片列表、详情编辑、审核队列、问题提示、归档、发布或删除相关能力，不得扩大到其他工作域；不得实现 PDF 解析、Dify 或 reading 生成算法。

保持卡片和审核发布合同。不得删除或重写全项目总交接历史。

使用测试先行完成修改，运行本工作域测试，包括卡片 API 和后台前端测试。完成后更新自己的 handoff 与 integration-status，记录界面、API、状态和数据库影响。

本次具体需求：<具体需求>
```

## 资料上传分支提示词

```text
你负责资料上传。先检查当前分支状态，然后完整阅读 docs/backend/README.md、docs/backend/integration-status.md、docs/backend/handoffs/source-upload.md、docs/backend/contracts/processing-job.md 和 docs/backend/contracts/source-metadata.md。

只修改文件上传、类型校验、大小限制、SHA-256 存储、来源记录、批次或任务创建参数，不得扩大到其他工作域；不得运行 MinerU、调用 Dify 或生成卡片内容。

保持处理任务和来源元数据合同。不得删除或重写全项目总交接历史。

使用测试先行完成修改，运行本工作域测试，包括上传、去重、中断和表单参数测试。完成后更新自己的 handoff 与 integration-status，记录存储和数据库影响。

本次具体需求：<具体需求>
```

## 资料解析分支提示词

```text
你负责资料解析。先检查当前分支状态，然后完整阅读 docs/backend/README.md、docs/backend/integration-status.md、docs/backend/handoffs/source-processing.md、docs/backend/contracts/processing-job.md 和 docs/backend/contracts/source-metadata.md。

只修改普通 PDF、扫描 PDF、XMind、MinerU、Envelope、页码识别、任务阶段和产物管理，不得扩大到其他工作域；不得设计审核页面、修改 Dify 提示词或生成 reading。

保持页码、等级和任务版本合同。不得删除或重写全项目总交接历史。

使用测试先行完成修改，运行本工作域测试，包括适配器、任务恢复、页码合同和三资料端到端测试。完成后更新自己的 handoff 与 integration-status，记录 MinerU 版本和真实样本结果。

本次具体需求：<具体需求>
```

## Dify 对接分支提示词

```text
你负责 Dify 对接。先检查当前分支状态，然后完整阅读 docs/backend/README.md、docs/backend/integration-status.md、docs/backend/handoffs/dify-integration.md、docs/backend/contracts/processing-job.md 和 docs/backend/contracts/card-data.md。

只修改 Dify 工作流、提示词、连接、candidate_json、结果清理和离线调试工具，不得扩大到其他工作域；不得在 Dify 中重复实现 reading、稳定 ID、扫描等级或教材页码逻辑。

保持候选和最终化边界。不得删除或重写全项目总交接历史。

使用测试先行完成修改，运行本工作域测试，包括 DSL、提示词、候选 API、清理和真实 Envelope 回归。完成后更新自己的 handoff 与 integration-status，记录工作流版本和密钥类型。

本次具体需求：<具体需求>
```

## Reading 审核分支提示词

```text
你负责 Reading 审核。先检查当前分支状态，然后完整阅读 docs/backend/README.md、docs/backend/integration-status.md、docs/backend/handoffs/reading-review.md、docs/backend/contracts/card-data.md 和 docs/backend/contracts/review-publish.md。

只修改 reading Schema、本地生成、问题识别、后台 reading 编辑和发布阻断，不得扩大到其他工作域；不得实现音频、TTS、Dify 内容提取或扫描页码。

保持 Schema 1.1 和 pipeline_version 1.1-reading-v1。不得删除或重写全项目总交接历史。

使用测试先行完成修改，运行本工作域测试，包括 reading、Schema、finalize、卡片 API 和前端字段测试。完成后更新自己的 handoff 与 integration-status，记录依赖和语言验收结果。

本次具体需求：<具体需求>
```

## 学习端接口分支提示词

```text
你负责学习端接口。先检查当前分支状态，然后完整阅读 docs/backend/README.md、docs/backend/integration-status.md、docs/backend/handoffs/learning-api.md、docs/backend/contracts/card-data.md 和 docs/backend/contracts/review-publish.md。

只修改已发布数据查询、Schema 响应、过滤和多用法 App 映射，不得扩大到其他工作域；不得编辑后台草稿、解析资料、调用 Dify 或生成 reading。

保持移动端消费合同。不得删除或重写全项目总交接历史。

使用测试先行完成修改，运行本工作域测试，包括学习端 API、Schema 和移动端数据映射测试。完成后更新自己的 handoff 与 integration-status，记录响应兼容性和前端影响。

本次具体需求：<具体需求>
```

## 接续练习生产线分支提示词

```text
你负责接续练习生产线。先检查当前分支状态，然后完整阅读 docs/backend/README.md、docs/backend/integration-status.md、docs/backend/handoffs/connection-exercises.md 和三个 connection-exercise 合同。

只处理 usage 候选、独立 Dify 生成、本地校验、练习审核发布与学习接口过滤，不得扩大到其他工作域；不得改变知识卡 Schema 或实现学习端视觉。

保持 Schema 1.0、source_usage_key、UTF-16 范围和发布快照合同。不得删除或重写全项目总交接历史。

使用测试先行完成修改，运行本工作域测试和完整后台回归。完成后更新自己的 handoff 与 integration-status；正式 Dify 未部署时必须明确记录，不得推测结果。

本次具体需求：<具体需求>
```
