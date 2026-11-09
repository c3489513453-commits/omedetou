# Personal Center and Account System Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build the first production-shaped email/password account system, user-scoped learning data, local admin user management, and the learning App's real `#/me` personal center.

**Architecture:** Extend the existing `learning_users` identity instead of creating a parallel user table. FastAPI and SQLite remain the authoritative store; opaque single-device sessions use secure cookies, account APIs expose only the current user, and both the existing admin UI and ES Modules learning UI consume focused API clients. The work is sequenced so the database/auth contract lands before practice, admin, or personal-center consumers.

**Tech Stack:** Python 3.12, FastAPI, SQLAlchemy 2, Alembic, SQLite, Pydantic, Argon2id (`argon2-cffi`), vanilla ES Modules, HTML/CSS, Node test runner, pytest.

**Spec:** `docs/superpowers/specs/2026-10-08-personal-center-design.md`

## Global Constraints

- Reuse `learning_users`; do not create a second user identity.
- Use the existing `#/me`, `frontend/lib/app-router.js`, `frontend/components/app-shell.js`, and shared CSS tokens.
- Require a verified, active account for learning, practice, and puzzle APIs.
- Permit exactly one active session per user; a new login revokes the previous session atomically.
- Use an opaque `HttpOnly`, `SameSite=Lax` cookie; enable `Secure` when the configured public origin is HTTPS.
- Passwords are 10–128 characters and stored only as Argon2id hashes.
- Verification tokens expire after 24 hours; reset tokens expire after 30 minutes; both are one-time and stored only as hashes.
- The first-version session lifetime is 30 days. `remember_me=false` omits cookie `Max-Age` but retains the same server-side expiry.
- Server data is authoritative for profile, settings, learning history, wrong-answer state, learning days, and puzzle rewards.
- Cumulative learning days reuse the existing Beijing-day qualification rule: 30 completed questions or an earned puzzle reward.
- Clearing learning data preserves earned puzzle rewards and reward-qualified days.
- Account deletion has a 14-day cancellation window.
- The existing admin is local-only; when the server binds to a non-loopback host, do not register the admin shell, user-management API, or development-mail API until a separate admin-auth design exists. Learning APIs may remain available.
- Do not display learning level, verification state, registration metadata, signature, accuracy, detailed history, or wrong-answer statistics on `#/me`.
- Do not commit SQLite files, development mail, secrets, uploads, audio, source documents, generated output, `.tmp`, or unrelated working-tree changes.

## Review Focus

- Concurrent logins for the same user must leave only the newest session valid; Task 4 adds a two-client test.
- Cross-user identifiers supplied in paths or request bodies must never expose or mutate another user's data; Tasks 5 and 6 add isolation tests.
- Duplicate, expired, replayed, or superseded email tokens must fail without revealing secrets; Tasks 3 and 4 add token lifecycle tests.
- Clearing learning data must not break puzzle-reward foreign keys or erase reward-qualified learning days; Tasks 2 and 5 add migration and transaction tests.
- A stale page must not report success after its session is replaced, disabled, or moved to pending deletion; Tasks 4, 9, and 10 add API and UI state tests.

---

## Planned File Structure

New backend responsibilities:

- `src/omedetou_admin/auth_crypto.py`: Argon2id password hashing and random-token hashing.
- `src/omedetou_admin/auth_context.py`: cookie lookup, authenticated-user dependency, CSRF/origin checks, account-state enforcement.
- `src/omedetou_admin/auth_service.py`: registration, verification, login, password reset/change, email change, and single-session transactions.
- `src/omedetou_admin/mail_service.py`: mail message interface plus filesystem development outbox.
- `src/omedetou_admin/account_service.py`: profile, preferences, summary, clear-learning-data, deletion lifecycle, and audit operations.
- `src/omedetou_admin/api/auth.py`: public authentication routes.
- `src/omedetou_admin/api/me.py`: current-user routes.
- `src/omedetou_admin/api/users.py`: local admin user-management routes.
- `src/omedetou_admin/account_deletion_runner.py`: periodic finalization of expired deletion requests.
- `alembic/versions/0009_learning_accounts.py`: upgrade `learning_users` and add sessions, tokens, preferences, wrong answers, and audit tables.

New learning-frontend responsibilities:

- `frontend/data/account-api.js`: authenticated account/profile/preferences calls and normalized API errors.
- `frontend/lib/auth-session.js`: in-memory current-user state, route intent, and session-expiry handling.
- `frontend/components/auth-pages.js`: login, registration, verification, forgot/reset-password, and account-state markup.
- `frontend/components/personal-center.js`: `#/me`, profile, settings, security, clear-data, deletion, and about markup.

