# 拼图奖励学习页改版 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 把拼图奖励页改造成带月内学习天数、可滑动星期带、长方形拼图以及日期—拼图双向联动的移动端页面。

**Architecture:** 后台从既有练习题完成记录与拼图奖励记录聚合月内每日明细，通过现有学习 API 增量返回。前端新增纯函数周模型，拼图组件只负责结构渲染，`app.js` 只维护月份、星期和选择状态并绑定交互。

**Tech Stack:** FastAPI、SQLAlchemy 2、无框架 ES Modules、Node `node:test`、Python `pytest`、CSS Custom Properties

**Spec:** `docs/superpowers/specs/2026-10-09-puzzle-rewards-page-redesign.md`

## Global Constraints

- 继续复用现有 App 外壳、三项底部导航和正式相对学习 API。
- 不修改 Grammar Card Schema 1.2、Connection Exercise Schema 1.0、奖励规则或正式后台数据。
- 不新增数据库表；按上海自然日聚合既有记录。
- 当前月未获得块不得泄露原图；过去月未集齐不得辨认原图。
- 拼图显示比例通过单一 CSS 令牌控制，现有正方形素材不得被拉伸。
- 覆盖 375px、390px、430px，并保留安全区域、44×44px 点击区、键盘和 reduced-motion 支持。
- 实施后先让用户验收；不合并 `main`、不发布、不修改正式后台数据。

## Review Focus

- 月份边界附近的 UTC 时间必须归入正确的上海自然日；Task 1 增加跨日聚合测试。
- 同一天两种练习与多题完成必须分别计数且不重复；Task 1 增加混合会话测试。
- 跨月星期中的邻月日期不得被选择或算入本月；Task 2 增加跨月周测试。
- 未集齐历史月必须不可辨认原图，同时仍可使用日期交互；Task 3 增加遮蔽结构测试。
- 快速切月或旧异步响应不得覆盖新页面；Task 4 增加 stale generation 控制器测试。

---

### Task 1: 扩展拼图学习 API 的每日明细

**Files:**
- Modify: `src/omedetou_admin/api/learning.py`
- Modify: `tests/admin/test_puzzle_learning_api.py`
- Modify: `docs/frontend/frontend-data-contract.md`

**Interfaces:**
- Consumes: `PracticeSession.practice_type`、`PracticeSessionItem.completed_at`、`PuzzleReward.local_date/piece_id`。
- Produces: `_puzzle_payload()` 的月内 `learning_days_total`、扩展 `calendar[]` 与 `pieces[].acquired_date`。

- [ ] **Step 1: 写失败测试**

在 `test_puzzle_learning_api.py` 增加：

- `test_puzzle_payload_counts_only_requested_month_learning_days`
- `test_puzzle_payload_aggregates_daily_practice_counts_in_shanghai`
- `test_puzzle_payload_maps_reward_date_to_piece`

断言 `calendar[]` 包含 `date/day/mark/meaning_completed/connection_completed/piece_id`，并覆盖 UTC 跨上海日期与同日混合练习。

- [ ] **Step 2: 运行测试并确认失败**

Run: `.venv-admin\Scripts\python.exe -m pytest tests/admin/test_puzzle_learning_api.py -q`

Expected: 新断言因每日统计字段缺失和学习天数跨月计算而失败。

- [ ] **Step 3: 最小实现 API 聚合**

在 `learning.py` 中增加 `_daily_practice_counts(session, user_id, year_month) -> dict[date, dict[str, int]]`，按 `PracticeSessionItem.completed_at.astimezone(SHANGHAI)` 聚合 `meaning` 和 `connection`；扩展 `_puzzle_payload()` 输出并修正月内学习日计数。

- [ ] **Step 4: 运行定向测试并确认通过**

Run: `.venv-admin\Scripts\python.exe -m pytest tests/admin/test_puzzle_learning_api.py tests/admin/test_practice_api.py -q`

Expected: 全部通过。

- [ ] **Step 5: 更新数据合同并提交**

Run: `git diff --check`

Expected: 退出码 0。

Commit: `feat: expose daily puzzle learning details`

### Task 2: 建立星期带纯状态模型

**Files:**
- Create: `frontend/lib/puzzle-week.js`
- Create: `frontend/tests/puzzle-week.test.js`

**Interfaces:**
- Consumes: `yearMonth: string`、`today: YYYY-MM-DD`、`selectedDate?: string`。
- Produces: `buildPuzzleWeekState({ yearMonth, today, anchorDate })`、`shiftPuzzleWeek(state, direction)`、`weekForDate(yearMonth, date)`。

- [ ] **Step 1: 写失败测试**

覆盖周一至周日、当前月默认今天周、过去月默认月末周、跨月日期禁用、当前月禁止未来周、日期定位和左右移动。

- [ ] **Step 2: 运行测试并确认失败**

Run: `node --test frontend/tests/puzzle-week.test.js`

Expected: 模块不存在或导出缺失。

- [ ] **Step 3: 最小实现纯函数**

使用本地 `Date` 的明确年月日构造和 ISO 日期格式化；返回冻结对象，日期项包含 `date/day/inMonth/isToday/disabled`。

- [ ] **Step 4: 运行测试并确认通过**

Run: `node --test frontend/tests/puzzle-week.test.js`

