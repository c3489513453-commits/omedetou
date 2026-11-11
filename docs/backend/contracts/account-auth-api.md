# Account and authentication API contract

Version 1 contract for the personal-center implementation. JSON examples use UTF-8 and timestamps use ISO 8601 with an explicit offset. All routes use the existing FastAPI service and the canonical `learning_users` identity.

## Shared rules

- Supported development public origin is `http://127.0.0.1:4173`; App entry is `/`, with `/frontend/` retained as an alias. `OMEDETOU_PUBLIC_ORIGIN` remains a pathless exact origin for mail-link and CSRF validation. The learner preview defaults to loopback, proxies only auth/me/learning/public-audio APIs, and serves approved frontend modules/assets only. Admin APIs, mail, sources, runtime files, traversal, and escaping symlinks are denied; admin stays on its separate loopback backend. The proxy forwards original Origin, cookies and CSRF headers without adding CORS grants.
- Password change, password reset, and confirmed email change revoke all unused reset-password and email-change tokens in the same transaction as the authority change. The currently submitted valid token is checked before revocation; old recovery links cannot overwrite new credentials. Verification tokens retain their separate registration lifecycle.
- Preference writes are full records. The App uses one persistence queue per auth session across settings-controller lifetimes, preserving submission order, confirmed rollback values, and identity invalidation. Forced reads wait for queued writes; unsent writes from an invalidated identity are discarded.

- The only account identity is the existing `learning_users` row. Its primary key remains the owner key for practice, learning-day, and puzzle data; do not add a personal-center user table.
- User states are `pending_verification`, `active`, `disabled`, and `pending_deletion`. Only `active` users with verified email may use learning, practice, and puzzle features. Disabled and pending-deletion users are restricted to the account-state and allowed account actions.
- Every authenticated request resolves `user_id` from the current server session. A client-supplied user id never selects the owner of account or learning data.
- Each user may have up to three active device sessions. Login with a valid cookie for this account rotates that session without consuming another slot. A fourth device atomically replaces the least recently used active session (ties: creation time, then selector). Expired/revoked slots are reused first; IP addresses do not identify devices.
- The opaque session credential is sent in the `omedetou_session` cookie. It is `HttpOnly`, `SameSite=Lax`, `Secure` when the configured public origin is HTTPS, and has a 30-day server expiry. `remember_me=false` omits `Max-Age` but does not change server expiry.
- CSRF uses double-submit cookies. A separate readable `omedetou_csrf` cookie is `SameSite=Lax` and `Secure` when the configured public origin is HTTPS. Store only its hash in `UserSession`. After reload, JavaScript reads the CSRF cookie and echoes its value in `X-CSRF-Token`; for unsafe requests the server verifies cookie/header equality and verifies the cookie value against the stored session hash. Never put the raw CSRF value in local or session storage.
- Authenticated requests whose session is missing, expired, revoked, or replaced return HTTP 401 with the common error body. A replaced-session code is `session_replaced`.
- Common error body: `{ "detail": string, "code": string }`. Validation errors use 422; conflicts use 409; rate limits use 429 with `Retry-After` seconds. An unrecognized or expired one-time token returns a generic 400 response and does not disclose whether an account exists.
- Public forgot-password and resend-verification responses use the same accepted message whether or not an account exists.
- Email input is trimmed, limited to 254 characters, validated as an email address, and normalized with Unicode case-folding for uniqueness and matching. The confirmed/display email retains its trimmed spelling.
- Password length is 10–128 characters. Store only Argon2id hashes; never return, log, or expose a password or password hash.
- Nicknames are trimmed, 1–30 characters, and reject Unicode control characters. `avatar_key` is one of `avatar_01`, `avatar_02`, `avatar_03`, `avatar_04`, `avatar_05`, or `avatar_06`.
- Rate limits: login permits 10 attempts per 15 minutes per normalized-email-and-IP key. Registration, verification resend, forgot/reset password, and email-change requests permit 5 per 15 minutes per normalized-email-and-IP key. Limit failures return 429 and do not reveal account existence.
- Email-verification tokens expire after 24 hours; password-reset and email-change confirmation tokens expire after 30 minutes. Store only token hashes. Tokens are single-use; resending verification invalidates earlier unused verification tokens.
- `created_at`, `updated_at`, `email_verified_at`, `deletion_requested_at`, and `expires_at` are ISO 8601 timestamps with timezone offsets; nullable timestamps are JSON `null`.