New admin-frontend responsibilities:

- `src/omedetou_admin/static/users-ui.js`: user list, filters, status display, disable/restore actions, and deletion state.

Existing integration files remain thin coordinators: `src/omedetou_admin/app.py`, `src/omedetou_admin/models.py`, `src/omedetou_admin/api/practice.py`, `src/omedetou_admin/api/learning.py`, `frontend/app.js`, `frontend/lib/app-router.js`, and the admin static shell.

### Task 1: Freeze Account and User-Data Contracts

**Files:**
- Create: `docs/backend/contracts/account-auth-api.md`
- Create: `docs/backend/contracts/user-learning-data.md`
- Modify: `docs/backend/integration-status.md`
- Test: `tests/docs/test_account_contract_docs.py`

**Interfaces:**
- Consumes: approved personal-center spec and existing `learning_users`, practice, learning-day, and puzzle contracts.
- Produces: exact request/response fields, status codes, cookie name `omedetou_session`, header name `X-CSRF-Token`, user states, validation/rate-limit rules, wrong-answer identity rules, and migration ownership used by all later tasks.

- [ ] **Step 1: Write the failing documentation contract test**

Assert both contract files exist and contain the canonical user states, all auth/me/admin endpoints, `card_id + usage_index`, `exercise_id`, single-session rule, and clear-data preservation rule.

- [ ] **Step 2: Run the documentation test and verify it fails**

Run: `.venv\Scripts\python.exe -m pytest tests/docs/test_account_contract_docs.py -q`

Expected: FAIL because the two contract files do not exist.

- [ ] **Step 3: Write the two contracts and update integration status**

Define JSON examples for every endpoint, common error shape `{ "detail": string, "code": string }`, masked-email output, timestamps, pagination, six stable avatar keys `avatar_01` through `avatar_06`, and the dependency order. Email is trimmed, validated to 254 characters, and normalized with Unicode case-folding; nickname is trimmed, 1–30 characters, and rejects control characters. Set login to 10 attempts per 15 minutes and registration/resend/reset/email-change requests to 5 per 15 minutes per normalized-email-and-IP key. Define final deletion as removal of personally identifying and account-scoped learning data after 14 days while retaining only anonymized security audit evidence. Record that the existing default user is temporary migration input, not a second account.

- [ ] **Step 4: Run the documentation test**