Expected: 全部通过。

- [ ] **Step 5: 提交**

Commit: `feat: add puzzle weekly timeline model`

### Task 3: 重构拼图页面结构与视觉状态

**Files:**
- Modify: `frontend/data/puzzle-rewards.js`
- Modify: `frontend/components/puzzle-rewards.js`
- Modify: `frontend/styles/app.css`
- Modify: `frontend/tests/puzzle-rewards.test.js`
- Modify: `frontend/tests/layout-contract.test.js`

**Interfaces:**
- Consumes: Task 1 的扩展月份响应与 Task 2 的星期状态。
- Produces: `normalizePuzzleRewards(payload)`、`renderPuzzleRewards(data, viewState)`；稳定 `data-puzzle-date`、`data-puzzle-piece`、`data-action` hooks。

- [ ] **Step 1: 写失败测试**

覆盖顶部“学习日”、品牌文字、渐隐分隔线、七日星期带、今天小点、选择态、当前月凹凸块、长方形比例令牌、未获得块遮蔽、历史完整月、历史未完成强遮蔽、覆盖月历、每日摘要和可访问属性。

- [ ] **Step 2: 运行测试并确认失败**

Run: `node --test frontend/tests/puzzle-rewards.test.js frontend/tests/layout-contract.test.js`

Expected: 新结构与样式断言失败。

- [ ] **Step 3: 实现标准化、模板和样式**

保留现有加载／失败／未开放文案；使用 `--puzzle-display-ratio`，历史图使用 `master_url`，当前月使用拼图块；不创建新 App 外壳或导航。

- [ ] **Step 4: 运行定向测试并确认通过**

Run: `node --test frontend/tests/puzzle-rewards.test.js frontend/tests/layout-contract.test.js`

Expected: 全部通过。

- [ ] **Step 5: 提交**

Commit: `feat: redesign puzzle rewards page`

### Task 4: 接入星期滑动与日期—拼图双向联动

**Files:**
- Modify: `frontend/app.js`
- Modify: `frontend/tests/app-controller.test.js`
- Modify: `frontend/tests/puzzle-rewards.test.js`

**Interfaces:**
- Consumes: Task 2 周模型与 Task 3 DOM hooks。
- Produces: 拼图页局部状态 `{ month, week, selectedDate }` 及点击、Pointer Events、方向键、Escape、空白取消行为。

- [ ] **Step 1: 写失败测试**

覆盖日期选择抬起对应块、拼图选择跳转到日期周、无奖励日期只显示摘要、空白取消、切周／切月取消、左右滑动、Escape、旧异步响应不覆盖新月份。

- [ ] **Step 2: 运行测试并确认失败**

Run: `node --test frontend/tests/app-controller.test.js frontend/tests/puzzle-rewards.test.js`

Expected: 新交互断言失败。

- [ ] **Step 3: 最小实现控制器绑定**

将拼图状态限制在 `createAppController()` 生命周期内；每次渲染重新绑定，不修改公共路由和底部导航高度。

- [ ] **Step 4: 运行定向测试并确认通过**

Run: `node --test frontend/tests/app-controller.test.js frontend/tests/puzzle-rewards.test.js`

Expected: 全部通过。

- [ ] **Step 5: 提交**

Commit: `feat: link puzzle dates and rewards`

### Task 5: 文档、完整回归与产品浏览器验收

**Files:**
- Modify: `docs/frontend/frontend-status.md`
- Modify: `docs/frontend/frontend-design-system.md`
- Modify: `docs/frontend/features/puzzle-rewards.md`
- Modify: `docs/project-complete-handoff-2026-09-29.md`
- Create: `design-qa.md`

**Interfaces:**
- Consumes: Tasks 1–4 的实现、测试结果与正式本机 API。
- Produces: 可审计的状态文档、设计 QA 和浏览器验收记录。

- [ ] **Step 1: 运行完整自动测试**

Run: `.venv-admin\Scripts\python.exe -m pytest tests -q`

Expected: 0 failed；准确记录通过数、子测试和警告。

Run: `node --test frontend/tests/*.test.js`

Expected: 0 failed；若开发服务器测试受沙箱端口权限影响，单独列出并在允许本地套接字的环境重跑。

- [ ] **Step 2: 产品浏览器验收**

从 `#/learning` 点击底部“拼图奖励”，使用正式 API 检查当前月、已完成过去月、未完成过去月、未开放状态；验证滑周、双向选择、取消选择、底部导航和控制台。

- [ ] **Step 3: 响应式验收**

依次设置 375px、390px、430px 视口，记录布局、点击区域、长文字、安全区域和底栏状态。没有真实 iPhone Safari 证据时记录“未验收”。

- [ ] **Step 4: 设计 QA**

比较用户参考图与同尺寸实现截图，生成 `design-qa.md`；修复所有 P0/P1/P2，最终写 `final result: passed`。参考图中的人物照片和英文导航不属于复刻范围。

- [ ] **Step 5: 更新专项与总交接文档**

准确记录日期、功能、工作树、分支、基线、HEAD、修改文件、API、测试、浏览器尺寸、未完成、风险、提交／合并／发布状态。

- [ ] **Step 6: 最终验证并提交**

Run: `git diff --check`

Expected: 退出码 0。

Commit: `docs: record puzzle page redesign verification`