## Authentication routes

### `POST /api/auth/register`

Request:

```json
{"email":"Taro@example.com","password":"correct horse battery","nickname":"太郎"}
```

Response `202`, identical for new and already-known normalized email addresses. This response is account-independent and contains no user id, nickname, status, or timestamps:

```json
{"accepted":true,"message":"如果该邮箱可以注册，我们已发送验证邮件。"}
```

Errors: `422 validation_error`, `429 rate_limited`.

### `POST /api/auth/verify-email`

Request: `{"token":"<one-time-token>"}`. Success `200`:

```json
{"message":"メールアドレスを確認しました。ログインしてください。","user":{"id":"usr_123","email":"Taro@example.com","masked_email":"T***@example.com","nickname":"太郎","avatar_key":"avatar_01","status":"active","email_verified_at":"2026-10-09T10:05:00+08:00"}}
```

Errors: `400 invalid_or_expired_token`, `409 token_already_used`.

### `POST /api/auth/resend-verification`

Request: `{"email":"Taro@example.com"}`. Response `202` for existing and unknown addresses:

```json
{"message":"対象のアカウントがある場合、確認メールを送信します。"}
```

Errors: `422 validation_error`, `429 rate_limited`.

### `POST /api/auth/login`

Request: `{"email":"Taro@example.com","password":"correct horse battery","remember_me":true}`. On success `200`, set the session and CSRF cookies and return:

```json
{"user":{"id":"usr_123","email":"Taro@example.com","masked_email":"T***@example.com","nickname":"太郎","avatar_key":"avatar_01","status":"active","email_verified_at":"2026-10-09T10:05:00+08:00"},"expires_at":"2026-11-08T10:00:00+08:00"}
```

Pending-deletion users can log in successfully with correct credentials. They receive HTTP 200 with their account status:

```json
{"user":{"id":"usr_123","email":"Taro@example.com","masked_email":"T***@example.com","nickname":"太郎","avatar_key":"avatar_01","status":"pending_deletion","deletion_requested_at":"2026-10-09T10:20:00+08:00","deletion_scheduled_at":"2026-10-23T10:20:00+08:00"},"expires_at":"2026-11-08T10:00:00+08:00"}
```

Login keeps up to three active sessions and atomically replaces the least recently used one when that limit is reached. Logout revokes only the current device; password reset/change and admin disable still revoke all device sessions. This restricted session allows only `GET /api/me`, `POST /api/me/cancel-deletion`, and `POST /api/auth/logout`; profile, preference, and learning calls remain blocked. Cancellation restores the account to `active`; logout revokes the restricted session. Errors: `401 invalid_credentials`, `403 email_not_verified`, `403 account_disabled`, `429 rate_limited`. Replaced prior sessions return 401 `session_replaced` on their next request.

### `POST /api/auth/logout`

Requires authentication and CSRF. Success `200` revokes only the current session, clears both cookies, and returns `{"message":"ログアウトしました。"}`. It does not delete server data. Errors: `401 unauthenticated`, `403 csrf_failed`.

### `POST /api/auth/forgot-password`

Request: `{"email":"Taro@example.com"}`. Response `202` for existing and unknown addresses:

```json
{"message":"対象のアカウントがある場合、再設定メールを送信します。"}
```

Errors: `422 validation_error`, `429 rate_limited`.

### `POST /api/auth/reset-password`

