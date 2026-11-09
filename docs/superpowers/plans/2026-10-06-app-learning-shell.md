# App Learning Shell Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the minimal three-tab App shell, persistent shared JLPT level, learning home, placeholders, and level-filtered immersive grammar-card route.

**Architecture:** Keep the existing framework-free ES Modules app. Extract hash routing and learning-scope persistence into pure modules, render public pages through reusable shell components, and adapt the existing card controller to consume shared scope without changing Schema 1.2 or card rendering internals.

**Tech Stack:** Browser ES Modules, HTML/CSS, Node.js built-in test runner, existing development proxy.

**Spec:** `docs/superpowers/specs/2026-10-06-app-learning-shell-design.md`

## Global Constraints

- Default and invalid stored levels resolve to `N3`.
- Valid levels are exactly `N1` through `N5`; the selection uses one shared localStorage key.
- Bottom navigation order is 拼图奖励、学习、我的; 学习 is the default route.
- `#/learning/cards` hides bottom navigation and preserves the existing card viewport.
- Product code continues to use `GET /api/learning/cards` and Grammar Card Schema 1.2.
- Filtering is client-side with `source.level`; no backend or Schema changes.
- Meaning practice, rewards, and profile remain explicit placeholders.
- Existing knowledge-card components, readings, highlights, swipe behavior, and tests remain intact.

## Review Focus

- Missing or throwing localStorage must still start at N3 and allow in-memory changes.
- Unknown hashes must not strand the user on a blank page; they must normalize to learning.
- Cards with missing or unrelated `source.level` must never leak into the selected deck.
- Returning to the same level restores a valid card position, while changing level starts from its own position.
- Repeated route renders must not attach duplicate global listeners or trigger duplicate API requests.

---

### Task 1: Shared learning scope and hash routing

**Files:**
- Create: `frontend/lib/learning-scope.js`
- Create: `frontend/lib/app-router.js`
- Create: `frontend/tests/learning-scope.test.js`
- Create: `frontend/tests/app-router.test.js`

**Interfaces:**
- Produces: `VALID_LEVELS`, `DEFAULT_LEVEL`, `createLearningScope({ storage })`, `resolveRoute(hash)`, `navigateTo(route, locationLike)`.
- Consumes: browser-compatible storage and location-shaped objects supplied by callers.

- [ ] **Step 1: Write failing scope tests** for N3 default, valid restoration, invalid fallback, write failure, and one storage key.
- [ ] **Step 2: Run `node --test frontend/tests/learning-scope.test.js`** and confirm failure because the module is missing.
- [ ] **Step 3: Implement the minimal learning-scope module** with `getLevel()`, `setLevel(level)`, and `subscribe(listener)`.
- [ ] **Step 4: Run the scope tests** and confirm they pass.
- [ ] **Step 5: Write failing router tests** for known routes, empty/unknown fallback, and hash navigation.
- [ ] **Step 6: Run `node --test frontend/tests/app-router.test.js`** and confirm failure because the module is missing.
- [ ] **Step 7: Implement the minimal hash router helpers.**
- [ ] **Step 8: Run both Task 1 test files and the full frontend suite.**
- [ ] **Step 9: Commit with `feat: add shared learning scope and routing`.**

### Task 2: Public App shell and learning home

**Files:**
- Create: `frontend/components/app-shell.js`
- Create: `frontend/components/learning-home.js`
- Create: `frontend/components/placeholder-page.js`
- Create: `frontend/tests/app-shell.test.js`
- Modify: `frontend/components/icons.js`
- Modify: `frontend/styles/app.css`

**Interfaces:**
- Consumes: resolved route, current level, `VALID_LEVELS`, and action attributes handled by the controller.
- Produces: `renderAppShell(content, { route })`, `renderLearningHome({ level })`, and `renderPlaceholderPage({ title, description })`.

- [ ] **Step 1: Write failing component tests** for nav order, selected nav item, N1–N5 controls, two learning entries, and three placeholder variants.
- [ ] **Step 2: Run `node --test frontend/tests/app-shell.test.js`** and confirm failure because components are missing.
- [ ] **Step 3: Implement semantic HTML renderers and required linear icons.**
- [ ] **Step 4: Add minimal responsive shell, navigation, safe-area, learning-home, and placeholder styles without changing card component selectors.**
- [ ] **Step 5: Run component tests and the full frontend suite.**
- [ ] **Step 6: Commit with `feat: add app shell and learning home`.**

### Task 3: Route controller and level-filtered card integration

**Files:**
- Modify: `frontend/app.js`
- Modify: `frontend/components/page-shell.js`
- Modify: `frontend/components/top-bar.js`
- Create: `frontend/tests/app-controller.test.js`
- Modify: `frontend/tests/page-shell.test.js`
- Modify: `frontend/tests/learning-cards.test.js`

**Interfaces:**
- Consumes: Task 1 routing/scope APIs, Task 2 renderers, existing `loadLearningCards()`, `normalizeDocument()`, and card navigation helpers.
- Produces: one idempotent App controller that loads cards once, filters display cards by `card.source.level`, retains per-level indices, and binds route/page actions.

- [ ] **Step 1: Write failing controller tests** for default learning route, level changes, placeholders, cards route without bottom nav, level filtering, empty states, exit navigation, per-level position, retry, and listener idempotence.
- [ ] **Step 2: Run `node --test frontend/tests/app-controller.test.js frontend/tests/page-shell.test.js frontend/tests/learning-cards.test.js`** and confirm expected failures.
- [ ] **Step 3: Refactor `app.js` into an exported `createAppController()` plus browser bootstrap while preserving existing swipe/panel behavior.**
- [ ] **Step 4: Make the card page accept exit and disabled-category actions; keep its markup and sizing otherwise unchanged.**
- [ ] **Step 5: Run targeted tests and the full frontend suite.**
- [ ] **Step 6: Commit with `feat: connect grammar cards to app learning shell`.**

### Task 4: Documentation and complete verification

**Files:**
- Modify: `frontend/README.md`
- Create: `docs/frontend/features/app-learning-shell.md`
- Modify: `docs/frontend/handoffs/app-shell-learning-scope.md`
- Modify: `docs/project-complete-handoff-2026-09-29.md`

**Interfaces:**
- Consumes: verified routes, commands, behaviors, and final commit IDs from Tasks 1–3.
- Produces: operator instructions and an evidence-based handoff that distinguishes designed, implemented, tested, committed, merged, and published states.

- [ ] **Step 1: Update frontend usage documentation** with routes, default N3, persistence, dev-server command, and current placeholders.
- [ ] **Step 2: Add the feature status document** with scope, files, tests, risks, and explicit non-goals.
- [ ] **Step 3: Update the handoff documents** with the actual branch, HEAD, test evidence, device evidence, merge status, and remaining work.
- [ ] **Step 4: Run `node --test frontend/tests/*.test.js`.**
- [ ] **Step 5: Run `.venv-admin\Scripts\python.exe -m pytest tests -q`.**
- [ ] **Step 6: Run `git diff --check`.**
- [ ] **Step 7: Commit with `docs: hand off app learning shell`.**