Run: `.venv\Scripts\python.exe -m pytest tests/docs/test_account_contract_docs.py -q`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add docs/backend/contracts/account-auth-api.md docs/backend/contracts/user-learning-data.md docs/backend/integration-status.md tests/docs/test_account_contract_docs.py
git commit -m "docs: define account and user data contracts"
```

### Task 2: Upgrade the Canonical User Schema

**Files:**
- Create: `alembic/versions/0009_learning_accounts.py`
- Modify: `src/omedetou_admin/models.py`
- Test: `tests/admin/test_account_migration.py`
- Test: `tests/admin/test_account_models.py`

**Interfaces:**
- Consumes: Task 1 table and field contract.
- Produces: `LearningUser`, `UserSession`, `AccountToken`, `UserPreference`, `UserWrongAnswer`, `AuthRateLimit`, and `SecurityAuditEvent` SQLAlchemy models; puzzle rewards survive practice-session deletion.

- [ ] **Step 1: Write failing migration and model tests**

Test upgrading a database containing the legacy `default-local-user`; assert all new tables, unique normalized email, allowed nullable pre-registration fields for the legacy row, one session row per user with a CSRF-token hash, rate-limit key/window counters, token-purpose indexes, and `puzzle_rewards.practice_session_id` becoming nullable with `ON DELETE SET NULL` behavior.

- [ ] **Step 2: Run the focused tests and verify they fail**

Run: `.venv\Scripts\python.exe -m pytest tests/admin/test_account_migration.py tests/admin/test_account_models.py -q`

Expected: FAIL because revision `0009` and account models do not exist.

- [ ] **Step 3: Implement migration revision `0009` and models**

Extend `LearningUser` with `email`, `normalized_email`, `password_hash`, `nickname`, `avatar_key`, `email_verified_at`, `deletion_requested_at`, and `updated_at`. Preserve the legacy row as a non-login migration record until explicitly claimed or removed; do not invent credentials. Add one-active-session enforcement through a unique `user_id` session row and add foreign keys/cascades defined in the contract.

- [ ] **Step 4: Run migration, downgrade, and model tests**

Run: `.venv\Scripts\python.exe -m pytest tests/admin/test_account_migration.py tests/admin/test_account_models.py tests/admin/test_puzzle_migration.py -q`

Expected: PASS, including downgrade back to `0008` on a disposable database.

- [ ] **Step 5: Commit**

```bash
git add alembic/versions/0009_learning_accounts.py src/omedetou_admin/models.py tests/admin/test_account_migration.py tests/admin/test_account_models.py
git commit -m "feat: add canonical learning account schema"
```

### Task 3: Add Password, Token, and Development-Mail Primitives

**Files:**
- Modify: `pyproject.toml`
- Modify: `uv.lock`
- Modify: `src/omedetou_admin/config.py`
- Create: `src/omedetou_admin/auth_crypto.py`
- Create: `src/omedetou_admin/mail_service.py`
- Test: `tests/admin/test_auth_crypto.py`
- Test: `tests/admin/test_mail_service.py`

**Interfaces:**
- Consumes: Task 2 account-token models and Task 1 expiry rules.
- Produces: `hash_password(password: str) -> str`, `verify_password(hash_value: str, password: str) -> bool`, `new_opaque_token() -> tuple[str, str]`, `hash_token(raw: str) -> str`, and `MailService.send(message: MailMessage) -> None`.

- [ ] **Step 1: Write failing crypto and mail tests**

Cover 10- and 128-character accepted passwords, 9- and 129-character rejection, Argon2id verification, token non-recoverability, safe filenames, and a development outbox containing links but no committed database or secret file.

- [ ] **Step 2: Run tests and verify they fail**

Run: `.venv\Scripts\python.exe -m pytest tests/admin/test_auth_crypto.py tests/admin/test_mail_service.py -q`

Expected: FAIL because the modules and `argon2-cffi` dependency are absent.

- [ ] **Step 3: Implement the primitives and configuration**

Add `argon2-cffi>=23,<26` and `email-validator>=2,<3`. Add `public_origin`, `mail_backend`, and `mail_outbox_root` settings. Implement a filesystem outbox below runtime data with atomic writes; messages contain recipient, template kind, and link but never passwords.

- [ ] **Step 4: Run the focused tests**

Run: `.venv\Scripts\python.exe -m pytest tests/admin/test_auth_crypto.py tests/admin/test_mail_service.py -q`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add pyproject.toml uv.lock src/omedetou_admin/config.py src/omedetou_admin/auth_crypto.py src/omedetou_admin/mail_service.py tests/admin/test_auth_crypto.py tests/admin/test_mail_service.py
git commit -m "feat: add secure account crypto and dev mail"
```

### Task 4: Implement Authentication, Single-Device Sessions, and Account-State Enforcement

**Files:**
- Create: `src/omedetou_admin/auth_context.py`
- Create: `src/omedetou_admin/auth_service.py`
- Create: `src/omedetou_admin/api/auth.py`
- Modify: `src/omedetou_admin/app.py`
- Test: `tests/admin/test_auth_service.py`
- Test: `tests/admin/test_auth_api.py`

**Interfaces:**
- Consumes: Tasks 2–3 models and primitives.
- Produces: `AuthContext(user: LearningUser, session: UserSession)`, `require_user(request) -> AuthContext`, `require_active_verified_user(request) -> AuthContext`, and all `/api/auth/*` endpoints from the contract.

- [ ] **Step 1: Write failing service tests**

Cover normalized-email uniqueness, verification expiry/replay/supersession, password reset expiry/replay, pending/disabled/deleting states, email-change confirmation, exact database-backed rate-limit windows, and two concurrent clients where the second login revokes the first session.

- [ ] **Step 2: Write failing API and cookie tests**

Assert `omedetou_session` is opaque, `HttpOnly`, `SameSite=Lax`, conditionally `Secure`, and has `Max-Age` only for `remember_me=true`. Assert generic forgot-password responses and stable error codes. Assert unsafe authenticated calls reject a missing/wrong CSRF header and cross-origin `Origin`.

- [ ] **Step 3: Run the tests and verify they fail**

Run: `.venv\Scripts\python.exe -m pytest tests/admin/test_auth_service.py tests/admin/test_auth_api.py -q`

Expected: FAIL because auth services and routes are absent.

- [ ] **Step 4: Implement minimal authentication and route wiring**