Request: `{"token":"<one-time-token>","new_password":"a different secure password"}`. Success `200`:

```json
{"message":"パスワードを更新しました。再度ログインしてください。"}
```

The used token and existing sessions are revoked. Errors: `400 invalid_or_expired_token`, `422 validation_error`, `429 rate_limited`.

## Current-user routes

The masked email is generated server-side. For example, `taro.yamada@example.com` becomes `t***@example.com`; always preserve the domain and expose no more than the first local-part character.

### `GET /api/me`

Success `200`:

```json
{"user":{"id":"usr_123","email":"Taro@example.com","masked_email":"T***@example.com","nickname":"太郎","avatar_key":"avatar_01","status":"active","email_verified_at":"2026-10-09T10:05:00+08:00","deletion_requested_at":null,"created_at":"2026-10-09T10:00:00+08:00","updated_at":"2026-10-09T10:05:00+08:00"}}
```

Errors: `401 unauthenticated` or `session_replaced`. This response does not recover or return the raw CSRF value; JavaScript reads `omedetou_csrf` and echoes it in `X-CSRF-Token`.

### `PATCH /api/me/profile`

Requires authentication and CSRF. Request may contain either or both fields:

```json
{"nickname":"たろう","avatar_key":"avatar_02"}
```

Success `200`: `{"user":{"id":"usr_123","nickname":"たろう","avatar_key":"avatar_02","updated_at":"2026-10-09T10:10:00+08:00"}}`. Errors: `401 unauthenticated`, `403 csrf_failed`, `422 validation_error`.

### `POST /api/me/change-email`

Requires authentication and CSRF. Request: `{"email":"new@example.com","password":"current secure password"}`. Success `202`:

```json
{"message":"新しいメールアドレスに確認リンクを送信しました。","pending_email":"n***@example.com","expires_at":"2026-10-09T10:40:00+08:00"}
```

The current email remains authoritative until confirmation. Errors: `401 unauthenticated`, `403 csrf_failed`, `403 invalid_password`, `409 email_in_use`, `422 validation_error`, `429 rate_limited`.

### `POST /api/me/confirm-email-change`

Request: `{"token":"<one-time-token>"}`. Requires authentication and CSRF. Success `200`:

```json
{"user":{"id":"usr_123","email":"new@example.com","masked_email":"n***@example.com","updated_at":"2026-10-09T10:12:00+08:00"},"message":"メールアドレスを変更しました。"}
```

Errors: `400 invalid_or_expired_token`, `401 unauthenticated`, `403 csrf_failed`, `409 email_in_use`.

### `POST /api/me/change-password`

Requires authentication and CSRF. Request: `{"current_password":"current secure password","new_password":"a different secure password"}`. Success `200` revokes the current session and clears its cookie:

```json
{"message":"パスワードを変更しました。再度ログインしてください。"}
```

Errors: `401 unauthenticated`, `403 csrf_failed`, `403 invalid_password`, `422 validation_error`.

### `GET /api/me/preferences`

Success `200`:

```json
{"preferences":{"sound_enabled":true,"volume":70,"show_reading":true,"autoplay_title_audio":false,"autoplay_example_audio":false,"theme":"system","updated_at":"2026-10-09T10:00:00+08:00"}}
```

Defaults for a missing row are those shown above. `volume` is an integer from 0 through 100; `theme` is `system` or `light`. Errors: `401 unauthenticated`.

### `PUT /api/me/preferences`

Requires authentication and CSRF. Request contains all preference values:

```json
{"sound_enabled":true,"volume":55,"show_reading":false,"autoplay_title_audio":true,"autoplay_example_audio":false,"theme":"light"}
```

Success `200`: `{"preferences":{"sound_enabled":true,"volume":55,"show_reading":false,"autoplay_title_audio":true,"autoplay_example_audio":false,"theme":"light","updated_at":"2026-10-09T10:15:00+08:00"}}`. Errors: `401 unauthenticated`, `403 csrf_failed`, `422 validation_error`.

