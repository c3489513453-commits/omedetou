# 语法含义四选一练习 Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** 在现有学习端中新增可独立运行的 N1–N5 语法含义四选一练习，并通过“答错—完整知识卡复习—同题重答”闭环完成每个用法。

**Architecture:** 继续使用 `GET /api/learning/cards` 和现有 Schema 1.2 标准化层；练习组题与会话转换分别放在无 DOM 的纯函数模块中，页面只负责渲染状态和转发用户动作。复习阶段直接复用现有 `renderGrammarCard()`，N1–N5 入口可先完整展示，但正式运行不注入模拟卡片；合成等级数据只存在于自动化测试。

**Tech Stack:** 原生 ES modules、HTML/CSS、Node.js 内置测试运行器、现有无依赖开发服务器

**Spec:** `docs/superpowers/specs/2026-10-06-grammar-meaning-practice-design.md`

## Global Constraints

- 正式数据只能来自相对路径 `GET /api/learning/cards` 返回的 Grammar Card Schema 1.2 已发布卡片。
- 不修改 Grammar Card Schema 1.2，不新增数据库表或练习结果 API。
- 题目标识固定为 `card_id + usage_index`；正确含义使用发布文本，不由前端改写。
- N1–N5 入口可以在数据不足时保持可见，但产品运行时不得回退到模拟卡片。
- 完整复习内容必须复用现有 `frontend/components/grammar-card.js`。
- 第一版只维护当前页面内存会话，不承诺刷新恢复、长期记录或跨设备同步。
- 不在本分支实现 App 底部导航、公共学习首页、奖励卡、错题本或个人统计。
- 保留当前主工作树中已有的交接文档修改和未跟踪 PSD，不覆盖或提交无关文件。

## Review Focus

- 同一卡片有多个 usage 时，每个 usage 都必须保留正确的 `parent_id` 和 `usage_index`，不能串答案。
- 规范化后相同的含义只能出现一次；空白差异不能制造伪干扰项。
- 快速重复点击只能产生一次状态转换，不能跳题或重复增加次数。
- 普通重新渲染不能重新抽取干扰项、重排选项或重置作答阶段。
- 会话开始后卡片集合变化不得改变本轮固定题目；单题数据异常只能跳过该题。

---

### Task 1: 练习题构建与干扰项选择

**Files:**
- Create: `frontend/lib/meaning-practice-deck.js`
- Create: `frontend/tests/meaning-practice-deck.test.js`

**Interfaces:**
- Consumes: `normalizeDocument()` 产生的展示卡数组，其中每项含 `parent_id`、`usage_index`、`source.level` 和单个 usage。
- Produces: `buildPracticeDeck(cards, level, { random }) -> { level, questions, skipped }`；每个 question 包含稳定 `id`、原卡引用、正确含义和冻结的四个 option。

- [ ] **Step 1: 为等级筛选、usage 身份和正确答案写失败测试**

  断言只收录指定等级、一个 usage 形成一道题、题目标识由 `parent_id + usage_index` 构成，正确答案逐字等于该 usage 的 `meaning`。

- [ ] **Step 2: 运行定向测试并确认因模块不存在而失败**

  Run: `node --test frontend/tests/meaning-practice-deck.test.js`
  Expected: FAIL with module-not-found.

- [ ] **Step 3: 实现候选展开、等级筛选与含义规范化**

  在 `meaning-practice-deck.js` 导出 `normalizeMeaning(value)` 和 `buildPracticeDeck(cards, level, { random = Math.random } = {})`；规范化只用于唯一性判断，展示继续保留原始发布文本。

- [ ] **Step 4: 为同等级优先、跨等级补足和全库不足写失败测试**

  断言三个干扰项先取同等级其他 usage，不足时从其他等级补足；全库仍不足四个唯一含义时跳过并记录 `insufficient_unique_meanings`。

- [ ] **Step 5: 实现确定性可注入的抽取和洗牌**

  每道题冻结原三个干扰含义和当前阶段选项；测试通过注入 `random` 固定结果，产品代码使用 `Math.random`。

- [ ] **Step 6: 为非法等级、空标题、空含义和重复含义写测试并完成过滤**

  `skipped` 至少记录题目标识与原因；不得用重复项或空字符串补齐四项。

- [ ] **Step 7: 运行题库构建测试**

  Run: `node --test frontend/tests/meaning-practice-deck.test.js`
  Expected: PASS.

- [ ] **Step 8: Commit**

  ```bash
  git add frontend/lib/meaning-practice-deck.js frontend/tests/meaning-practice-deck.test.js
  git commit -m "feat: build grammar meaning practice deck"
  ```

