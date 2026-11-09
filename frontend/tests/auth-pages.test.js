import test from 'node:test';
import assert from 'node:assert/strict';
import { createAuthPageController, renderAuthPage, bindAuthPageEvents } from '../components/auth-pages.js';
import { createAuthSession } from '../lib/auth-session.js';

const tick = () => new Promise(resolve => setImmediate(resolve));
test('login prevents duplicate submissions while busy and returns to session-approved intent', async () => {
  let release, calls = 0; const destinations = [];
  const page = createAuthPageController({ route: 'login', authSession: { login: () => { calls++; return new Promise(resolve => { release = resolve; }); } }, onNavigate: hash => destinations.push(hash) });
  const submitted = page.submit({ email: 'a@example.com', password: 'password 123', remember_me: true });
  assert.equal(page.getState().phase, 'busy');
  assert.match(renderAuthPage('login', page.getState()), /aria-busy="true"/);
  assert.match(renderAuthPage('login', page.getState()), /type="submit"[^>]*disabled/);
  await page.submit({ email: 'a@example.com', password: 'password 123' }); assert.equal(calls, 1);
  release('#/rewards'); await submitted; assert.deepEqual(destinations, ['#/rewards']);
});

test('validation is announced and linked to invalid fields without submitting', async () => {
  let calls = 0;
  const page = createAuthPageController({ route: 'register', accountApi: { register: async () => { calls++; } } });
  await page.submit({ email: 'bad', password: 'short', nickname: '' });
  const html = renderAuthPage('register', page.getState());
  assert.equal(calls, 0); assert.equal(page.getState().code, 'validation_error');
  assert.match(html, /role="alert"[^>]*tabindex="-1"/);
  assert.match(html, /name="email"[^>]*aria-invalid="true"[^>]*aria-describedby="auth-email-error"/);
  assert.match(html, /id="auth-email-error"/);
});

test('registration and recovery show generic accepted states without identifying an account', async () => {
  const api = { register: async () => ({ accepted: true, message: '如果该邮箱可以注册，我们已发送验证邮件。' }), forgotPassword: async () => ({ message: '対象のアカウントがある場合、再設定メールを送信します。' }), resendVerification: async () => ({ message: '対象のアカウントがある場合、確認メールを送信します。' }) };
  for (const route of ['register', 'forgot-password', 'verify-email']) {
    const page = createAuthPageController({ route, accountApi: api });
    await page.submit({ email: 'a@example.com', password: 'password 123', nickname: '太郎' });
    assert.equal(page.getState().phase, 'success');
    assert.match(renderAuthPage(route, page.getState()), /role="status"/);
    assert.doesNotMatch(renderAuthPage(route, page.getState()), /已注册|注册成功|用户编号/);
  }
});

for (const code of ['invalid_or_expired_token', 'token_already_used', 'network_error', 'rate_limited']) test(`verification surfaces ${code} and offers recovery`, async () => {
  const page = createAuthPageController({ route: 'verify-email', token: 'one-time', accountApi: { verifyEmail: async () => { throw Object.assign(new Error('private server detail'), { code, retryAfter: 60 }); } } });
  await page.start();
  assert.equal(page.getState().code, code);
  const html = renderAuthPage('verify-email', page.getState());
  assert.match(html, /role="alert"/); assert.match(html, /name="email"/);
  assert.doesNotMatch(html, /one-time|private server detail/);
});

test('reset requires a link and matching long passwords and clears login identity after success', async () => {
  let payload, cleared = 0;
  const missing = createAuthPageController({ route: 'reset-password' });
  await missing.submit({ new_password: 'password 123', confirm_password: 'password 123' });
  assert.equal(missing.getState().code, 'invalid_or_expired_token');
  const page = createAuthPageController({ route: 'reset-password', token: 'one-time', accountApi: { resetPassword: async value => { payload = value; return {}; } }, authSession: { clear(options) { assert.deepEqual(options, { preserveIntent: true }); cleared++; } } });
  await page.submit({ new_password: 'password 123', confirm_password: 'different 123' });
  assert.equal(page.getState().code, 'validation_error');
  await page.submit({ new_password: 'password 123', confirm_password: 'password 123' });
  assert.deepEqual(payload, { token: 'one-time', new_password: 'password 123' }); assert.equal(cleared, 1);
  assert.match(renderAuthPage('reset-password', page.getState()), /data-route="login"/);
});

test('restricted status exposes only allowed actions and cancellation refreshes server identity', async () => {
  const user = { status: 'pending_deletion', deletion_scheduled_at: '2026-10-23T10:20:00+08:00' }; let canceled = 0, refreshed = 0; const destinations = [];
  const page = createAuthPageController({ route: 'account-status', user, accountApi: { cancelDeletion: async () => { canceled++; } }, authSession: { refresh: async () => { refreshed++; }, resume: () => '#/learning/cards' }, onNavigate: hash => destinations.push(hash) });
  const html = renderAuthPage('account-status', page.getState());
  assert.match(html, /撤销注销/); assert.match(html, /14 天/); assert.doesNotMatch(html, /data-route="me"|设置|设备列表/);
  await page.submit({}, 'cancel-deletion'); assert.equal(canceled, 1); assert.equal(refreshed, 1); assert.deepEqual(destinations, ['#/learning/cards']);
  assert.doesNotMatch(renderAuthPage('account-status', { user: { status: 'disabled' } }), /撤销注销/);
});