Use a random raw session token in the cookie and store only its hash. In one transaction, delete/revoke the previous session and insert the new session. Return a per-session CSRF value after login and from `GET /api/me`; never place password hashes or token hashes in responses or logs.

- [ ] **Step 5: Run the focused tests**

Run: `.venv\Scripts\python.exe -m pytest tests/admin/test_auth_service.py tests/admin/test_auth_api.py -q`

Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add src/omedetou_admin/auth_context.py src/omedetou_admin/auth_service.py src/omedetou_admin/api/auth.py src/omedetou_admin/app.py tests/admin/test_auth_service.py tests/admin/test_auth_api.py
git commit -m "feat: add verified single-device authentication"
```

### Task 5: Implement Profile, Preferences, Summary, Clear-Data, and Deletion APIs

**Files:**
- Create: `src/omedetou_admin/account_service.py`
- Create: `src/omedetou_admin/account_deletion_runner.py`
- Create: `src/omedetou_admin/api/me.py`
- Modify: `src/omedetou_admin/app.py`
- Test: `tests/admin/test_account_service.py`
- Test: `tests/admin/test_me_api.py`
- Test: `tests/admin/test_account_deletion_runner.py`

**Interfaces:**
- Consumes: `AuthContext` from Task 4 and learning/puzzle models from Task 2.
- Produces: `/api/me`, profile, email/password change, preferences, summary, clear-learning-data, request-deletion, and cancel-deletion endpoints; `AccountDeletionRunner` finalizes requests older than 14 days.

- [ ] **Step 1: Write failing current-user API tests**

Assert masked email, allowed avatar keys, nickname validation, exact preference defaults, volume range `0`–`100`, `theme in {system, light}`, and summary containing only `cumulative_learning_days` and `puzzle_reward_count`.

- [ ] **Step 2: Write failing destructive-operation tests**

Assert wrong-password rejection; transactional deletion of practice items/sessions, wrong-answer rows, and ordinary learning summaries; retained rewards and reward-qualified summaries reset to `completed_questions=0` and `qualified_by_count=false`; repeated requests are safe; a different user's rows remain untouched.

- [ ] **Step 3: Write failing deletion-lifecycle tests**

Assert request sets `pending_deletion`, cancel within 14 days restores `active`, learning remains blocked while pending, and the runner removes/anonymizes due account data according to the contract while retaining only non-identifying audit evidence.

- [ ] **Step 4: Run focused tests and verify they fail**

Run: `.venv\Scripts\python.exe -m pytest tests/admin/test_account_service.py tests/admin/test_me_api.py tests/admin/test_account_deletion_runner.py -q`

Expected: FAIL because account services and routes are absent.

- [ ] **Step 5: Implement services, routes, and runner lifecycle**

Start the runner from the FastAPI lifespan with a bounded hourly check and stop it on shutdown. Use database transactions for clear/delete state transitions. Do not count unqualified learning summaries in cumulative days.

- [ ] **Step 6: Run focused tests**

Run: `.venv\Scripts\python.exe -m pytest tests/admin/test_account_service.py tests/admin/test_me_api.py tests/admin/test_account_deletion_runner.py -q`

Expected: PASS.

- [ ] **Step 7: Commit**

```bash
git add src/omedetou_admin/account_service.py src/omedetou_admin/account_deletion_runner.py src/omedetou_admin/api/me.py src/omedetou_admin/app.py tests/admin/test_account_service.py tests/admin/test_me_api.py tests/admin/test_account_deletion_runner.py
git commit -m "feat: add personal account APIs and lifecycle"
```

### Task 6: Bind Learning, Practice, Wrong Answers, and Puzzles to the Authenticated User

**Files:**
- Modify: `src/omedetou_admin/api/learning.py`
- Modify: `src/omedetou_admin/api/practice.py`
- Modify: `src/omedetou_admin/practice_service.py`
- Modify: `frontend/data/practice-progress.js`
- Modify: `frontend/meaning-practice-app.js`
- Modify: `frontend/app.js`
- Test: `tests/admin/test_practice_api.py`
- Test: `tests/admin/test_puzzle_learning_api.py`
- Test: `tests/admin/test_learning_audio_api.py`
- Test: `frontend/tests/practice-progress.test.js`
- Test: `frontend/tests/meaning-practice-app.test.js`
- Test: `frontend/tests/connection-learning.test.js`

**Interfaces:**
- Consumes: `require_active_verified_user()` from Task 4 and `UserWrongAnswer` from Task 2.
- Produces: all learning/practice/puzzle requests scoped to `AuthContext.user.id`; `completeQuestion(sessionId, questionId, isCorrect)` sends `{ "is_correct": boolean }`.

- [ ] **Step 1: Replace default-user test setup with two authenticated users**

Write failing tests proving user A cannot fetch/complete user B's session or puzzle data, and unverified/disabled/pending-deletion users receive the contract status. Keep published card/exercise reads behind the same verified-account boundary.

- [ ] **Step 2: Add failing wrong-answer tests**

Assert an incorrect meaning answer stores the stable `card_id::usage_index` identity, an incorrect connection answer stores `exercise_id`, repeat mistakes increment `wrong_count`, and a later ordinary correct answer does not silently remove the active wrong-answer state. Resolution belongs to the future wrong-review workflow.

- [ ] **Step 3: Run backend tests and verify they fail**

Run: `.venv\Scripts\python.exe -m pytest tests/admin/test_practice_api.py tests/admin/test_puzzle_learning_api.py tests/admin/test_learning_audio_api.py -q`

Expected: FAIL while APIs still use `DEFAULT_LEARNING_USER_ID`.

- [ ] **Step 4: Implement authenticated scoping and result recording**

Remove request-path use of `DEFAULT_LEARNING_USER_ID`. Validate the question belongs to the authenticated user's frozen session before recording its result; do not accept a client-supplied `user_id`.

- [ ] **Step 5: Update frontend practice reporting with failing tests first**

Update both practice flows to pass the actual first-attempt outcome to `completeQuestion`. Preserve existing completion and reward behavior when the network succeeds; surface authentication expiry through the shared account client introduced in Task 9 rather than treating it as an empty deck.

- [ ] **Step 6: Run backend and frontend focused tests**

Run: `.venv\Scripts\python.exe -m pytest tests/admin/test_practice_api.py tests/admin/test_puzzle_learning_api.py tests/admin/test_learning_audio_api.py -q`

Run: `node --test tests/practice-progress.test.js tests/meaning-practice-app.test.js tests/connection-learning.test.js`

Working directory for the second command: `frontend`

Expected: PASS.

- [ ] **Step 7: Commit**

```bash
git add src/omedetou_admin/api/learning.py src/omedetou_admin/api/practice.py src/omedetou_admin/practice_service.py frontend/data/practice-progress.js frontend/meaning-practice-app.js frontend/app.js tests/admin/test_practice_api.py tests/admin/test_puzzle_learning_api.py tests/admin/test_learning_audio_api.py frontend/tests/practice-progress.test.js frontend/tests/meaning-practice-app.test.js frontend/tests/connection-learning.test.js
git commit -m "feat: scope learning progress to signed-in users"
```

### Task 7: Add Local Admin User-Management API

**Files:**
- Create: `src/omedetou_admin/api/users.py`
- Modify: `src/omedetou_admin/app.py`
- Test: `tests/admin/test_users_api.py`

**Interfaces:**
- Consumes: Tasks 2, 4, and 5 account models/services.
- Produces: `GET /api/users?q=&status=&page=&page_size=`, `GET /api/users/{user_id}`, `POST /api/users/{user_id}/disable`, `POST /api/users/{user_id}/restore`, and local-development `GET /api/dev-mail` plus `GET /api/dev-mail/{message_id}` for the admin UI.

- [ ] **Step 1: Write failing list/detail/action tests**

Assert email/nickname search, status filtering, stable pagination, masked audit output, deletion timestamps, disable revoking the active session, restore returning to `active`, and no response containing `password_hash`, token hashes, or raw session tokens.

- [ ] **Step 2: Write the local-only boundary test**

Assert `create_app()` does not register the admin shell, `/api/users`, or `/api/dev-mail` when `host` is non-loopback. Assert learning/auth endpoints remain registered so cross-device testing is not accidentally disabled.

- [ ] **Step 3: Run tests and verify they fail**

Run: `.venv\Scripts\python.exe -m pytest tests/admin/test_users_api.py -q`

Expected: FAIL because the router does not exist.

- [ ] **Step 4: Implement the router and service calls**

Use `page_size` 1–100 and default 50. Disable/restore operations create audit events; restoring a pending-deletion user is rejected until deletion is explicitly cancelled through its defined flow. Development-mail endpoints exist only for the filesystem outbox on a loopback-bound server, escape stored content, and never expose token hashes or passwords.

- [ ] **Step 5: Run tests**

Run: `.venv\Scripts\python.exe -m pytest tests/admin/test_users_api.py -q`

Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add src/omedetou_admin/api/users.py src/omedetou_admin/app.py tests/admin/test_users_api.py
git commit -m "feat: add local admin user management api"
```