### Task 2: 单题与整轮会话状态机

**Files:**
- Create: `frontend/lib/meaning-practice-session.js`
- Create: `frontend/tests/meaning-practice-session.test.js`

**Interfaces:**
- Consumes: Task 1 的 `{ level, questions, skipped }`。
- Produces: `createPracticeSession(deck)`, `answerCurrentQuestion(session, optionId)`, `resumeCurrentQuestion(session, { random })`, `restartPracticeSession(deck)`；返回新的冻结状态对象，不原地修改。

- [ ] **Step 1: 为初始状态和首次答对写失败测试**

  初始 phase 为 `question`、次数为 0；首次答对立即完成当前题并进入下一题，最后一题则进入 `complete`。

- [ ] **Step 2: 运行定向测试并确认失败**

  Run: `node --test frontend/tests/meaning-practice-session.test.js`
  Expected: FAIL with module-not-found.

- [ ] **Step 3: 实现不可变会话结构和首次答对转换**

  完成进度只依据 `completedQuestionIds`；题目清单在 session 创建时冻结。

- [ ] **Step 4: 为第 1–3 次答错、曾错后答对和第 4 次强制复习写失败测试**

  覆盖错误选项可重复点击、选项位置不变、曾答错后答对进入 `review`，第四次无论答案都进入 `review`。

- [ ] **Step 5: 实现 `answerCurrentQuestion()` 的单次原子转换**

  状态包含 `attemptCount`、`hadWrongAnswer` 和 `isAnswerPending` 边界；无效 option、非 question 阶段或 pending 状态不改变会话。

- [ ] **Step 6: 为复习返回同题、重置阶段和重新洗牌写失败测试**

  断言 `resumeCurrentQuestion()` 保留题目标识和原干扰项，只重置次数、错误标记并重新排列选项。

- [ ] **Step 7: 实现复习循环、整轮完成与重新开始**

  复习后再次错误继续使用相同规则；`restartPracticeSession()` 从同一固定 deck 创建全新进度。

- [ ] **Step 8: 运行状态机测试**

  Run: `node --test frontend/tests/meaning-practice-session.test.js`
  Expected: PASS.

- [ ] **Step 9: Commit**

  ```bash
  git add frontend/lib/meaning-practice-session.js frontend/tests/meaning-practice-session.test.js
  git commit -m "feat: add meaning practice session state machine"
  ```

### Task 3: 练习页面渲染组件

**Files:**
- Create: `frontend/components/meaning-practice.js`
- Create: `frontend/tests/meaning-practice-render.test.js`
- Modify: `frontend/components/page-shell.js`
- Modify: `frontend/styles/app.css`

**Interfaces:**
- Consumes: Task 2 的会话状态和现有 `renderGrammarCard(card)`。
- Produces: `renderLevelSelection(levels)`, `renderMeaningQuestion(session)`, `renderMeaningReview(session)`, `renderMeaningComplete(session)`, `renderPracticeStatus(message, options)`。

- [ ] **Step 1: 为 N1–N5 入口和含义题页面写失败测试**

  断言五个入口始终可见，题目显示等级、完成数、grammar、reading 和恰好四个 option；不把完整知识卡内容提前输出。

- [ ] **Step 2: 运行渲染测试并确认失败**

  Run: `node --test frontend/tests/meaning-practice-render.test.js`
  Expected: FAIL with module-not-found.

- [ ] **Step 3: 实现选择页和答题页语义标记**

  按钮携带 `data-level` 或 `data-option-id`；反馈使用可访问的 status/alert，所有发布文本经过 HTML 转义。

- [ ] **Step 4: 为 review 和 complete 状态写失败测试**

  review 必须包含现有完整知识卡输出和“继续练习这个语法”；complete 显示等级、完成数量、“重新开始”和“返回等级选择”。

- [ ] **Step 5: 复用 `renderGrammarCard()` 实现复习页和完成页**

  不复制含义、接续、搭配、例句、注意或高亮的字段渲染逻辑。

- [ ] **Step 6: 为加载失败、等级为空和内容不足状态写测试并实现**

  区分 API 加载失败、所选等级没有卡片、存在卡片但无法产生四个唯一选项，并提供重试或返回入口。

- [ ] **Step 7: 添加移动端低保真布局**

  复用现有 token、安全区和 320–430px 边界；视觉只达到稳定可操作，不在本任务定义全局 App 高保真。

- [ ] **Step 8: 运行渲染及现有知识卡测试**

  Run: `node --test frontend/tests/meaning-practice-render.test.js frontend/tests/grammar-card.test.js frontend/tests/layout-contract.test.js`
  Expected: PASS.