### `GET /api/me/summary`

Success `200` contains only the real personal-center summary:

```json
{"cumulative_learning_days":12,"puzzle_reward_count":4}
```

Errors: `401 unauthenticated`.

### `POST /api/me/clear-learning-data`

Requires authentication, CSRF, current password, and explicit confirmation. Request: `{"password":"current secure password","confirm":true}`. Success `200`:

```json
{"message":"学習データを削除しました。","deleted":{"practice_sessions":12,"wrong_answers":3,"ordinary_learning_days":2},"preserved":{"account":true,"preferences":true,"puzzle_rewards":4,"reward_qualified_days":2},"cumulative_learning_days":2}
```

The operation is transactional and idempotent for repeated submissions; it preserves earned puzzle rewards and reward-qualified days. Errors: `401 unauthenticated`, `403 csrf_failed`, `403 invalid_password`, `422 confirmation_required`.

### `POST /api/me/request-deletion`

Requires authentication, CSRF, current password, and explicit confirmation. Request: `{"password":"current secure password","confirm":true}`. Success `202`:

```json
{"status":"pending_deletion","deletion_requested_at":"2026-10-09T10:20:00+08:00","deletion_scheduled_at":"2026-10-23T10:20:00+08:00","cancel_endpoint":"/api/me/cancel-deletion"}
```

Learning is unavailable during the 14-day waiting period; the account may log in to its status screen and cancel. After 14 days, finalization removes PII and account-scoped learning data and retains only anonymized security audit evidence. Errors: `401 unauthenticated`, `403 csrf_failed`, `403 invalid_password`, `422 confirmation_required`, `409 deletion_already_pending`.

### `POST /api/me/cancel-deletion`

Requires authentication and CSRF before the scheduled finalization. Request: `{"confirm":true}`. Success `200`:

```json
{"status":"active","deletion_requested_at":null,"message":"アカウントの削除申請を取り消しました。"}
```

Errors: `401 unauthenticated`, `403 csrf_failed`, `409 no_pending_deletion`, `410 deletion_window_expired`.

## Local-admin and development-mail routes

These routes are available only when the configured service host is loopback (`localhost`, a loopback IP such as `127.0.0.1`, or `::1`). Proxy and request headers do not change this boundary. On a non-loopback configured host, register only `/api/health`, `/api/auth/*`, `/api/me` and `/api/me/*`, `/api/learning/*`, and `/api/audio/public/*`; all other `/api/*`, the admin root `/`, and `/static/*` return a non-disclosing 404. This includes existing cards, imports, puzzles, integrations, and admin-audio interfaces. This v1 local-admin boundary is not a production admin-auth design.

### `GET /api/users?q=&status=&page=&page_size=`

Query: optional Unicode case-insensitive `q` matches a literal substring of email or nickname; optional `status` is a canonical user state; `page` defaults to 1 (minimum 1) and `page_size` defaults to 50 and is limited to 1–100. Results have stable ascending `created_at`, then `id` order. Success `200`:

```json
{"items":[{"id":"usr_123","email":"Taro@example.com","masked_email":"T***@example.com","nickname":"太郎","avatar_key":"avatar_01","status":"active","email_verified_at":"2026-10-09T10:05:00+08:00","deletion_requested_at":null,"created_at":"2026-10-09T10:00:00+08:00","updated_at":"2026-10-09T10:05:00+08:00"}],"page":1,"page_size":50,"total":1}
```

Never return password/hash, session/token material, or full audit secrets. Errors: `422 validation_error`; when not bound to loopback, the route is unregistered and returns a non-disclosing HTTP 404 with `{"detail":"Not Found"}`.

### `GET /api/users/{user_id}`

Success `200`:

```json
{"user":{"id":"usr_123","email":"Taro@example.com","masked_email":"T***@example.com","nickname":"太郎","avatar_key":"avatar_01","status":"active","email_verified_at":"2026-10-09T10:05:00+08:00","deletion_requested_at":null,"created_at":"2026-10-09T10:00:00+08:00","updated_at":"2026-10-09T10:05:00+08:00"},"recent_security_events":[{"event":"login_session_replaced","created_at":"2026-10-09T10:06:00+08:00","result":"success"}]}
```

Only necessary security audit outcomes may be shown, limited to the 20 latest recognized events for this user, with newest first. No free-form audit fields or identifiers are returned. Pending-deletion users also include `deletion_scheduled_at`. Errors: `404 user_not_found`; off loopback, the route is unregistered and returns a non-disclosing HTTP 404 with `{"detail":"Not Found"}`.

### `POST /api/users/{user_id}/disable`

Request: `{"reason":"support review"}` (`reason` optional, max 200 characters). Success `200`: `{"user_id":"usr_123","status":"disabled","disabled_at":"2026-10-09T10:30:00+08:00"}`. Active and pending-verification accounts may be disabled. Revokes active sessions and records `admin_user_disabled` in the same transaction. Free-form reasons are validated but never persisted or returned because they may contain credentials. Disabled and pending-deletion accounts return `409 invalid_state`. Errors: `404 user_not_found`, `409 invalid_state`; off loopback, the route is unregistered and returns a non-disclosing HTTP 404 with `{"detail":"Not Found"}`.

### `POST /api/users/{user_id}/restore`

Request: `{"reason":"review complete"}` (`reason` optional, max 200 characters). Success `200`: `{"user_id":"usr_123","status":"active","restored_at":"2026-10-09T10:35:00+08:00"}`. Only disabled accounts can be restored, recording `admin_user_restored`; no session is reinstated. A user without verified email returns to `pending_verification`; a pending-deletion account is not restored through this endpoint. Reasons follow the same validation-only rule as disable. Errors: `404 user_not_found`, `409 invalid_state`; off loopback, the route is unregistered and returns a non-disclosing HTTP 404 with `{"detail":"Not Found"}`.

### `GET /api/dev-mail`

Loopback and filesystem backend only. Query pagination uses `page` default 1 (minimum 1) and `page_size` default 50, range 1–100. Results have descending creation-time and id order. Success `200`:

```json
{"items":[{"id":"mail_123","to":"Taro@example.com","template":"verify_email","created_at":"2026-10-09T10:00:00+08:00","expires_at":"2026-10-10T10:00:00+08:00"}],"page":1,"page_size":50,"total":1}
```

The development outbox is filesystem-local, never committed, and never sends to a real mailbox. Errors: `422 validation_error`; off loopback or with a non-filesystem backend, the route is unregistered and returns a non-disclosing HTTP 404 with `{"detail":"Not Found"}`.

### `GET /api/dev-mail/{message_id}`

Loopback and filesystem backend only. Success `200`:

```json
{"id":"mail_123","to":"Taro@example.com","template":"verify_email","subject":"メールアドレスの確認","text":"確認リンク: http://127.0.0.1:8766/#/verify-email?token=<one-time-token>","created_at":"2026-10-09T10:00:00+08:00","expires_at":"2026-10-10T10:00:00+08:00"}
```

Errors: `404 message_not_found`; off loopback or with a non-filesystem backend, the route is unregistered and returns a non-disclosing HTTP 404 with `{"detail":"Not Found"}`. Read only explicit fields from valid `mail_<32 lowercase hex digits>.json` messages. Reject symlinks, malformed records, invalid dates/recipients/templates/subjects, or links that do not match the configured public-origin account flow and one-time-token format. Invalid records are omitted from the list. Return JSON strings without HTML escaping so links remain usable; the admin renderer must escape text and attributes. Only this local detail route intentionally exposes the one-time mail link. Never expose password, session/CSRF credentials, or stored hashes. User and mail success responses use `Cache-Control: no-store`. Never expose outbox storage through a non-loopback route.
