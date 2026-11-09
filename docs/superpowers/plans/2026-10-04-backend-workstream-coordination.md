# Backend Workstream Coordination Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 建立后台内部共享文档、职责交接和可复制的分支启动提示词，使用户能在 Codex 中按功能创建分支，并由后台总控统一整合。

**Architecture:** 保留现有全项目总交接作为跨模块入口，在 `docs/backend/` 建立后台专用的合同、交接、整合状态和提示词体系。本阶段不移动生产代码；新增自动化文档合同测试，防止必需文件、职责边界和总交接入口在后续分支中丢失。

**Tech Stack:** Markdown、Python 3.12、pytest、Git

**Spec:** `docs/superpowers/specs/2026-10-04-backend-workstream-coordination-design.md`

## Global Constraints

- 必须保留 `docs/project-complete-handoff-2026-09-29.md` 及其已有历史内容。
- 后台详细记录进入 `docs/backend/`；全项目总交接只增加跨模块里程碑摘要和链接。
- 本阶段不得移动或重命名生产代码、Schema、数据库迁移或静态页面文件。
- 后台总控是唯一整合入口；功能分支不能宣称自己是可发布的完整后台。
- 共享合同有变化时，功能分支必须同时更新对应合同、handoff 和 `integration-status.md`。
- 用户只需操作一个最终后台管理页面，开发分支划分不能形成多个面向用户的后台入口。

## Review Focus

- 全项目总交接仍可被前端分支独立阅读：Task 4 测试必须确认文件保留且包含后台共享入口链接。
- 功能分支提示词遗漏禁止越界规则：Task 3 测试必须检查每个提示词包含职责、禁止事项、必读文档、测试和交接要求。
- 同一职责被分给两个 handoff：Task 2 测试必须确认七个工作域名称唯一并与目录一致。
- 后台合同与实现流水账混写：Task 2 测试必须检查合同文件包含稳定接口和变更规则，而不是分支进度字段。
- 未合并分支被误写为已整合：Task 1 测试必须要求状态看板使用受控状态值并记录基线、提交、依赖和验证。

---

### Task 1: 后台文档入口与整合状态

**Files:**
- Create: `tests/docs/test_backend_coordination_docs.py`
- Create: `docs/backend/README.md`
- Create: `docs/backend/integration-status.md`

**Interfaces:**
- Consumes: 设计文档中的两层交接和七个工作域名称。
- Produces: 后续所有后台分支共同读取的入口文件和状态记录格式。

- [ ] **Step 1: 编写入口与状态看板的失败测试**

在 `tests/docs/test_backend_coordination_docs.py` 新增 `test_backend_coordination_entrypoints()`：

- 断言 `docs/backend/README.md` 和 `docs/backend/integration-status.md` 存在；
- 断言 README 包含 `contracts/`、`handoffs/`、`branch-prompts.md` 和七个工作域；
- 断言状态看板包含 `planned`、`in_progress`、`ready_for_integration`、`integrated`、`blocked` 五个受控状态；
- 断言状态记录模板包含基线、分支、提交、依赖、验证和影响合同。

- [ ] **Step 2: 运行测试并确认因文件不存在而失败**

Run: `.venv\Scripts\python.exe -m pytest tests/docs/test_backend_coordination_docs.py::test_backend_coordination_entrypoints -q`

Expected: FAIL，原因是 `docs/backend/README.md` 尚不存在。

- [ ] **Step 3: 创建最小入口与状态看板**

`docs/backend/README.md` 必须说明阅读顺序、总交接与后台交接的关系、七个工作域及文档更新规则。

`docs/backend/integration-status.md` 必须提供一张当前状态表和一段可复制的状态记录模板；未验证的分支不得使用 `integrated`。

- [ ] **Step 4: 运行目标测试**

Run: `.venv\Scripts\python.exe -m pytest tests/docs/test_backend_coordination_docs.py::test_backend_coordination_entrypoints -q`

Expected: PASS。

- [ ] **Step 5: 提交**

