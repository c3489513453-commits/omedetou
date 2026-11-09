# Card Editor UX Fixes Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 让拆分出的卡片在保存后保持可见，并让人工高亮能够即时、准确地发现和修正输入错误。

**Architecture:** 保持现有拆卡 API 和权威高亮校验不变，只在后台前端增加拆分结果链接和高亮编辑辅助。前端使用与后端一致的 UTF-16 半开区间语义生成实际片段和逐行诊断。

**Tech Stack:** 原生 JavaScript、Node test runner、FastAPI/pytest（回归验证）

**Spec:** `docs/superpowers/specs/2026-10-23-card-editor-ux-fixes-design.md`

## Global Constraints

- 不修改 Schema 1.2、Dify、解析、reading、学习端接口或数据库结构。
- 不放宽后端高亮发布校验。
- 修改只存在于 `fix/card-editor-ux-fixes`，验收前不合并 `main`。

## Review Focus

- UTF-16 中含 emoji／扩展字符时，自动片段不得按 Unicode code point 错位。
- 空范围、越界、倒序、重叠和 surface 不一致必须给出具体提示而不是抛异常。
- group 从 0 开始连续；同组不连续出现时应提示。
- 拆分为多张新卡时，每个新 ID 都必须有可点击入口且不得刷新丢失当前画面。
- 没有发生拆分时仍应刷新并展示最新服务端状态。

---

### Task 1: 高亮输入辅助与即时诊断

**Files:**
- Modify: `src/omedetou_admin/static/components.js`
- Modify: `src/omedetou_admin/static/app.js`
- Test: `frontend/tests/admin-ui.test.js`

**Interfaces:**
- Produces: `validateHighlightRows(ja, rows)` 的预览 HTML/诊断结果，以及卡片详情页的实时预览更新行为。

- [x] **Step 1: 写失败的 Node 测试**

覆盖截图句子：`9–12` 自动得到 `あれば`、`17–21` 自动得到 `あります`；重复首字符时提示实际片段；组号 `0,2` 提示必须连续；emoji 使用 UTF-16 范围。

- [x] **Step 2: 运行测试确认失败**

Run: `node --test frontend/tests/admin-ui.test.js`
Expected: 新断言 FAIL。

- [x] **Step 3: 实现辅助函数和事件绑定**

起止位置变化时自动填 surface；任一高亮字段或日文例句变化时，仅重绘当前 usage 的预览与逐行错误。

- [x] **Step 4: 运行 Node 测试确认通过**

Run: `node --test frontend/tests/admin-ui.test.js`
Expected: PASS。

### Task 2: 拆卡保存结果保持可见

**Files:**
- Modify: `src/omedetou_admin/static/app.js`
- Modify: `src/omedetou_admin/static/styles.css`
- Test: `frontend/tests/admin-ui.test.js`

**Interfaces:**
- Consumes: split-draft 响应的 `created_card_ids`。
- Produces: 不刷新当前画面的成功提示及 `#/cards/{id}` 新卡链接。

- [x] **Step 1: 写失败的 Node 测试**

断言 created IDs 非空时不调用 reload，并生成每个新卡链接；空数组时保留原刷新行为。

- [x] **Step 2: 运行测试确认失败**

Run: `node --test frontend/tests/admin-ui.test.js`
Expected: 新断言 FAIL。

- [x] **Step 3: 实现拆分结果提示**

在 `#message` 中安全生成链接，保留当前画面；仅普通保存写 notice 后刷新。

- [x] **Step 4: 运行 Node 测试确认通过**

Run: `node --test frontend/tests/admin-ui.test.js`
Expected: PASS。

### Task 3: 回归、交接与独立验收实例

**Files:**
- Modify: `docs/backend/handoffs/card-review.md`
- Modify: `docs/backend/integration-status.md`
- Modify: `docs/project-complete-handoff-2026-09-29.md`

**Interfaces:**
- Produces: `ready_for_integration` 交接和独立验收地址。

- [x] **Step 1: 运行完整回归**

Run: `.venv-admin\\Scripts\\python.exe -m pytest tests -q`
Run: `node --test frontend/tests/*.test.js`
Run: `git diff --check`

- [x] **Step 2: 更新三处交接**

记录根因、页面变化、测试、无真实资料调用、分支与提交、独立端口和未合并状态。

- [x] **Step 3: 复制正式运行数据到工作树验收目录**

只复制数据库、上传/输出和必要配置，不写回正式运行目录；确认验收进程使用工作树源码和副本数据。

- [x] **Step 4: 启动独立端口并验证**

验证 health、静态脚本来自分支、正式 8766 未受影响；向用户提供可见 URL。

- [x] **Step 5: 提交并保留分支等待用户验收**

不得合并 `main`，状态保持 `ready_for_integration`。
