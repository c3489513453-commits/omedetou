import test from 'node:test';
import assert from 'node:assert/strict';
import { createAccountApi } from '../data/account-api.js';

test('account requests use same-origin cookies and read fresh CSRF only for authenticated writes', async () => {
  const calls = [];
  let cookie = 'other_csrf=no; omedetou_csrf=first%2Dvalue; omedetou_session=opaque';
  const api = createAccountApi({ fetchImpl: async (url, options) => {
    calls.push([url, options]); return { ok: true, json: async () => ({ user: { id: 'a' } }) };
  }, readCookie: () => cookie });
  await api.me();
  await api.login({ email: 'a@example.com', password: 'password 123', remember_me: true });
  await api.updateProfile({ nickname: '太郎' });
  cookie = 'omedetou_csrf=rotated';
  await api.cancelDeletion();
  assert.deepEqual(calls.map(([url]) => url), ['/api/me', '/api/auth/login', '/api/me/profile', '/api/me/cancel-deletion']);
  for (const [, options] of calls) assert.equal(options.credentials, 'same-origin');
  assert.equal(calls[0][1].headers['X-CSRF-Token'], undefined);
  assert.equal(calls[1][1].headers['X-CSRF-Token'], undefined);
  assert.equal(calls[2][1].headers['X-CSRF-Token'], 'first-value');
  assert.equal(calls[3][1].headers['X-CSRF-Token'], 'rotated');
  assert.equal(calls[2][1].method, 'PATCH');
  assert.deepEqual(JSON.parse(calls[3][1].body), { confirm: true });
});

for (const [method, status, code, expected] of [
  ['me', 401, 'unauthenticated', 'session_expired'], ['me', 401, 'session_replaced', 'session_replaced'],
  ['login', 401, 'invalid_credentials', 'invalid_credentials'], ['verifyEmail', 409, 'token_already_used', 'token_already_used'],
  ['resetPassword', 400, 'invalid_or_expired_token', 'invalid_or_expired_token'], ['login', 403, 'account_disabled', 'account_disabled']
]) test(`${method} preserves ${code} with HTTP status`, async () => {
  const api = createAccountApi({ fetchImpl: async () => ({ ok: false, status, json: async () => ({ code, detail: 'server detail' }), headers: { get: () => '120' } }) });
  await assert.rejects(api[method]({}), error => error.status === status && error.code === expected && error.serverCode === code && error.retryAfter === 120);
});

test('network and malformed-cookie failures are safe and retryable', async () => {
  const api = createAccountApi({ fetchImpl: async () => { throw new TypeError('offline'); }, readCookie: () => 'omedetou_csrf=%ZZ' });
  await assert.rejects(api.logout(), error => error.code === 'network_error');
});

test('all current-account methods target the contract without client owner IDs', async () => {
  const calls = [];
  const api = createAccountApi({ fetchImpl: async (url, options) => { calls.push([url, options.method]); return { ok: true, json: async () => ({}) }; } });
  await api.register({}); await api.verifyEmail({}); await api.resendVerification({}); await api.forgotPassword({}); await api.resetPassword({});
  await api.logout(); await api.changeEmail({}); await api.confirmEmailChange({}); await api.changePassword({});
  await api.preferences(); await api.updatePreferences({}); await api.summary(); await api.clearLearningData({}); await api.requestDeletion({});
  assert.deepEqual(calls, [
    ['/api/auth/register', 'POST'], ['/api/auth/verify-email', 'POST'], ['/api/auth/resend-verification', 'POST'],
    ['/api/auth/forgot-password', 'POST'], ['/api/auth/reset-password', 'POST'], ['/api/auth/logout', 'POST'],
    ['/api/me/change-email', 'POST'], ['/api/me/confirm-email-change', 'POST'], ['/api/me/change-password', 'POST'],
    ['/api/me/preferences', 'GET'], ['/api/me/preferences', 'PUT'], ['/api/me/summary', 'GET'],
    ['/api/me/clear-learning-data', 'POST'], ['/api/me/request-deletion', 'POST']
  ]);
});