```powershell
git add tests/docs/test_backend_coordination_docs.py docs/backend/README.md docs/backend/integration-status.md
git commit -m "docs: add backend coordination entrypoints"
```

### Task 2: 公共合同与职责交接文件

**Files:**
- Modify: `tests/docs/test_backend_coordination_docs.py`
- Create: `docs/backend/contracts/card-data.md`
- Create: `docs/backend/contracts/processing-job.md`
- Create: `docs/backend/contracts/review-publish.md`
- Create: `docs/backend/contracts/source-metadata.md`
- Create: `docs/backend/handoffs/admin-control.md`
- Create: `docs/backend/handoffs/card-review.md`
- Create: `docs/backend/handoffs/source-upload.md`
- Create: `docs/backend/handoffs/source-processing.md`
- Create: `docs/backend/handoffs/dify-integration.md`
- Create: `docs/backend/handoffs/reading-review.md`
- Create: `docs/backend/handoffs/learning-api.md`

**Interfaces:**
- Consumes: `docs/backend/README.md` 中的工作域名称和阅读顺序。
- Produces: 功能分支的稳定输入输出合同和单一职责交接入口。

- [ ] **Step 1: 编写合同与 handoff 完整性的失败测试**

新增 `test_backend_contracts_and_handoffs_are_complete()`：

- 精确检查四个合同和七个 handoff 文件；
- 检查每个合同包含“稳定合同”“兼容规则”“变更流程”；
- 检查每个 handoff 包含“负责范围”“不负责”“当前实现”“验证方式”“未完成事项”“交接要求”；
- 检查七个 handoff 的一级标题各自唯一。

- [ ] **Step 2: 运行测试并确认缺少文件导致失败**

Run: `.venv\Scripts\python.exe -m pytest tests/docs/test_backend_coordination_docs.py::test_backend_contracts_and_handoffs_are_complete -q`

Expected: FAIL，并列出缺失的合同或 handoff。

- [ ] **Step 3: 从现有总交接提取当前有效合同**

四个合同只记录当前有效规则和权威文件链接：

- `card-data.md`：Schema 1.1、reading、多用法与稳定 ID；
- `processing-job.md`：三种资料、任务指纹、`1.1-reading-v1`、重试和产物；
- `review-publish.md`：问题状态、审核队列、归档、发布阻断和学习端可见条件；
- `source-metadata.md`：资料类型、N 等级、PDF 页序号、教材印刷页码和来源显示。

- [ ] **Step 4: 为七个工作域创建当前状态 handoff**

每份 handoff 只提取与本职责有关的当前状态，并链接到总交接的历史章节；不得完整复制历史流水账。`admin-control.md` 额外说明只有总控能够宣布完整后台可发布。

- [ ] **Step 5: 运行目标测试**

Run: `.venv\Scripts\python.exe -m pytest tests/docs/test_backend_coordination_docs.py::test_backend_contracts_and_handoffs_are_complete -q`

Expected: PASS。

- [ ] **Step 6: 提交**

```powershell
git add tests/docs/test_backend_coordination_docs.py docs/backend/contracts docs/backend/handoffs
git commit -m "docs: split backend contracts and handoffs"
```

### Task 3: Codex 分支启动提示词

**Files:**
- Modify: `tests/docs/test_backend_coordination_docs.py`
- Create: `docs/backend/branch-prompts.md`

**Interfaces:**
- Consumes: 七个 handoff 路径、四个公共合同和状态看板格式。
- Produces: 用户可直接复制到 Codex 新分支的七套提示词。

- [ ] **Step 1: 编写提示词合同的失败测试**

新增 `test_branch_prompts_define_safe_work_boundaries()`：

- 检查七个工作域各有一个提示词；
- 每个提示词必须包含对应 handoff 路径；
- 每个提示词必须要求先读 `docs/backend/README.md` 和相关合同；
- 每个提示词必须包含“不得扩大到其他工作域”“先检查当前分支状态”“更新自己的 handoff 与 integration-status”“运行本工作域测试”；
- 每个提示词必须说明不得删除或重写全项目总交接历史。

