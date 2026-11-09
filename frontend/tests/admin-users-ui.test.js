import test from 'node:test';
import assert from 'node:assert/strict';
import {
  usersMarkup, userDetailMarkup, devMailMarkup, devMailDetailMarkup,
  renderUserManagement, renderDevMailManagement,
} from '../../src/omedetou_admin/static/users-ui.js';

const origin = 'http://127.0.0.1:8766';
const now = new Date('2026-10-10T08:00:00Z');
const user = {
  id: 'usr_123', email: 'Taro@example.com', masked_email: 'T***@example.com',
  nickname: '太郎', avatar_key: 'avatar_01', status: 'active',
  email_verified_at: '2026-10-09T08:00:00+00:00', deletion_requested_at: null,
  created_at: '2026-10-09T08:00:00+00:00', updated_at: '2026-10-09T08:00:00+00:00',
};
const list = { items: [user], total: 101, page: 2, page_size: 50 };
const mail = {
  id: 'mail_0123456789abcdef0123456789abcdef', to: 'Taro@example.com', template: 'verify_email',
  subject: 'メールアドレスの確認', text: `確認リンク: ${origin}/#/verify-email?token=${'a'.repeat(43)}`,
  created_at: '2026-10-09T08:00:00+00:00', expires_at: '2026-10-10T08:00:00+00:00',
};

for (const [render, title] of [[usersMarkup, '用户'], [devMailMarkup, '邮件']]) {
  test(`${title} loading, empty and escaped failures remain distinct status surfaces`, () => {
    assert.match(render({phase: 'loading'}), /role="status"[^>]*>正在加载/);
    assert.match(render({phase: 'ready', data: {items: [], total: 0, page: 1, page_size: 50}}), /暂无/);
    const failed = render({phase: 'error', error: '<img src=x onerror=alert(1)>'});
    assert.match(failed, /role="status"/);
    assert.match(failed, /&lt;img/);
    assert.match(failed, /data-retry/);
    assert.doesNotMatch(failed, /<img|暂无/);
  });
}

