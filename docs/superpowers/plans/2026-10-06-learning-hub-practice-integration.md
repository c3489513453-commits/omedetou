# Learning Hub Practice Integration Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Extend the pastoral learning home with a blurred route-aware navigation background and a three-entry left-one/right-two layout, then embed the completed meaning practice using the shared N1–N5 level without a second level selection.

**Architecture:** Bring the tested meaning-practice implementation from `main@c07215d` into the isolated App-shell branch, then add an optional embedded mode to its existing controller. The App controller remains the owner of routing, shared level, and loaded published cards; the practice controller remains the owner of deck/session transitions. Route-themed shell classes let the learning illustration continue under a translucent navigation surface without changing other top-level pages.

**Tech Stack:** Browser ES Modules, semantic HTML, CSS, Node built-in test runner, Hash routing, Grammar Card Schema 1.2.

**Spec:** `docs/superpowers/specs/2026-10-06-learning-hub-practice-integration-design.md`

## Global Constraints

- Do not modify Grammar Card Schema 1.2, backend API, SQLite, Dify, or publishing rules.
- Product data comes only from relative `GET /api/learning/cards`; do not fall back to snapshots.
- Keep `meaning-practice-deck.js` and `meaning-practice-session.js` behavior unless a shared-start test proves a minimal change is required.
- Keep the standalone `/frontend/meaning-practice.html` level-selection workflow working.
- Embedded practice must not show a second N1–N5 selector and must return to `#/learning`.
- Connection practice remains an explicit “即将开放” placeholder.
- Do not merge the feature branch back to `main` without separate authorization.

## Review Focus

- A saved but invalid shared level must still normalize to N3 before practice starts; Task 2 adds this controller-boundary test.
- Navigating away while practice data is loading must not allow a stale practice view to overwrite the new route; Task 3 adds a stale-render test.
- An API response with no cards for the selected level must show the existing level-specific empty state, not level selection; Task 2 adds this test.
- Browsers without `backdrop-filter` must retain readable navigation through the translucent fallback color; Task 4 verifies computed fallback styles and contrast.
- Re-entering meaning practice after leaving must create a fresh session for the current shared level; Task 3 adds the route re-entry test.

---

### Task 1: Integrate the Tested Meaning-Practice Baseline

**Files:**
- Merge from: `main@c07215d`
- Preserve: existing App-shell files and pastoral assets on `feat/app-learning-shell`
- Add from main: `frontend/components/meaning-practice.js`, `frontend/lib/meaning-practice-deck.js`, `frontend/lib/meaning-practice-session.js`, `frontend/meaning-practice-app.js`, `frontend/meaning-practice.html`, related tests and feature handoff
- Resolve shared modifications: `frontend/app.js`, `frontend/styles/app.css`, `frontend/components/page-shell.js`, `frontend/components/top-bar.js`, `frontend/README.md`, handoff documents

**Interfaces:**
- Consumes: tested standalone practice at `main@c07215d`
- Produces: current branch containing both pastoral App shell and standalone meaning practice, with no behavioral integration yet

- [ ] **Step 1: Record the two branch heads and verify both worktrees are clean enough for a merge**

Run: `git status --short; git rev-parse HEAD; git rev-parse main`
Expected: App-shell worktree clean; exact heads recorded.

- [ ] **Step 2: Merge `main` into the feature branch without changing `main`**

Run: `git merge --no-ff main`
Expected: merge commit or explicit conflicts only in shared files.

- [ ] **Step 3: Resolve conflicts by preserving both products**

Keep the App shell/router/shared level/pastoral assets from the feature branch and the complete practice components, controller, styles, tests, and docs from `main`. Do not resolve by deleting either feature.

- [ ] **Step 4: Run the complete frontend baseline**

Run: `node --test frontend/tests/*.test.js`
Expected: all imported meaning-practice and App-shell tests pass.

- [ ] **Step 5: Commit conflict resolution if Git did not create the merge commit automatically**

Commit: `merge: integrate meaning practice baseline`

### Task 2: Add Shared-Level Embedded Practice Mode

**Files:**
- Modify: `frontend/meaning-practice-app.js`
- Modify: `frontend/components/meaning-practice.js`
- Test: `frontend/tests/meaning-practice-app.test.js`
- Test: `frontend/tests/meaning-practice-render.test.js`

**Interfaces:**
- Consumes: `createMeaningPracticeController({ loadCards, random, onChange, schedule })`
- Produces: `createMeaningPracticeController({ ..., initialLevel = null })`; embedded mode publishes practice/empty/error states directly and publishes `{ kind: "exit" }` for the existing `chooseLevel()` intent

- [ ] **Step 1: Write failing controller tests**

Add tests proving: `initialLevel: "N2"` loads and starts N2 without `level-selection`; no N2 cards publishes `empty-level`; invalid `initialLevel` normalizes to N3; `chooseLevel()` publishes `exit` in embedded mode while standalone mode still publishes `level-selection`.

- [ ] **Step 2: Run targeted tests and confirm RED**

Run: `node --test frontend/tests/meaning-practice-app.test.js frontend/tests/meaning-practice-render.test.js`
Expected: failures for missing `initialLevel` and embedded exit behavior.

- [ ] **Step 3: Implement optional embedded mode**

Validate the optional level against N1–N5, default invalid embedded input to N3, and call the existing level/deck path immediately after cards load. Keep standalone `start()` behavior unchanged when no initial level is supplied.

- [ ] **Step 4: Adjust embedded return copy without changing standalone rendering**

