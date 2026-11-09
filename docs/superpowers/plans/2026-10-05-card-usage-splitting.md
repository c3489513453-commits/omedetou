# Independent Usage Card Splitting Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 允许管理员独立修改每个用法卡的语法标题、reading 和变体，并在保存时将不同共享字段的用法原子拆成标准独立卡片。

**Architecture:** 保持 Schema 1.2 和 Dify 输出不变，在卡片审核 API 增加拆分感知的草稿保存边界。服务端按 grammar、reading、variants 分组 usages，保留第一组的原 ID，其余组使用现有稳定 ID 规则新建卡片；前端只负责提交各编辑卡的独立值。

**Tech Stack:** Python 3.12、FastAPI、SQLAlchemy 2、SQLite、原生 JavaScript、pytest、Node test runner

**Spec:** `docs/superpowers/specs/2026-10-05-card-usage-splitting-design.md`

## Global Constraints

- 不修改 Dify 提取逻辑、Grammar Card Schema 1.2 或学习 API 响应结构。
- 原卡的第一个剩余 usage 所在组保留原 ID；其余组使用 `build_card_id`。
- 新 ID 冲突、版本冲突或非法请求必须整体回滚。
- 已发布原卡的 `published_payload` 在拆分草稿保存时保持不变；新卡不自动发布。
- 不添加数据库列或迁移；使用现有 Card、CardVersion、ReviewIssue 和批次关联。

## Review Focus

- 新卡 ID 与已有卡冲突时返回 409，原卡版本和草稿不变。
- 请求重复、遗漏或越界 usage 索引时拒绝整次写入。
- 三个及以上 usage 中有相同也有不同共享字段时，分组和顺序稳定。
- 已发布卡拆分后旧学习端快照继续可用，直到人工分别发布。
- reading 或 highlight 非法的拆分新卡进入 `has_issues`，不会被自动放行。

---

### Task 1: 拆分请求和服务事务

**Files:**
- Modify: `src/omedetou_admin/schemas.py`
- Modify: `src/omedetou_admin/card_service.py`
- Modify: `src/omedetou_admin/api/cards.py`
- Test: `tests/admin/test_cards_api.py`
- Test: `tests/admin/test_import_versions.py`

**Interfaces:**
- Consumes: 现有 `build_card_id`、`Card`、`CardVersion`、`ReviewIssue` 和 `expected_version` 乐观并发规则。
- Produces: `UsageCardDraft`、`SplitDraftUpdate`、`CardService.save_split_draft(card_id, update) -> dict` 和 `PUT /api/cards/{card_id}/split-draft`。

- [x] **Step 1: 编写失败的服务与 API 测试**

增加测试，断言：相同共享字段不拆分；第二个标题改为 `～得ない` 时原卡和新卡各保留一个 usage；来源与批次被继承；新 ID 冲突、版本冲突和非法索引不部分写入；已发布快照不变。

- [x] **Step 2: 运行定向测试并确认因端点和服务缺失而失败**

Run: `.venv\\Scripts\\python.exe -m pytest tests/admin/test_cards_api.py tests/admin/test_import_versions.py -q`

Expected: FAIL，缺少 split-draft 路由或方法。

- [x] **Step 3: 实现请求模型和 `save_split_draft`**

`UsageCardDraft` 固定包含 `usage_index: int`、`grammar: str`、`reading: str`、`variants: list[str]`、`usage: dict[str, Any]`。`SplitDraftUpdate` 包含 `expected_version: int` 和非空 `cards: list[UsageCardDraft]`。服务端验证索引精确覆盖当前要保留的 usages，按规范化三元组分组，在一次事务中更新原卡并创建新卡。

- [x] **Step 4: 实现 `PUT /api/cards/{card_id}/split-draft` 错误映射**

`VersionConflict` 和新 ID 冲突返回 409；结构或索引错误返回 422；成功响应包含 `card`、`created_card_ids` 和 `split_count`。