- [ ] **Step 9: Commit**

  ```bash
  git add frontend/components/meaning-practice.js frontend/components/page-shell.js frontend/styles/app.css frontend/tests/meaning-practice-render.test.js
  git commit -m "feat: render grammar meaning practice states"
  ```

### Task 4: 独立练习入口与浏览器交互

**Files:**
- Create: `frontend/meaning-practice.html`
- Create: `frontend/meaning-practice-app.js`
- Create: `frontend/tests/meaning-practice-app.test.js`
- Modify: `frontend/dev-server.mjs`
- Modify: `frontend/README.md`

**Interfaces:**
- Consumes: `loadLearningCards()`, Task 1 题库构建器、Task 2 状态机和 Task 3 渲染器。
- Produces: 可通过 `/frontend/meaning-practice.html` 独立操作的第一版练习；未来公共学习首页只需传入等级并替换入口，不改状态机。

- [ ] **Step 1: 为启动加载、等级点击和页面状态切换写失败测试**

  测试通过导出的 controller 或事件适配函数验证，不依赖第三方 DOM 库。

- [ ] **Step 2: 运行应用测试并确认失败**

  Run: `node --test frontend/tests/meaning-practice-app.test.js`
  Expected: FAIL with module-not-found.

- [ ] **Step 3: 实现应用控制器和独立 HTML 入口**

  启动只加载一次正式卡片；选择等级时构建固定 deck；普通 render 只消费当前 session，不重新组题。

- [ ] **Step 4: 实现作答锁和事件委托**

  一次点击同步锁定本次选择，渲染完成后才允许下一次；快速重复事件不能调用状态机两次。

- [ ] **Step 5: 实现继续复习、重新开始、返回等级选择和失败重试**

  返回选择页视为放弃当前会话；不写 localStorage、sessionStorage 或后端。

- [ ] **Step 6: 验证开发服务器可以提供新入口和 API 代理**

  Run: `node --test frontend/tests/dev-server.test.js frontend/tests/meaning-practice-app.test.js`
  Expected: PASS.

- [ ] **Step 7: Commit**

  ```bash
  git add frontend/meaning-practice.html frontend/meaning-practice-app.js frontend/tests/meaning-practice-app.test.js frontend/dev-server.mjs frontend/README.md
  git commit -m "feat: add standalone grammar meaning practice"
  ```

### Task 5: 全量回归、真实等级验收与交接

**Files:**
- Modify: `docs/project-complete-handoff-2026-09-29.md`
- Create: `docs/frontend/features/grammar-meaning-practice.md`

**Interfaces:**
- Consumes: Tasks 1–4 的实现、测试结果和正式学习 API 数据。
- Produces: 自动化证据、真实操作记录和可供下一分支继续工作的交接说明。

- [ ] **Step 1: 运行完整前端测试**

  Run: `npm test --prefix frontend`
  Expected: all tests PASS, including the existing 65-test baseline and new practice tests.

- [ ] **Step 2: 运行项目 Python 回归**

  Run: `.venv-admin\Scripts\python.exe -m pytest tests -q`
  Expected: PASS; do not use bare `pytest -q`, which would collect vendored Dify tests.

- [ ] **Step 3: 检查差异卫生**

  Run: `git diff --check`
  Expected: no output. Confirm the existing unrelated PSD remains untracked and is not staged.

- [ ] **Step 4: 使用正式 API 做真实浏览器验收**

  启动现有后台与 `frontend/dev-server.mjs`，选择一个实际有足够唯一含义的等级，完成首次答对、错后答对进入复习、继续同题、第四次强制复习和整轮完成。

- [ ] **Step 5: 记录受真实数据限制的验收结论**

  在 `docs/frontend/features/grammar-meaning-practice.md` 记录等级、API 卡片数、可练习题数、跳过题目及原因、人工干扰项检查和未能完成的步骤。若当前没有任何等级满足四个唯一含义，只能写“自动化验证通过、真实非空验收受数据阻塞”，不得声称完整验收。

- [ ] **Step 6: 追加最大交接文档**

  只在 `docs/project-complete-handoff-2026-09-29.md` 末尾追加本功能摘要，写明分支、HEAD、提交、测试、真实验收、未完成的公共 App 导航、高保真视觉、奖励卡和长期记录；保留文件中进入本任务前已有的修改。

- [ ] **Step 7: 最终提交**

  ```bash
  git add docs/frontend/features/grammar-meaning-practice.md docs/project-complete-handoff-2026-09-29.md
  git commit -m "docs: hand off grammar meaning practice"
  ```