test('event binding submits named fields, focuses errors and toggles password visibility', async () => {
  const listeners = new Map(); let focused = 0;
  const input = { type: 'password' }; const toggle = { dataset: { passwordTarget: 'password' }, addEventListener(type, fn) { listeners.set('toggle', fn); }, setAttribute(name, value) { this[name] = value; }, textContent: '' };
  const form = { elements: { namedItem: name => ({ value: name === 'email' ? 'bad' : 'short', checked: true }) }, addEventListener(type, fn) { listeners.set('submit', fn); } };
  const root = { querySelector: selector => selector === '[data-auth-form]' ? form : selector === '[name="password"]' ? input : { focus() { focused++; } }, querySelectorAll: selector => selector === '[data-password-target]' ? [toggle] : [] };
  const page = createAuthPageController({ route: 'login', onChange: () => { bindAuthPageEvents(root, page); } });
  bindAuthPageEvents(root, page);
  listeners.get('toggle')(); assert.equal(input.type, 'text'); assert.equal(toggle['aria-pressed'], 'true');
  await listeners.get('submit')({ preventDefault() {} }); await tick(); assert.ok(focused > 0);
});

test('leaving a verification page prevents a late response from stripping a newer link', async () => {
  let release, tokenUsed = 0;
  const page = createAuthPageController({ route: 'verify-email', token: 'first-token', accountApi: { verifyEmail: () => new Promise(resolve => { release = resolve; }) }, onTokenUsed: () => { tokenUsed++; } });
  const pending = page.start(); page.dispose(); release({}); await pending;
  assert.equal(tokenUsed, 0);
});

test('a network failure while verifying the link permits retrying that exact link', async () => {
  let attempts = 0;
  const page = createAuthPageController({ route: 'verify-email', token: 'retry-token', accountApi: { verifyEmail: async ({ token }) => { assert.equal(token, 'retry-token'); if (++attempts === 1) throw Object.assign(new Error(), { code: 'network_error' }); return {}; } } });
  await page.start(); assert.match(renderAuthPage('verify-email', page.getState()), /data-auth-action="verify"/);
  await page.submit({}, 'verify'); assert.equal(page.getState().phase, 'success'); assert.equal(attempts, 2);
});

test('after cancellation succeeds a failed identity refresh retries the read without repeating the mutation', async () => {
  let cancels = 0, refreshes = 0; const destinations = [];
  const page = createAuthPageController({ route: 'account-status', user: { status: 'pending_deletion' },
    accountApi: { cancelDeletion: async () => { cancels++; } },
    authSession: { refresh: async () => { if (++refreshes === 1) throw Object.assign(new Error(), { code: 'network_error' }); }, resume: () => '#/learning', handleError: () => false }, onNavigate: hash => destinations.push(hash) });
  await page.submit({}, 'cancel-deletion'); assert.equal(page.getState().phase, 'error');
  await page.submit({}, 'cancel-deletion'); assert.equal(cancels, 1); assert.equal(refreshes, 2); assert.deepEqual(destinations, ['#/learning']);
});

for (const staleFirst of [true, false]) test(`cancellation forces a post-mutation identity read despite an overlapping focus refresh; stale first=${staleFirst}`, async () => {
  const active = { id: 'a', status: 'active', email_verified_at: '2026-10-10T00:00:00Z' };
  const pending = { ...active, status: 'pending_deletion', deletion_requested_at: '2026-10-09T00:00:00Z' };
  const reads = []; let cancels = 0; const destinations = [];
  const accountApi = {
    me: () => { if (!reads.length) { reads.push(null); return Promise.resolve({ user: pending }); } return new Promise(resolve => reads.push(resolve)); },
    cancelDeletion: async () => { cancels++; return { status: 'active' }; }
  };
  const session = createAuthSession({ accountApi }); await session.refresh();
  session.guard('#/rewards');
  const page = createAuthPageController({ route: 'account-status', user: session.getState().user, accountApi, authSession: session, onNavigate: hash => destinations.push(hash) });
  const focusRefresh = session.refresh();
  const cancellation = page.submit({}, 'cancel-deletion');
  await tick();
  assert.equal(reads.length, 3, 'cancellation must start a fresh /api/me rather than join the pre-mutation read');
  await page.submit({}, 'cancel-deletion'); assert.equal(cancels, 1);
  if (staleFirst) { reads[1]({ user: pending }); await focusRefresh; reads[2]({ user: active }); }
  else { reads[2]({ user: active }); await cancellation; reads[1]({ user: pending }); }
  await Promise.all([focusRefresh, cancellation]);
  assert.equal(session.getState().user.status, 'active'); assert.equal(session.guard('#/rewards'), '#/rewards');
  assert.deepEqual(destinations, ['#/rewards']); assert.equal(cancels, 1);
});