- [x] **Step 5: 运行定向测试并确认通过**

Run: `.venv\\Scripts\\python.exe -m pytest tests/admin/test_cards_api.py tests/admin/test_import_versions.py -q`

Expected: PASS。

- [x] **Step 6: 提交**

```powershell
git add src/omedetou_admin/schemas.py src/omedetou_admin/card_service.py src/omedetou_admin/api/cards.py tests/admin/test_cards_api.py tests/admin/test_import_versions.py
git commit -m "feat: split independently edited card usages"
```

### Task 2: 取消界面联动并接入拆分保存

**Files:**
- Modify: `src/omedetou_admin/static/app.js`
- Modify: `src/omedetou_admin/static/components.js`
- Test: `frontend/tests/admin-ui.test.js`

**Interfaces:**
- Consumes: Task 1 的 `PUT /api/cards/{card_id}/split-draft` 和响应字段。
- Produces: 独立的知识卡编辑值和拆分成功提示。

- [x] **Step 1: 编写失败的 Node 测试**

断言页面不再注册 `data-shared-field` 同步监听；提交时对每个 `.usage-editor-card` 读取独立 grammar、reading、variants 和 usage；调用 split-draft 端点；返回新 ID 时显示拆分数量。

- [x] **Step 2: 运行 Node 测试并确认预期失败**

Run: `node --test frontend/tests/admin-ui.test.js`

Expected: FAIL，现有代码仍同步字段且只提交第一张。

- [x] **Step 3: 修改编辑器标记与提交逻辑**

移除 `data-shared-field`；每张卡的标题和 reading 预览仅跟随本卡输入；提交 `SplitDraftUpdate`；成功后保留列表查询上下文并刷新原卡。

- [x] **Step 4: 运行 Node 测试并确认通过**

Run: `node --test frontend/tests/admin-ui.test.js`

Expected: PASS。

- [x] **Step 5: 提交**

```powershell
git add src/omedetou_admin/static/app.js src/omedetou_admin/static/components.js frontend/tests/admin-ui.test.js
git commit -m "feat: edit usage card identities independently"
```

### Task 3: 整体回归与统一交接

**Files:**
- Modify: `docs/backend/handoffs/card-review.md`
- Modify: `docs/backend/integration-status.md`
- Modify: `docs/project-complete-handoff-2026-09-29.md`

**Interfaces:**
- Consumes: Tasks 1–2 的最终行为和真实测试输出。
- Produces: 后台总控可整合的 `ready_for_integration` 记录。

- [x] **Step 1: 运行完整验证**

Run: `.venv\\Scripts\\python.exe -m pytest tests -q`

Expected: 无失败。

Run: `node --test frontend/tests/*.test.js`

Expected: 无失败。

Run: `git diff --check`

Expected: 退出码 0，允许 Windows LF/CRLF 提示。

- [x] **Step 2: 更新卡片审核 handoff**

记录修改文件、原子拆分规则、ID 冲突、已发布快照、页面行为、测试结果、真实资料是否使用、未完成项、风险、分支和提交。

- [x] **Step 3: 更新整合看板和总交接末尾摘要**

状态写为 `ready_for_integration`，不得写 `integrated`；记录基线 `main@cfed3d0`、分支 `feat/card-usage-splitting`、真实提交、测试和整合注意事项。

- [x] **Step 4: 运行文档合同测试和最终状态检查**

Run: `.venv\\Scripts\\python.exe -m pytest tests/docs/test_backend_coordination_docs.py -q`

Expected: PASS。

Run: `git status --short --branch`

Expected: 仅包含本任务待提交的交接文档。

- [x] **Step 5: 提交**

```powershell
git add docs/backend/handoffs/card-review.md docs/backend/integration-status.md docs/project-complete-handoff-2026-09-29.md docs/superpowers/plans/2026-10-05-card-usage-splitting.md
git commit -m "docs: hand off independent usage card splitting"
```
