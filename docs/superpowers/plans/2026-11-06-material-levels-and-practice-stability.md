# Material levels and practice stability Implementation Plan

> **For agentic workers:** Use superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 修复答题闪屏、让长含义选项单屏显示，并支持逐份上传材料的可选等级、后续修改和移除。

**Architecture:** 新增教材与源文件的独立材料关联，保存稳定标识、等级、版本和移除时间。学习接口投影材料等级，保留卡片 ID、题目、音频和学习历史；移除仅撤去该教材中这份材料的可学习内容。接续答题只更新当前卡片的反馈节点，含义布局先满足选项自然高度。

**Tech Stack:** FastAPI / SQLAlchemy / Alembic / 原生 JavaScript / CSS / pytest / node:test / Chromium。

**Spec:** 本聊天 2026-11-06 最新修改意见；既有教材合同 `docs/backend/contracts/textbooks.md`。

## Global Constraints

- 保留工作区其它改动，不提交、合并或发布。
- 一批上传只选一个 N1–N5 等级，也可不选；未归档内容包含在任意等级练习中。
- 补改等级不重建卡片、接续和音频，不清空学习记录、不重开轮次。
- 材料移除必须校验拥有者和版本，不删除其它教材共享的原始文件；后台仍可追溯。
- 实际删除验收使用隔离测试账号、测试教材。

## Review Focus

- 跨用户共享同一文件，移除及等级修改不能影响另一用户。
- 旧页面迟到提交：版本冲突返回 409，不能覆盖新选择。
- 生成任务进行中：暂不允许更改或移除，避免晚到结果恢复被移除内容。
- 移除已学内容：教材总量更新，历史背诵数保留，轮次不增加。
- 短屏、长答案、重复点击：不产生内滚动条、入场闪烁或重复事件。

### Task 1: 稳定练习反馈

**Files:** `frontend/components/connection-practice.js`, `frontend/app.js`, `frontend/styles/app.css`, `frontend/tests/connection-learning.test.js`。

- [x] 增加反馈节点更新测试，先确认失败。
- [x] 实现 `updateConnectionFeedback(root, state)`，同题答题与保存期间不替换卡片；含义选项使用自然高度。
- [x] 运行前端专项，并在 Chromium 检查同一卡片节点、无重复点击和长选项尺寸。

### Task 2: 材料等级与移除后端

**Files:** 新建 `src/omedetou_admin/textbook_materials.py`、迁移 `0017_textbook_materials.py`、`tests/admin/test_textbook_materials.py`；调整模型、教材/学习/练习/综合接口及自动调度。

**Interfaces:** 上传接收 `material_level`（空或 N1–N5）；历史返回 `id, level, version, busy`。PATCH/DELETE `.../{book}/materials/{material}` 使用 `expected_version`，PATCH 接收 `level`（可 null）。

- [x] 先写等级、身份隔离、版本冲突、移除后学习不可见但历史仍保留的失败测试。
- [x] 新建材料关联并回填历史关联；有效等级使用关联投影；历史未手工归档的私人材料作为未归档内容。
- [x] 实现拥有者修改/移除，重算教材等级，移除旧轮次任务但保留已学历史。
- [x] 更新未归档等级筛选，运行后端专项与完整回归。

### Task 3: 材料管理界面与交接

**Files:** `frontend/data/textbooks.js`, `frontend/lib/textbook-preview.js`, `frontend/styles/textbook-preview.css`，相关前端测试、合同及交接。

- [x] 增加客户端表单/材料操作测试，确认失败。
- [x] 上传封面下增加本次等级；历史逐行补改等级和移除，提示移除影响，忙碌期间防止重复操作。
- [x] 运行完整前端测试及隔离真实 API 浏览器操作，验证等级聚合、跨等级未归档内容、移除和刷新。
- [x] 更新合同和交接，必要时备份并重启本机服务；比对原有学习表保持不变。

## 完成记录与裁定

- 历史私人上传此前没有材料等级选择，因此迁移关联按未归档处理，符合用户最新“未选择等级随任意等级练习”规则；不改原始卡片或任何学习记录。旧API省略新字段保留兼容。
- 移除在材料服务事务中直接更新该教材待学单元，无需改写综合答题接口；轮次及已学历史保留。
- 新发现并修复辅助会话漏补题、迟到目录轮询覆盖两项问题，均先复现失败再通过测试，独立审查复核无阻塞。
- 前端570通过；后端631通过及20子测试通过，恢复材料专项4通过；真实浏览器6卡6接续12音频验证。启用0017后原39表仅迁移版本变化。交接见 `docs/backend/handoffs/material-levels-and-practice-stability-2026-11-06.md`。