### Task 8: Add the Admin User-Management Page

**Files:**
- Create: `src/omedetou_admin/static/users-ui.js`
- Modify: `src/omedetou_admin/static/index.html`
- Modify: `src/omedetou_admin/static/app.js`
- Modify: `src/omedetou_admin/static/styles.css`
- Test: `frontend/tests/admin-users-ui.test.js`
- Test: `tests/admin/test_static_asset_versions.py`

**Interfaces:**
- Consumes: Task 7 admin API.
- Produces: `#/users` admin route with list/search/status filter, user detail, disable/restore, and deletion-state presentation; `#/dev-mail` shows local verification, reset, and email-change links.

- [ ] **Step 1: Write failing pure-render and escaping tests**

Test empty/loading/error rows, user-supplied nickname/email escaping, status labels, deletion countdown, safe development-mail link rendering, and absence of password/token-hash fields.

- [ ] **Step 2: Run the UI tests and verify they fail**

Run: `node --test tests/admin-users-ui.test.js`

Working directory: `frontend`

Expected: FAIL because `users-ui.js` does not exist.

- [ ] **Step 3: Implement the route and interactions**

Add “用户管理”和“开发邮件” navigation items. Require confirmation for disable/restore, disable buttons while saving, and show API failures in `role=status`. The mail page clearly states that it is local development infrastructure, not proof of real email delivery. Update static asset version query strings so browsers do not retain the old shell.