- [ ] **Step 2: 运行测试并确认文件不存在而失败**

Run: `.venv\Scripts\python.exe -m pytest tests/docs/test_backend_coordination_docs.py::test_branch_prompts_define_safe_work_boundaries -q`

Expected: FAIL，原因是 `docs/backend/branch-prompts.md` 不存在。

- [ ] **Step 3: 编写一个通用模板和七个预填模板**

通用模板包含这些可替换项：`<工作域>`、`<具体需求>`、`<目标分支>`、`<允许修改的目录>`、`<必须运行的测试>`。

七个预填模板分别对应：后台总控、卡片审核、资料上传、资料解析、Dify 对接、Reading 审核、学习端接口。提示词使用面向用户的中文，不要求用户理解 Git 内部术语；分支代理自行检查和报告 Git 状态。

- [ ] **Step 4: 运行目标测试**

Run: `.venv\Scripts\python.exe -m pytest tests/docs/test_backend_coordination_docs.py::test_branch_prompts_define_safe_work_boundaries -q`

Expected: PASS。

- [ ] **Step 5: 提交**

```powershell
git add tests/docs/test_backend_coordination_docs.py docs/backend/branch-prompts.md
git commit -m "docs: add backend branch prompt templates"
```

### Task 4: 全项目总交接保留与后台入口链接

**Files:**
- Modify: `tests/docs/test_backend_coordination_docs.py`
- Modify: `docs/project-complete-handoff-2026-09-29.md`
- Modify: `docs/backend/integration-status.md`

**Interfaces:**
- Consumes: Tasks 1–3 创建的后台共享文档。
- Produces: 前端和其他分支继续使用的全项目入口，以及后台文档拆分完成记录。

- [ ] **Step 1: 编写总交接保留规则的失败测试**

新增 `test_global_handoff_links_to_backend_coordination_without_losing_history()`：

- 断言全项目总交接仍存在；
- 断言原有一级标题“日语语法卡项目完整交接说明”和第 1–25 章标题仍存在；
- 断言新增“后台分支协作入口”并链接 `docs/backend/README.md`、`integration-status.md` 和 `branch-prompts.md`；
- 断言摘要明确详细后台记录以后进入 `docs/backend/handoffs/`。

- [ ] **Step 2: 运行测试并确认因入口摘要缺失而失败**

Run: `.venv\Scripts\python.exe -m pytest tests/docs/test_backend_coordination_docs.py::test_global_handoff_links_to_backend_coordination_without_losing_history -q`

Expected: FAIL，原因是总交接尚未包含后台协作入口。

- [ ] **Step 3: 只追加后台协作入口摘要**

不得删除、压缩或重排原有历史章节。摘要记录设计提交、后台共享目录、前端继续阅读总交接的规则，以及各后台功能分支的详细信息入口。

- [ ] **Step 4: 将文档体系状态标记为已整合**

在 `integration-status.md` 中将“后台协作文档体系”标为 `integrated`，写入基线、提交和验证命令；其他实际功能分支按真实状态填写，不得为了表格完整而写成已整合。

- [ ] **Step 5: 运行完整验证**

Run: `.venv\Scripts\python.exe -m pytest tests/docs/test_backend_coordination_docs.py -q`

Expected: 所有后台协作文档测试 PASS。

Run: `.venv\Scripts\python.exe -m pytest -q`

Expected: 项目完整 Python 测试无失败。

Run: `node --test frontend/tests/*.test.js`

Expected: 前端测试无失败。

Run: `git diff --check`

Expected: 退出码 0；允许 Windows LF/CRLF 提示。

- [ ] **Step 6: 提交**

```powershell
git add tests/docs/test_backend_coordination_docs.py docs/backend/integration-status.md docs/project-complete-handoff-2026-09-29.md
git commit -m "docs: publish backend workstream entrypoint"
```