Allow `renderPracticeView(view, { embedded = false } = {})` to render “返回学习首页” for embedded completion/status returns while preserving standalone “返回等级选择”.

- [ ] **Step 5: Run targeted and full tests**

Run: `node --test frontend/tests/meaning-practice-app.test.js frontend/tests/meaning-practice-render.test.js && node --test frontend/tests/*.test.js`
Expected: all pass.

- [ ] **Step 6: Commit**

Commit: `feat: start meaning practice from shared level`

### Task 3: Mount Meaning and Connection Practice Routes

**Files:**
- Modify: `frontend/app.js`
- Modify: `frontend/lib/app-router.js`
- Test: `frontend/tests/app-controller.test.js`
- Test: `frontend/tests/app-router.test.js`

**Interfaces:**
- Consumes: shared scope `scope.getLevel()`, embedded practice controller from Task 2, existing `routeTo(route)`
- Produces: `connection-practice` route; App-owned embedded practice lifecycle; exit navigation to `learning`

- [ ] **Step 1: Write failing routing and controller tests**

Assert `#/learning/connection-practice` resolves canonically; entering `meaning-practice` passes the current shared level; practice `exit` navigates to learning; a resolved load from an abandoned route cannot overwrite the current page; leaving and re-entering creates a fresh controller using the latest level.

- [ ] **Step 2: Run targeted tests and confirm RED**

Run: `node --test frontend/tests/app-router.test.js frontend/tests/app-controller.test.js`
Expected: missing route and embedded mount failures.

- [ ] **Step 3: Add the connection-practice route**

Extend the existing route table with `"connection-practice": "#/learning/connection-practice"` and render the public placeholder page for that route.

- [ ] **Step 4: Add App-owned practice mounting**

Instantiate the practice controller with `initialLevel: scope.getLevel()`, reuse the App's successful card loader, render embedded practice states, bind existing practice actions, and guard callbacks with a route/render generation token.

- [ ] **Step 5: Run targeted and full tests**

Run: `node --test frontend/tests/app-router.test.js frontend/tests/app-controller.test.js && node --test frontend/tests/*.test.js`
Expected: all pass.

- [ ] **Step 6: Commit**

Commit: `feat: embed meaning practice in app routing`

### Task 4: Build the Continuous Background and Three-Entry Layout

**Files:**
- Modify: `frontend/components/app-shell.js`
- Modify: `frontend/components/learning-home.js`
- Modify: `frontend/styles/app.css`
- Test: `frontend/tests/app-shell.test.js`
- Update: `docs/frontend/design-qa-learning-pasture.md`

**Interfaces:**
- Consumes: route name, existing pastoral background and sheep assets, three route names `cards`, `meaning-practice`, `connection-practice`
- Produces: route class `app-shell--route-${route}`; learning shell continuous background; left-one/right-two action grid

- [ ] **Step 1: Write failing component tests**

Assert the learning shell exposes its route theme class; learning home renders the three action routes once each; action ordering is knowledge card, meaning practice, connection practice; explanatory copy remains absent.

- [ ] **Step 2: Run component tests and confirm RED**

Run: `node --test frontend/tests/app-shell.test.js`
Expected: failures for route class and missing connection-practice action.

- [ ] **Step 3: Implement route-themed shell and action markup**

Move the learning background responsibility to the route-themed shell, keep learning content transparent, and render the semantic left-one/right-two button structure.

- [ ] **Step 4: Implement visual layout**

Use deep green for the two-row knowledge button, dusty pink for meaning practice, roof ochre for connection practice, upward-shifted flock spacing, translucent fallback navigation color, and supported `backdrop-filter` blur. Preserve 44px minimum navigation targets.

- [ ] **Step 5: Run tests and browser design QA**

Run: `node --test frontend/tests/*.test.js`
Expected: all pass. In the in-app Browser verify the three requested widths where viewport control is available, route navigation, sheep selection, blurred navigation continuity, embedded practice without level selection, connection placeholder, other top-level page isolation, and zero console errors.

- [ ] **Step 6: Update the learning-page QA report**

Record source reference, latest browser state, required fidelity surfaces, comparison history, responsive limitations, and exact `final result` in `docs/frontend/design-qa-learning-pasture.md`.

- [ ] **Step 7: Commit**

Commit: `feat: add three-mode pastoral learning hub`

### Task 5: Align Frontend Handoffs and Verify the Branch

**Files:**
- Modify: `docs/frontend/frontend-status.md`
- Modify: `docs/frontend/frontend-architecture.md`
- Modify: `docs/frontend/features/app-learning-shell.md`
- Modify: `docs/frontend/features/grammar-meaning-practice.md`
- Modify: `docs/project-complete-handoff-2026-09-29.md`
- Modify: `frontend/README.md`

**Interfaces:**
- Consumes: final commits and real test/browser evidence
- Produces: accurate branch, HEAD, merge state, test count, integration boundary, residual risks, and downstream contract

- [ ] **Step 1: Update documents with evidence-backed states**

Distinguish designed, implemented, tested, committed, merged, and published. State that the feature branch includes `main@c07215d` but is not merged back to `main`.

- [ ] **Step 2: Run final verification**

Run: `git diff --check && node --test frontend/tests/*.test.js`
Expected: zero diff errors and zero test failures.

- [ ] **Step 3: Inspect final branch status and diff**

Run: `git status --short; git log -8 --oneline; git diff main...HEAD --stat`
Expected: clean worktree after documentation commit; only intended App integration changes beyond main.

- [ ] **Step 4: Commit**

Commit: `docs: record learning hub practice integration`