- [ ] **Step 4: Run UI and static-version tests**

Run: `node --test tests/admin-users-ui.test.js`

Working directory: `frontend`

Run: `.venv\Scripts\python.exe -m pytest tests/admin/test_static_asset_versions.py -q`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add src/omedetou_admin/static/users-ui.js src/omedetou_admin/static/index.html src/omedetou_admin/static/app.js src/omedetou_admin/static/styles.css frontend/tests/admin-users-ui.test.js tests/admin/test_static_asset_versions.py
git commit -m "feat: add admin user management page"
```

### Task 9: Add Learning-App Authentication State and Routes

**Files:**
- Create: `frontend/data/account-api.js`
- Create: `frontend/lib/auth-session.js`
- Create: `frontend/components/auth-pages.js`
- Modify: `frontend/lib/app-router.js`
- Modify: `frontend/app.js`
- Modify: `frontend/styles/app.css`
- Test: `frontend/tests/account-api.test.js`
- Test: `frontend/tests/auth-session.test.js`
- Test: `frontend/tests/auth-pages.test.js`
- Test: `frontend/tests/app-router.test.js`
- Test: `frontend/tests/app-controller.test.js`

**Interfaces:**
- Consumes: Task 4 auth API and common error contract.
- Produces: account client methods, `createAuthSession({ accountApi, locationLike })`, and routes `login`, `register`, `verify-email`, `forgot-password`, `reset-password`, and `account-status`.

- [ ] **Step 1: Write failing account-client tests**

Assert credentials use same-origin cookies, authenticated unsafe calls attach `X-CSRF-Token`, `401` becomes `session_expired`, and server error codes remain available to page controllers.

- [ ] **Step 2: Write failing route-guard tests**

Assert unauthenticated or unverified users cannot enter learning/rewards/me; intended hash is retained; successful verified login returns to that hash or defaults to `#/learning`; disabled and pending-deletion users reach only account status and allowed auth actions.

- [ ] **Step 3: Run focused tests and verify they fail**

Run: `node --test tests/account-api.test.js tests/auth-session.test.js tests/auth-pages.test.js tests/app-router.test.js tests/app-controller.test.js`

Working directory: `frontend`

Expected: FAIL because auth modules/routes do not exist.

- [ ] **Step 4: Implement account client, session state, pages, and route integration**

Keep auth state in memory and refresh it from `GET /api/me`; do not persist raw session or CSRF tokens in localStorage. Forms expose busy, success, validation, expired-link, replay, and network-error states. Account-flow pages hide the bottom navigation.

- [ ] **Step 5: Run focused tests**

Run: `node --test tests/account-api.test.js tests/auth-session.test.js tests/auth-pages.test.js tests/app-router.test.js tests/app-controller.test.js`

