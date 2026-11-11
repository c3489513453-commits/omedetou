# 后台协作入口

2026-11-11 新解析资料的考试信息已保存，但后台漏了展示；已补只读次数/出处，见 [考试字段展示验收](handoffs/exam-evidence-display-2026-11-11.md)。

2026-11-11 补音频批量结果与旧材料解析问题的显示分离：见 [验收与原因](handoffs/audio-batch-feedback-2026-11-11.md)。本次9个音频任务及文件实际均成功，未重新生成或改写正式内容。

2026-11-10 当前解析、按类型发布、卡片音频绑定及每日学习规则，先读 [最新规则与验收](handoffs/learning-policy-and-pipeline-2026-11-10.md)。历史“必须补齐全部题型才能发布”的说明已被替代。

这里是后台相关功能分支的共同入口。用户最终仍使用一个后台管理页面；本目录只划分开发职责，不创建多个产品后台。

全项目背景、前端可见的数据变化和历史进度继续查阅 `docs/project-complete-handoff-2026-09-29.md`。后台实现细节在本目录维护。

## 阅读顺序

1. 本文件；
2. `integration-status.md`，确认当前整合基线和依赖；
3. `contracts/` 中与任务有关的稳定合同；
4. `handoffs/` 中对应工作域的交接；
5. `branch-prompts.md` 中对应的 Codex 分支提示词。

## 工作域

| 工作域 | 主要职责 | 交接文件 |
| --- | --- | --- |
| 后台总控 | 应用装配、导航、整合和完整验证 | `handoffs/admin-control.md` |
| 卡片审核 | 列表、详情编辑、审核、发布和删除 | `handoffs/card-review.md` |
| 资料上传 | 文件保存、去重、来源和任务创建参数 | `handoffs/source-upload.md` |
| 资料解析 | PDF、扫描 PDF、XMind、MinerU 和任务阶段 | `handoffs/source-processing.md` |
| Dify 对接 | 工作流、提示词、候选结果和连接 | `handoffs/dify-integration.md` |
| Reading 审核 | reading 生成、问题识别和发布校验 | `handoffs/reading-review.md` |
| 学习端接口 | 已发布数据和 App 响应合同 | `handoffs/learning-api.md` |
| 例句语法高亮 | Dify 片段、UTF-16 范围、人工审核与发布贯通 | `handoffs/example-grammar-highlights.md` |
| 接续练习生产线 | usage 候选、独立生成、审核发布、过期过滤 | `handoffs/connection-exercises.md` |

## 目录职责

- `contracts/`：分支之间必须共同遵守的稳定输入输出。
- 学习端接入以 `contracts/learning-api.md` 为准；卡片字段以 `contracts/card-data.md` 为准。
- 教材目录、私人上传、选择和计划参见 `contracts/textbooks.md`；正常学习端不使用本地书架示例数据。
- `handoffs/`：每个工作域的当前实现、验证和未完成事项。
- 逐语法诊断、卡片校验标准、分阶段修复及依赖更新见 `handoffs/grammar-workflow-workbench-2026-11-06.md`。
- 后续统一生产/整体发布与标题读音修订见 `handoffs/unified-grammar-release-2026-11-06.md`。
- `branch-prompts.md`：创建 Codex 功能分支时可直接复制的提示词。
- `integration-status.md`：唯一的后台整合状态看板。

## 更新规则

- 功能分支只更新自己的 handoff；改变公共数据或接口时同步更新相关合同。
- 每次完成工作都要更新 `integration-status.md`，记录基线、提交、依赖和验证。
- 未经后台总控合并并完成完整验证，不得把功能分支标记为 `integrated`。
- 全项目总交接保留全部历史，只追加跨模块里程碑摘要和本目录链接。
- Git 分支不会自动同步；共享文档必须提交，其他分支合并新的总控基线后才能读取。

- [语法分环节校验、预览与重新生成（2026-11-10）](handoffs/workflow-resource-controls-2026-11-10.md)

- [教材内语法管理布局与考试出处提取（2026-11-10）](handoffs/workflow-management-exam-evidence-2026-11-10.md)

- [卡片发布必需音频与批量音频修复（2026-11-10）](handoffs/card-audio-required-2026-11-10.md)