test('users escape nickname, email, identifiers and filter attributes without projecting secrets', () => {
  const unsafe = {...user, id: 'x" onclick="evil', nickname: '<img src=x>', email: '<script>@example.com',
    password_hash: 'secret-password', token_hash: 'secret-token', session_token: 'secret-session', csrf_token: 'secret-csrf', signature: 'secret-extra'};
  const html = usersMarkup({phase: 'ready', data: {...list, items: [unsafe]}, q: '" autofocus <b>'});
  assert.match(html, /&lt;img src=x&gt;/);
  assert.match(html, /&lt;script&gt;@example.com/);
  assert.match(html, /value="&quot; autofocus &lt;b&gt;"/);
  assert.match(html, /href="#\/users\/x%22%20onclick%3D%22evil\?/);
  assert.doesNotMatch(html, /<img|<script|secret-|password_hash|token_hash|session_token|csrf_token/);
});

for (const [status, label, action] of [
  ['active', '正常', 'disable'], ['pending_verification', '待验证', 'disable'],
  ['disabled', '已禁用', 'restore'], ['pending_deletion', '等待注销', null],
]) {
  test(`detail presents ${status} with only the allowed action`, () => {
    const html = userDetailMarkup({phase: 'ready', data: {user: {...user, status}, recent_security_events: []}});
    assert.match(html, new RegExp(label));
    if (action) assert.match(html, new RegExp(`data-user-action="${action}"`));
    else assert.doesNotMatch(html, /data-user-action/);
    assert.match(html, /role="status"/);
  });
}

test('deletion countdown uses the scheduled timestamp and shows overdue processing honestly', () => {
  const deleting = {...user, status: 'pending_deletion', deletion_requested_at: '2026-09-28T09:00:00Z', deletion_scheduled_at: '2026-10-12T09:00:00Z'};
  assert.match(userDetailMarkup({phase: 'ready', data: {user: deleting}, now}), /剩余 2 天 1 小时/);
  assert.match(usersMarkup({phase: 'ready', data: {...list, items: [deleting]}, now}), /剩余 2 天 1 小时/);
  assert.match(userDetailMarkup({phase: 'ready', data: {user: deleting}, now: new Date('2026-10-13T00:00:00Z')}), /等待后台处理/);
  assert.match(userDetailMarkup({phase: 'ready', data: {user: {...deleting, deletion_scheduled_at: 'bad'}}}), /注销时间暂不可用/);
});

test('detail projects recognized audit outcomes and no free-form credential fields', () => {
  const html = userDetailMarkup({phase: 'ready', data: {user: {...user, password_hash: 'secret-password'},
    recent_security_events: [
      {event: 'admin_user_disabled', result: 'success', created_at: user.created_at, token_hash: 'secret-token'},
      {event: 'secret-session', result: 'success', created_at: user.created_at},
    ], csrf_token: 'secret-csrf'}});
  assert.match(html, /后台禁用账号/);
  assert.match(html, /成功/);
  assert.doesNotMatch(html, /secret-|password_hash|token_hash|csrf_token/);
});

test('user filters and pagination reflect server page sizes and retain query on detail/back links', () => {
  const html = usersMarkup({phase: 'ready', data: list, q: '太郎', status: 'active'});
  assert.match(html, /value="active" selected/);
  assert.match(html, /第 2 \/ 3 页/);
  assert.match(html, /data-page="1"/);
  assert.match(html, /data-page="3"/);
  assert.match(html, /href="#\/users\/usr_123\?q=%E5%A4%AA%E9%83%8E&amp;status=active&amp;page=2"/);
  assert.match(userDetailMarkup({phase: 'ready', data: {user}, query: new URLSearchParams('q=太郎&status=active&page=2')}), /href="#\/users\?q=%E5%A4%AA%E9%83%8E&amp;status=active&amp;page=2"/);
});

test('mail lists display local-only delivery disclaimer and metadata without exposing detail tokens', () => {
  const html = devMailMarkup({phase: 'ready', data: {...list, items: [{...mail, to: '<b>@example.com', password_hash: 'secret-password'}]}});
  assert.match(html, /本地开发/);
  assert.match(html, /不代表真实邮件已送达/);
  assert.match(html, /&lt;b&gt;@example.com/);
  assert.match(html, /邮箱验证/);
  assert.doesNotMatch(html, /token=|secret-|メールアドレス/);
});

for (const [template, route, subject] of [
  ['verify_email', 'verify-email', 'メールアドレスの確認'],
  ['reset_password', 'reset-password', 'パスワードの再設定'],
  ['change_email', 'confirm-email-change', '新しいメールアドレスの確認'],
]) {
  test(`validated ${template} detail offers only its configured account-flow link`, () => {
    const message = {...mail, template, subject, text: `確認リンク: ${origin}/#/${route}?token=${'a'.repeat(43)}`, token_hash: 'secret-token'};
    const html = devMailDetailMarkup({phase: 'ready', data: message, publicOrigin: origin});
    assert.match(html, new RegExp(`href="http://127.0.0.1:8766/#/${route}\\?token=a{43}"`));
    assert.match(html, /rel="noopener noreferrer"/);
    assert.doesNotMatch(html, /secret-|token_hash/);
  });
}

test('mail link validation rejects other origins, credentials, paths, schemes, token mutations and malformed projections', () => {
  const bad = [
    {...mail, text: mail.text.replace(origin, 'https://evil.example')},
    {...mail, text: mail.text.replace(origin, 'http://127.0.0.1:9999')},
    {...mail, text: mail.text.replace(origin, 'http://evil@127.0.0.1:8766')},
    {...mail, text: mail.text.replace('/#/verify-email', '/other/#/verify-email')},
    {...mail, text: mail.text.replace('verify-email', 'reset-password')},
    {...mail, text: '確認リンク: javascript:alert(1)'},
    {...mail, text: mail.text + '&csrf_token=secret'}, {...mail, text: mail.text + '\n<script>evil</script>'},
    {...mail, subject: '<img src=x>'}, {...mail, id: '../secret'},
    {...mail, to: 'invalid'}, {...mail, expires_at: 'bad'}, {...mail, created_at: '2026-10-09T08:00:00'},
    {...mail, template: 'unexpected'}, {...mail, subject: null},
  ];
  for (const data of bad) {
    const html = devMailDetailMarkup({phase: 'ready', data, publicOrigin: origin});
    assert.doesNotMatch(html, /href="(?:http|javascript)|<script|<img|secret/);
    assert.match(html, /邮件内容无效/);
  }
  for (const publicOrigin of ['', 'javascript:alert(1)', origin + '/unexpected', origin + '?q=x']) {
    assert.doesNotMatch(devMailDetailMarkup({phase: 'ready', data: mail, publicOrigin}), /href="http/);
  }
});

// Node has no browser DOM. These small event surfaces retain the real renderer,
// async transitions, URL construction, and action behavior under test.
function surface() {
  const nodes = new Map();
  const root = {innerHTML: '', querySelector(selector) { return nodes.get(selector) ?? null; },
    querySelectorAll(selector) { return nodes.get(selector) ?? []; }};
  const node = (selector, extra = {}) => {
    const item = {...extra, disabled: false, textContent: '', handlers: {},
      addEventListener(event, handler) { this.handlers[event] = handler; }};
    nodes.set(selector, item); return item;
  };
  return {root, node};
}

function assertFilterControlsDisabled(html, disabled) {
  const controls = [html.match(/<input\b[^>]*data-user-search[^>]*>/)?.[0],
    html.match(/<select\b[^>]*data-user-status[^>]*>/)?.[0],
    html.match(/<button\b[^>]*type="submit"[^>]*>/)?.[0]];
  for (const control of controls) {
    assert.ok(control, 'filter control must be rendered');
    assert.equal(/\bdisabled\b/.test(control), disabled, control);
  }
}

test('user search and status controls are disabled until ready, including after errors', () => {
  assertFilterControlsDisabled(usersMarkup({phase: 'loading'}), true);
  assertFilterControlsDisabled(usersMarkup({phase: 'error', error: 'offline'}), true);
  assertFilterControlsDisabled(usersMarkup({phase: 'ready', data: list}), false);
});

test('loading and failed filters prevent native submits and cannot navigate until successful retry', async () => {
  const {root, node} = surface();
  const form = node('[data-user-filters]');
  node('[data-user-search]', {value: 'new name'});
  const status = node('[data-user-status]', {value: 'disabled'});
  const retry = node('[data-retry]');
  const destinations = [];
  let rejectRead, resolveRead, reads = 0;
  const pending = renderUserManagement(root, {
    query: new URLSearchParams('q=old&status=active&page=2'),
    navigate: path => destinations.push(path),
    request: () => new Promise((resolve, reject) => {reads++; resolveRead = resolve; rejectRead = reject;}),
  });
  const assertUnavailable = () => {
    let prevented = false;
    assert.equal(typeof form.handlers.submit, 'function', 'guard native form submission in unavailable states');
    form.handlers.submit({preventDefault() {prevented = true;}});
    assert.equal(prevented, true);
    status.handlers.change();
    assert.deepEqual(destinations, []);
    assertFilterControlsDisabled(root.innerHTML, true);
  };
  assertUnavailable();
  rejectRead(new Error('offline')); await pending;
  assertUnavailable();
  const retrying = retry.handlers.click();
  assertUnavailable();
  resolveRead(list); await retrying;
  assert.equal(reads, 2);
  assertFilterControlsDisabled(root.innerHTML, false);
  let prevented = false;
  form.handlers.submit({preventDefault() {prevented = true;}});
  status.handlers.change();
  assert.equal(prevented, true);
  assert.deepEqual(destinations, ['/users?q=new+name&status=disabled&page=1', '/users?q=old&status=disabled&page=1']);
});

test('search and status changes reset the page while page navigation retains both filters', async () => {
  const {root, node} = surface();
  const search = node('[data-user-search]', {value: 'new name'});
  const status = node('[data-user-status]', {value: 'disabled'});
  const form = node('[data-user-filters]');
  const next = node('[data-page]', {dataset: {page: '3'}});
  // Pagination is a collection; the same event surface is used by each button.
  root.querySelectorAll = selector => selector === '[data-page]' ? [next] : [];
  const destinations = [];
  await renderUserManagement(root, {query: new URLSearchParams('q=old&status=active&page=2'),
    request: async path => {assert.equal(path, '/api/users?q=old&status=active&page=2&page_size=50'); return list;},
    navigate: value => destinations.push(value)});
  form.handlers.submit({preventDefault() {}});
  status.handlers.change();
  next.handlers.click();
  assert.deepEqual(destinations, ['/users?q=new+name&status=disabled&page=1', '/users?q=old&status=disabled&page=1', '/users?q=old&status=active&page=3']);
  assert.equal(search.value, 'new name');
});

test('disable/restore require confirmation, suppress duplicate saving, and reload authoritative detail', async () => {
  for (const action of ['disable', 'restore']) {
    const {root, node} = surface();
    const button = node('[data-user-action]', {dataset: {userAction: action}});
    const message = node('[data-user-message]');
    let approve = false, resolveSave, mutations = 0, reads = 0;
    const request = async (path, options) => {
      if (options?.method === 'POST') {
        assert.equal(path, `/api/users/usr_123/${action}`); assert.equal(options.body, '{}');
        mutations++; return new Promise(resolve => {resolveSave = resolve;});
      }
      assert.equal(path, '/api/users/usr_123'); reads++;
      return {user: {...user, status: reads === 1 ? (action === 'restore' ? 'disabled' : 'active') : (action === 'restore' ? 'active' : 'disabled')}};
    };
    await renderUserManagement(root, {userId: user.id, request, confirmAction: () => approve});
    await button.handlers.click(); assert.equal(mutations, 0);
    approve = true;
    const first = button.handlers.click(); const second = button.handlers.click();
    assert.equal(button.disabled, true); assert.equal(mutations, 1);
    assert.match(message.textContent, /正在保存/);
    resolveSave({status: action === 'restore' ? 'active' : 'disabled'});
    await Promise.all([first, second]);
    assert.equal(reads, 2); assert.match(message.textContent, /已恢复|已禁用/);
    assert.equal(button.disabled, false);
  }
});

test('failed actions report failure without success and re-enable retry', async () => {
  const {root, node} = surface();
  const button = node('[data-user-action]', {dataset: {userAction: 'disable'}});
  const message = node('[data-user-message]');
  await renderUserManagement(root, {userId: user.id, confirmAction: () => true,
    request: async (_path, options) => {if (options) throw new Error('network interrupted'); return {user};}});
  await button.handlers.click();
  assert.equal(button.disabled, false); assert.match(message.textContent, /操作失败：network interrupted/);
  assert.doesNotMatch(message.textContent, /已禁用/);
});

test('list failures provide retry and stale responses cannot overwrite a newer route', async () => {
  const {root, node} = surface(); const retry = node('[data-retry]');
  let reads = 0;
  await renderUserManagement(root, {request: async () => {if (++reads === 1) throw new Error('offline'); return list;}});
  assert.match(root.innerHTML, /offline/);
  await retry.handlers.click(); assert.match(root.innerHTML, /太郎/);
  let resolve, current = true;
  const pending = renderUserManagement(root, {isCurrent: () => current, request: () => new Promise(done => {resolve = done;})});
  current = false; root.innerHTML = 'new route'; resolve(list); await pending;
  assert.equal(root.innerHTML, 'new route');
});

test('mail controller consumes trusted config and encodes only selected message ids', async () => {
  const {root} = surface();
  await renderDevMailManagement(root, {messageId: mail.id, publicOrigin: origin,
    request: async path => {assert.equal(path, '/api/dev-mail/' + mail.id); return mail;}});
  assert.match(root.innerHTML, /href="http:\/\/127.0.0.1:8766/);
  await renderDevMailManagement(root, {messageId: mail.id, publicOrigin: 'https://other.example', request: async () => mail});
  assert.doesNotMatch(root.innerHTML, /href="http/);
});