Working directory: `frontend`

Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add frontend/data/account-api.js frontend/lib/auth-session.js frontend/components/auth-pages.js frontend/lib/app-router.js frontend/app.js frontend/styles/app.css frontend/tests/account-api.test.js frontend/tests/auth-session.test.js frontend/tests/auth-pages.test.js frontend/tests/app-router.test.js frontend/tests/app-controller.test.js
git commit -m "feat: add learning app account flows"
```

### Task 10: Replace the `#/me` Placeholder with the Personal Center

**Files:**
- Create: `frontend/components/personal-center.js`
- Modify: `frontend/lib/app-router.js`
- Modify: `frontend/app.js`
- Modify: `frontend/styles/app.css`
- Test: `frontend/tests/personal-center.test.js`
- Test: `frontend/tests/app-controller.test.js`
- Test: `frontend/tests/layout-contract.test.js`

**Interfaces:**
- Consumes: Task 5 `/api/me*` responses and Task 9 account client/session.
- Produces: `renderPersonalCenter(view)`, `renderProfilePage(view)`, `renderSettingsPage(view)`, `renderSecurityPage(view)`, `renderClearLearningDataPage(view)`, `renderDeleteAccountPage(view)`, and `renderAboutPage()`.

- [ ] **Step 1: Write failing content and escaping tests**

Assert the homepage renders only avatar, nickname, masked email, cumulative days, puzzle count/link, and the approved entries. Assert profile selection offers the six stable keys `avatar_01` through `avatar_06`, rendered as six token-colored variants of the shared user icon so artwork can change later without migrating stored values. Assert it excludes level, verification label, registration metadata, signature, accuracy, streak, wrong-answer count, and fake achievements.

- [ ] **Step 2: Write failing behavior/state tests**

Cover loading without flashing zero, real zero-state, retry after failure, profile save, settings failure rollback, dark-mode disabled label, session replacement, password confirmation, clear-data consequence copy, logout, delete request, and pending-deletion cancellation.

- [ ] **Step 3: Run tests and verify they fail**

Run: `node --test tests/personal-center.test.js tests/app-controller.test.js tests/layout-contract.test.js`

Working directory: `frontend`

Expected: FAIL because the component and subroutes do not exist.

- [ ] **Step 4: Implement components and thin controller wiring**

Add `#/me/profile`, `#/me/settings`, `#/me/security`, `#/me/clear-learning-data`, `#/me/delete-account`, and `#/about`. Normal personal pages use the existing App shell and bottom navigation; destructive confirmations require the current password and never report success until the API confirms it.

- [ ] **Step 5: Run focused tests**

Run: `node --test tests/personal-center.test.js tests/app-controller.test.js tests/layout-contract.test.js`

Working directory: `frontend`

Expected: PASS.

- [ ] **Step 6: Commit**

```bash
git add frontend/components/personal-center.js frontend/lib/app-router.js frontend/app.js frontend/styles/app.css frontend/tests/personal-center.test.js frontend/tests/app-controller.test.js frontend/tests/layout-contract.test.js
git commit -m "feat: add account-backed personal center"
```

### Task 11: Apply Synced Preferences to Reading, Audio, and Theme Consumers

**Files:**
- Modify: `frontend/components/grammar-card.js`
- Modify: `frontend/lib/audio-player.js`
- Modify: `frontend/app.js`
- Modify: `frontend/styles/app.css`
- Test: `frontend/tests/grammar-card.test.js`
- Test: `frontend/tests/audio-player.test.js`
- Test: `frontend/tests/app-controller.test.js`

**Interfaces:**
- Consumes: Task 5 preference schema and Task 9 authenticated state.
- Produces: reading visibility, sound master/volume, title/example autoplay, and `system|light` theme behavior driven by confirmed server preferences.

- [ ] **Step 1: Write failing preference-consumer tests**

Assert `show_reading=false` hides readings without deleting data; `sound_enabled=false` blocks manual and autoplay audio; volume maps `0..100` to `0..1`; title and example autoplay obey independent flags. Persist `theme=system|light`, but render the existing light tokens for both in version one because the dark palette is explicitly not implemented; keep `dark` unavailable and labeled “即将开放”.

- [ ] **Step 2: Run focused tests and verify they fail**

Run: `node --test tests/grammar-card.test.js tests/audio-player.test.js tests/app-controller.test.js`

Working directory: `frontend`

Expected: FAIL because consumers do not accept account preferences.

- [ ] **Step 3: Implement preference injection**

