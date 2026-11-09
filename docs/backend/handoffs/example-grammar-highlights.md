# 例句语法高亮工作域交接

## 负责范围

Dify surface 候选合同、后台唯一定位、UTF-16 范围校验、Schema 1.2、人工编辑、发布阻断和学习端高亮字段。

## 不负责

不修改移动端粉红色与下划线视觉，不根据语法标题猜测，不生成 reading，不自动改写旧发布快照。

## 当前实现

分支 `feat/example-grammar-highlights` 从 `main@c5a8870` 创建，已由后台总控通过 `3f4969b` 合入 `main`。Dify 输出 `grammar_matches[].surfaces`；`omedetou_cards.highlights` 生成并验证正式范围；Schema、草稿、版本、发布快照和学习 API 已升级到 1.2。数据库无需新增列，任务版本为 `1.2-highlights-v1`。

## 验证方式

运行完整 Python、后台 Node、PowerShell 合同测试和 `git diff --check`；另需把仓库 DSL 同步到正式 Dify 应用后，用普通 PDF、XMind、扫描 PDF 各跑一次真实资料。

## 后台总控整合与真实验证（2026-10-05）

- 分支经审查后由 `3f4969b` 合入 `main`；审查补丁 `7c74661` 只修正 MinerU PowerShell 测试漏传必填内容哈希，没有重新实现高亮。
- Docker Desktop 4.93.0 已恢复，原本地 Dify 数据和正式应用 `39bb53ef-fd88-4b9a-ae9b-71b1cdcdb428` 保留完好。仓库 DSL 已覆盖导入并正式发布为 **#8**，End 节点继续输出 `candidate_json`。
- 普通 PDF 真实任务 11：管线 `1.2-highlights-v1`，Schema 1.2，6 张卡，0 个问题，状态 `completed`；例句可见多个独立 grammar group。
- XMind 真实任务 12：管线 `1.2-highlights-v1`，导入 9 张卡，其中 8 张正式卡、1 张复核候选；9 个高亮范围，高亮复核问题 0；实测存在同一 group 对应多个范围，证明分离语法合同生效。任务因既有 reading 问题为 `waiting_review`，不能绕过人工复核。
- 扫描 PDF 真实任务 13：PDF 页序号 99–101、N2，管线 `1.2-highlights-v1`，导入 9 张卡，其中 6 张正式卡、3 张复核候选；7 个高亮范围，高亮复核问题 0。OCR、教材印刷页和 reading 疑点仍按旧规则进入人工复核，未被高亮流程掩盖。
- 合并后完整回归：Python `190 passed, 20 subtests passed`；后台 Node `26 passed`；9 个 PowerShell 合同与 MinerU 安装测试通过。
- 旧 1.0/1.1 发布快照没有自动升级或猜测高亮；学习 API 只接受 1.2，旧数据必须人工复核并重新发布。

## 未完成事项

移动端尚未接入 Schema 1.2。三条真实链路已经验证管线、Schema、UTF-16 范围生成和复核分流，但输出内容仍需由用户逐卡进行语言审核；任务 12、13 不得因技术验证通过而视为内容已验收。旧 1.1 已发布卡仍需人工补充高亮并重新发布。

## 交接要求

后台总控合并后应重跑完整回归，确认 Dify End 节点仍输出 `candidate_json`，再发布 Dify 工作流。移动端只消费 UTF-16 ranges；本分支不得自行合并到 `main`。

前端总控接入时必须同时阅读 `docs/frontend/handoffs/example-grammar-highlights.md`。移动端工作树当前未提交的 `docs/frontend/features/card-learning.md` 仍保留早期的 Unicode code point 候选建议，并把正式版本写为 Schema 1.1；这两处都已被正式 Schema 1.2 合同取代，整合时必须更新，不能沿用旧描述。
