# 统一资料任务记录

管理端资料解析页合并来源批次列表；功能与验证详见 [合并交接](../handoffs/unified-processing-records-2026-11-06.md)。

`GET /api/processing-records`只读，支持来源（local/user）、用户ID、教材ID、显示状态、资料类型、搜索和分页。上传归属以教材／任务关系为准；文件缓存按内容共享不构成用户归属。独立JSON／历史批次和未完成接收／失败上传审计也列入，不隐藏没有批次的失败任务。原JSON导入和解析任务API不变。

返回稳定记录ID、原任务ID、显示及原始状态、教材与用户、每个导入批次的卡片／问题数、材料版本及允许操作；筛选选项不局限当前页。`has_running`来自全部记录，便于筛选后仍持续感知其它任务结束。状态变动刷新保留表单及筛选，旧查询不得覆盖新查询。

本地批次删除继续使用`DELETE /api/import-batches/{id}`，拒绝私人范围和正在生产的批次。备份包含卡片及派生接续、音频元数据，清理本批记录，不删除共享原文件。私人材料使用管理端`DELETE /api/textbooks/{book}/materials/{material}`，必须提交`expected_version`；409表示过期或处理进行中，404表示记录不可用。先备份再软移除，保留学习历史和原始资料；不再通过旧批次API硬删除私人内容。

所有接口仅在现有管理端本机访问边界内开放，无新增公开学习API或迁移。


## 2026-11-06 输入检查与可见记录

默认（含筛选／分页）不返回 deleted 批次及全部批次已删除的job，数据库审计和备份保留。已移除用户材料历史仍按原规则显示，无批次的失败／活动任务不被误过滤。

任务行新增 `input_check`（decision/reason_code/message/policy_version/source_sha256），`can_review_input`。输入拒绝／待核对投影状态分别为 `input_rejected`／`input_review`，不提供通用重试或完整恢复绕过。待核对在本机管理员界面通过 POST `/api/processing-jobs/{id}/input-review` 提交 `{decision:"allow"|"reject",source_sha256}`，仅匹配当前待核对源SHA时可执行，状态原子认领防止重复审核；审批记录保存在 `result_summary.input_check_override`。原文从既有管理员 artifacts/intermediate 入口查看，客户端不能设置Dify审批标记。