Pass an immutable preferences object from the App controller into existing render/player functions. Do not introduce another settings store; if preferences cannot load, show a retryable account-state error instead of silently applying unrelated local defaults.

- [ ] **Step 4: Run focused tests**

Run: `node --test tests/grammar-card.test.js tests/audio-player.test.js tests/app-controller.test.js`

Working directory: `frontend`

Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add frontend/components/grammar-card.js frontend/lib/audio-player.js frontend/app.js frontend/styles/app.css frontend/tests/grammar-card.test.js frontend/tests/audio-player.test.js frontend/tests/app-controller.test.js
git commit -m "feat: apply synced learning preferences"
```

### Task 12: Complete Cross-Module Documentation and End-to-End Verification

**Files:**
- Create: `docs/backend/handoffs/account-management.md`
- Create: `docs/frontend/features/personal-center.md`
- Modify: `docs/backend/integration-status.md`
- Modify: `docs/frontend/frontend-status.md`
- Modify: `docs/project-complete-handoff-2026-09-29.md`
- Create: `tests/admin/test_account_e2e.py`
- Test: `frontend/tests/personal-center-e2e.test.js`

**Interfaces:**
- Consumes: all prior tasks.
- Produces: verified end-to-end account lifecycle, current handoff/status documents, and explicit merged/deployed status.

- [ ] **Step 1: Write the failing backend lifecycle test**

Register → inspect development mail → verify → login → create practice and mistake data → earn/inspect puzzle progress → update settings → replace session from a second client → clear learning data → request/cancel deletion → admin disable/restore. Assert user isolation throughout.

- [ ] **Step 2: Write the failing browser-level App contract test**

Exercise login, guarded navigation, `#/me`, profile/settings/security subroutes, session replacement, loading/empty/error states, and accessible names using the existing DOM test harness.

- [ ] **Step 3: Run new end-to-end tests and fix only integration defects**

Run: `.venv\Scripts\python.exe -m pytest tests/admin/test_account_e2e.py -q`

Run: `node --test tests/personal-center-e2e.test.js`

Working directory for the second command: `frontend`

Expected: PASS.

- [ ] **Step 4: Run the complete automated suites**

Run: `.venv\Scripts\python.exe -m pytest -q`

Run: `npm test`

Working directory for the second command: `frontend`

Expected: all tests PASS with zero failures.

- [ ] **Step 5: Perform real-browser acceptance**

Verify 375px, 390px, and 430px widths; bottom safe area; soft-keyboard visibility; keyboard-only forms; screen-reader names; two-browser single-session replacement; settings restoration; real learning-day, wrong-answer, and puzzle ownership; clear-data preservation; deletion cancellation; and admin disable/restore. Record exact evidence and unresolved risks in the handoffs.

- [ ] **Step 6: Update handoff and status documents**

Record exact commits, test commands/results, browser widths, current branch, whether merged, whether deployed, production-mail status, and remaining privacy/operations work. The project-wide handoff receives only the final cross-module milestone summary.

- [ ] **Step 7: Commit**

```bash
git add docs/backend/handoffs/account-management.md docs/frontend/features/personal-center.md docs/backend/integration-status.md docs/frontend/frontend-status.md docs/project-complete-handoff-2026-09-29.md tests/admin/test_account_e2e.py frontend/tests/personal-center-e2e.test.js
git commit -m "docs: hand off account and personal center milestone"
```

## Execution Dependencies

```text
Task 1 contract
  → Task 2 schema
    → Task 3 crypto/mail
      → Task 4 authentication
        → Task 5 account APIs
        → Task 6 authenticated learning data
        → Task 7 admin API → Task 8 admin UI
        → Task 9 frontend auth → Task 10 personal center
                              → Task 11 preference consumers
All paths → Task 12 end-to-end verification and handoff
```

Tasks 7–8 and Tasks 9–11 may proceed in parallel only after Tasks 4–6 have stable reviewed interfaces. Task 12 waits for all implementation paths.

## Branch and Worktree Rules for Execution

- Before implementation, use the worktree workflow to inspect existing attached worktrees and create or reuse an isolated `feat/personal-center` worktree from the confirmed integration baseline.
- Record the baseline commit and every worktree's dirty state before editing.
- The current main worktree contains unrelated modifications; never stage, reset, move, or commit them.
- Because puzzle/account identity is already present on current main but may also exist on historical feature worktrees, compare commits rather than assuming a branch title represents the newest implementation.
- Do not merge to `main`, delete the worktree, deploy, configure real email, or mutate real user data without explicit user authorization.
