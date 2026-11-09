# User and learning-data contract

This contract defines how the personal-center account work shares identity and data ownership with existing practice, learning-day, wrong-answer, and puzzle features. `learning_users` remains the sole canonical identity.

## Canonical user identity and migration ownership

- Reuse `learning_users.id` as the stable `user_id` for every account-owned record. Do not create a second account or personal-center user table.
- Account schema migration owner: `alembic/versions/0009_learning_accounts.py`, coordinated by the backend account implementation. It extends `learning_users` and adds account session, one-time token, preference, wrong-answer, rate-limit, and security-audit records; it does not recreate puzzle or practice ownership tables.
- `default-local-user` is temporary migration input, not a second account. Preserve its existing foreign-key ownership while the migration keeps its pre-registration fields nullable. Do not invent an email, password, or credentials for this row. Claiming, merging, or removing this identity requires an explicit migration path and must preserve its data links.
- The account migration must preserve existing learning and puzzle foreign keys. If clearing practice requires removing referenced practice sessions, make `puzzle_rewards.practice_session_id` nullable with `ON DELETE SET NULL`; earned rewards and their learning-day qualification survive.
- Account, practice, learning-day, wrong-answer, and puzzle records are read and written under the authenticated session's `user_id`. Never accept a different owner id from request payloads as authority.
- Migration dependency order is: (1) coordinate the canonical `learning_users` baseline and legacy default-user mapping; (2) publish these account and user-data contracts; (3) upgrade schema and authentication primitives; (4) bind practice, wrong answers, learning days, and puzzle ownership to the verified active user; (5) expose account and personal-center APIs; (6) connect frontends; (7) run cross-module verification.

## Account-owned records

`learning_users` keeps its primary key and gains account fields with these meanings:

| Field | Contract |
| --- | --- |
| `id` | Existing stable user identifier and foreign-key target. |
| `email` | Confirmed display email; nullable for the preserved legacy migration row. |
| `normalized_email` | Trimmed email normalized using Unicode case-folding; unique for registered identities; nullable for legacy row. |
| `password_hash` | Argon2id hash only; nullable for legacy row. |
| `nickname` | Trimmed 1–30 character display name; legacy row may remain null. |
| `avatar_key` | One of `avatar_01` through `avatar_06`; legacy row may remain null until claimed. |
| `status` | `pending_verification`, `active`, `disabled`, or `pending_deletion`. |
| `email_verified_at` | Nullable timestamp; non-null means verified. |
| `deletion_requested_at` | Nullable timestamp marking start of the 14-day deletion window. |
| `created_at`, `updated_at` | Timezone-aware ISO 8601 API values; persisted in the repository's established database timestamp format. |

Each user has at most one active `user_sessions` row. The session stores user id, a hash of opaque session and CSRF credentials, creation/expiry/last-seen/revocation timestamps; raw credentials are returned only at session creation and never stored or logged. One-time verification, reset, and email-change records store purpose, token hash, user, optional target email, expiry, used time, and creation time.

Each user has one preference record (or receives the contract defaults): `sound_enabled=true`, `volume=70`, `show_reading=true`, `autoplay_title_audio=false`, `autoplay_example_audio=false`, `theme=system`. Volume is an integer from 0 to 100; `theme` is `system` or `light` only. Each setting has an update timestamp.

Security audit events record outcomes for session replacement, email/password changes, clearing data, deletion request/cancellation/finalization, and admin disable/restore. Events must not contain passwords, raw session/CSRF credentials, or one-time tokens. Following final deletion, retain only anonymized security audit evidence with direct identifiers removed.

## Learning-day ownership and qualification

- Learning-day calculations reuse the existing unified Beijing calendar-day rule; the personal center does not compute a competing total.
- A day qualifies if it has at least 30 completed valid questions or a puzzle reward earned that day.
- `GET /api/me/summary` returns only `cumulative_learning_days` and `puzzle_reward_count` for the personal-center summary. Puzzle details and collection remain owned by the puzzle module.
- Clearing learning data deletes ordinary practice sessions/items, wrong-answer state, and ordinary learning-day summaries in one transaction. It preserves the account/profile, preferences, earned puzzle rewards, and reward-qualified days. A reward-qualified day is retained and recalculated as `completed_questions=0`, `qualified_by_count=false`; the resulting cumulative day count may therefore be nonzero.
- Clearing data requires current-password confirmation, explicit confirmation, audit evidence, and idempotent handling. It must not modify another user's records.

## Wrong-answer identity

Wrong answers are user-scoped records and use stable business identity, never a transient page index:

- Meaning practice identity is `card_id + usage_index`, where `usage_index` is the stable index of the practiced usage in the published card.
- Connection practice identity is the formal `exercise_id` of the published connection exercise.
- Preserve the first-attempt correctness outcome. Repeated incorrect attempts may increment `wrong_count`; an ordinary later correct answer does not silently resolve/remove the active wrong-answer record. Resolution belongs to a future explicit review workflow.
- Revision `0010_practice_first_wrong` adds nullable `practice_session_items.first_wrong_at`. `POST /api/learning/practice/sessions/{session_id}/questions/{question_id}/wrong` uses server time and the current verified user with normal CSRF checks. The first request atomically sets the checkpoint and records one wrong occurrence per round/question; duplicates do not increment it again. This does not complete a question/session, count a learning day, or grant rewards. Missing/foreign sessions return 404; unavailable/removed questions or inactive rounds return 409.
- Start/resume and GET session items include `first_wrong_at` (ISO timestamp or null). Completion still accepts `is_correct` and additionally returns `first_attempt_correct`; an existing checkpoint always yields false even when completion submits true. New rounds have independent null checkpoints. Clearing/deleting practice removes checkpoints with the items. Migration uses the existing atomic, retry-safe runner and preserves old rows.
- Meaning practice saves the checkpoint on a wrong selection, blocks subsequent answers while it is pending, retains failed checkpoints for retry, and restores pending-question mistake state after reload/device replacement. Failed persistence must never silently become a correct first attempt.

## Existing practice and puzzle interfaces

- Auxiliary practice start additionally accepts `book_title` and `levels` (N1–N5 list, empty means all including ungraded). `level` remains supported for legacy clients; scoped mode derives it as a canonical joined list or `ALL`. The server checks submitted question IDs against the current textbook/category's formal published cards or exercises. Migration 0013 adds `practice_sessions.scope_key`, `book_title`, `selected_levels` and widens the level label. Active progress resumes independently by user/type/textbook/category combination; reversed category order is the same scope, legacy single-level sessions remain independent and unchanged. Existing answer, wrong-answer, completion and puzzle endpoints keep their behavior. Downgrade refuses to discard existing scoped sessions. Frontend category memory uses the shared learning-scope module, separate from server-owned progress.

- Textbook comprehensive rounds are independent of auxiliary practice sessions. `POST /api/learning/comprehensive/start` accepts `{book_title, restart?: boolean}` and returns the current user-owned round, version, task, total/completed counts, available connection mapping, missing count and retry time. `POST /api/learning/comprehensive/answer` accepts `{book_title, version, unit, kind, correct}`; normal authentication and CSRF apply. The server determines the current task and retry schedule; stale versions or invalid stages return 409. A unit is the stable `card_id::usage_index`. Meanings and connections must both pass; knowledge-card continuation is a separate saved stage. Auxiliary practice never increments these rounds. Migration 0012 stores the current round per user/book, and account clear/delete includes these records. A completed snapshot only starts a new round on explicit restart. Comprehensive currently does not issue puzzle rewards; daily cross-feature qualification remains pending.

- Published grammar cards remain served by `GET /api/learning/cards` under Grammar Card Schema 1.2. User-specific progress is associated through the canonical user id in practice records, not inserted into the public card document.
- Published connection exercises remain served by `GET /api/learning/connection-exercises` under Connection Exercise Schema 1.0. The learner's stable wrong-answer key is its formal `exercise_id`.
- Practice session and item contracts retain their existing session/question ownership semantics. Authenticated practice completion uses the current session user and submits `{"is_correct": boolean}`; the server, not the client, associates the record with a user.
- Puzzle reward creation and collection remain governed by the puzzle module. Rewards stay associated with the same `learning_users.id`, and a reward remains valid when its source practice session is cleared.
- Puzzle history projects `calendar[].date`, `meaning_completed`, `connection_completed`, and `piece_id`, plus `pieces[].acquired_date`, for the active authenticated user only. Daily counts join that user's completed practice items and convert timestamps to the shared Beijing calendar day; request-supplied owner ids never select another user's data. The puzzle's `learning_days_total` and `reward_days_total` describe the requested month; `/api/me/summary` keeps its cumulative meaning. Clearing practice removes daily question counts while preserving reward dates and acquired-piece mappings.

## Account deletion

Requesting deletion marks the account `pending_deletion`, disables learning access, and starts a 14-day cancellation window. The user can log in to the account-status flow and cancel before finalization. At or after the deadline, a retryable background finalizer permanently removes personally identifying information and account-scoped learning data. Only anonymized security audit evidence is retained. Finalization records a non-identifying result so retries do not recreate deleted account data.

## Change coordination

Changes to canonical identity, practice ownership, stable wrong-answer keys, learning-day qualification, puzzle reward retention, or deletion ownership require coordinated updates to this contract, `account-auth-api.md`, affected existing module contracts, migration tests, and `docs/backend/integration-status.md` before downstream implementation proceeds.
