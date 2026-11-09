import test from 'node:test';
import assert from 'node:assert/strict';
import { createAppController } from '../app.js';

// The existing App DOM harness, extended to rebuild real rendered forms on each
// paint. API is the external boundary; App/router/session/controllers/renderers/
// form binding are production code. Real browser/layout acceptance is separate.
const tick = () => new Promise(resolve => setImmediate(resolve));
const user = { id: 'account-a', nickname: '太郎', avatar_key: 'avatar_02', email: 'taro@example.com', masked_email: 't***@example.com', status: 'active', email_verified_at: '2026-10-10' };
const defaults = { sound_enabled: true, volume: 70, show_reading: true, autoplay_title_audio: false, autoplay_example_audio: false, theme: 'system' };

function harness(hash = '#/me') {
  let identity = null, stored = { ...defaults }, summary = { cumulative_learning_days: 0, puzzle_reward_count: 0 };
  const listeners = new Map(), elements = [], forms = [];
  const node = dataset => ({ dataset, handlers: {}, addEventListener(type, handler) { this.handlers[type] = handler; }, focus() {}, setAttribute() {} });
  let html = '';
  const root = { style: {}, contains: () => true, addEventListener() {},
    get innerHTML() { return html; },
    set innerHTML(value) {
      html = value; elements.length = 0; forms.length = 0;
      for (const match of value.matchAll(/data-(route|personal-action|auth-action|password-target)="([^"]+)"/g)) {
        const key = match[1].replace(/-([a-z])/g, (_, letter) => letter.toUpperCase());
        elements.push(node({ [key]: match[2] }));
      }
      for (const match of value.matchAll(/<form\s+(data-auth-form|data-personal-form="([^"]+)")[^>]*>([\s\S]*?)<\/form>/g)) {
        const fields = new Map();
        for (const input of match[3].matchAll(/<(?:input|select)\b([^>]+)>/g)) {
          const name = input[1].match(/name="([^"]+)"/)?.[1];
          if (name) fields.set(name, { value: input[1].match(/value="([^"]*)"/)?.[1] ?? '', checked: /\bchecked\b/.test(input[1]) });
        }
        const form = node(match[2] ? { personalForm: match[2] } : { authForm: '' });
        form.elements = { namedItem: name => fields.get(name) }; forms.push(form);
      }
    },
    querySelectorAll(selector) {
      if (selector === '[data-personal-form]') return forms.filter(form => form.dataset.personalForm);
      const attr = selector.match(/^\[data-([\w-]+)\]$/)?.[1]?.replace(/-([a-z])/g, (_, letter) => letter.toUpperCase());
      return attr ? elements.filter(element => attr in element.dataset) : [];
    },
    querySelector(selector) { return selector === '[data-auth-form]' ? forms.find(form => 'authForm' in form.dataset) : null; }
  };
  const accountApi = {
    async me() { if (!identity) throw { status: 401, code: 'unauthenticated' }; return { user: identity }; },
    async login() { identity = { ...user }; return { user: identity }; },
    async preferences() { return { preferences: stored }; },
    async updatePreferences(values) { stored = { ...values }; return { preferences: stored }; },
    async summary() { return summary; },
    async updateProfile(values) { identity = { ...identity, ...values }; return { user: identity }; },
    async logout() { identity = null; },
    async requestDeletion() { identity = { ...identity, status: 'pending_deletion' }; return { status: 'pending_deletion' }; },
    async cancelDeletion() { identity = { ...identity, status: 'active' }; return { status: 'active' }; }
  };
  const windowLike = { location: { hash }, addEventListener(type, handler) { listeners.set(type, handler); } };
  const app = createAppController({ root, windowLike, accountApi, storage: { getItem: () => 'N3', setItem() {} }, audioPlayer: { stop() {}, dispose() {} } });
  return { root, app, accountApi, windowLike, listeners,
    setIdentity(value) { identity = value; }, setSummary(value) { summary = value; },
    async navigate(target) { windowLike.location.hash = target; app.renderRoute(); await tick(); },
    async click(key, value) { const element = elements.find(item => item.dataset[key] === value); assert.ok(element, `${key}=${value} exists in mounted App`); element.handlers.click(); await tick(); if (key === 'route') { listeners.get('hashchange')(); await tick(); } },
    async submit(kind, values) {
      const form = kind === 'login' ? forms.find(item => 'authForm' in item.dataset) : forms.find(item => item.dataset.personalForm === kind);
      assert.ok(form, `mounted ${kind} form`);
      for (const [key, value] of Object.entries(values)) {
        const field = form.elements.namedItem(key); assert.ok(field, key);
        if (typeof value === 'boolean') field.checked = value;
        else field.value = String(value);
      }
      form.handlers.submit({ preventDefault() {} }); await tick();
    }
  };
}

test('mounted App resumes guarded personal route after login, saves profile/settings and logs out', async () => {
  const h = harness('#/me/profile'); h.app.start(); await tick();
  assert.equal(h.windowLike.location.hash, '#/login');
  assert.match(h.root.innerHTML, /for="auth-email"/); assert.match(h.root.innerHTML, /autocomplete="current-password"/);
  await h.submit('login', { email: user.email, password: 'password 12345' });
  assert.equal(h.windowLike.location.hash, '#/me/profile');
  await h.submit('profile', { nickname: '次郎', avatar_key: 'avatar_06' });
  await h.click('route', 'me'); assert.match(h.root.innerHTML, /次郎/);
  await h.click('route', 'settings');
  await h.submit('preferences', { ...defaults, volume: 23, show_reading: false, theme: 'light' });
  assert.match(h.root.innerHTML, /设置已保存/);
  await h.click('route', 'me'); await h.click('route', 'settings');
  assert.match(h.root.innerHTML, /name="volume"[^>]*value="23"/);
  assert.doesNotMatch(h.root.innerHTML, /name="show_reading" checked/);
  await h.navigate('#/me/security'); await h.click('personalAction', 'logout');
  assert.equal(h.windowLike.location.hash, '#/login'); assert.equal(h.app.authSession.getState().user, null);
});

test('mounted App keeps loading/error distinct from empty and retries using the rendered action', async () => {
  const h = harness(); h.setIdentity(user); let resolveSummary;
  h.accountApi.summary = () => new Promise(resolve => { resolveSummary = resolve; });
  h.app.start(); await tick(); assert.match(h.root.innerHTML, /aria-busy="true"/); assert.doesNotMatch(h.root.innerHTML, />0</);
  resolveSummary({ cumulative_learning_days: 0, puzzle_reward_count: 0 }); await tick();
  assert.match(h.root.innerHTML, /开始学习/);
  h.accountApi.summary = async () => { throw { code: 'network_error' }; };
  await h.navigate('#/me'); assert.match(h.root.innerHTML, /role="alert"/); assert.doesNotMatch(h.root.innerHTML, />0</);
  h.accountApi.summary = async () => ({ cumulative_learning_days: 2, puzzle_reward_count: 1 });
  await h.click('personalAction', 'retry'); assert.match(h.root.innerHTML, />2</); assert.match(h.root.innerHTML, />1</);
});

test('mounted App discards private content on replaced session and restores the intended route after login', async () => {
  const h = harness(); h.setIdentity(user); h.app.start(); await tick();
  h.accountApi.summary = async () => { throw { status: 401, code: 'session_replaced' }; };
  await h.navigate('#/me'); assert.equal(h.windowLike.location.hash, '#/login');
  assert.match(h.root.innerHTML, /其他设备|另一台设备|新设备/); assert.doesNotMatch(h.root.innerHTML, /太郎/);
  h.accountApi.summary = async () => ({ cumulative_learning_days: 0, puzzle_reward_count: 0 });
  await h.submit('login', { email: user.email, password: 'password 12345' });
  assert.equal(h.windowLike.location.hash, '#/me'); assert.match(h.root.innerHTML, /太郎/);
});

test('mounted deletion form requires explicit confirmation, guards learning and cancels through account state', async () => {
  const h = harness('#/me/delete-account'); h.setIdentity(user); h.app.start(); await tick();
  await h.submit('delete', { password: 'password 12345', confirm: false });
  assert.match(h.root.innerHTML, /aria-describedby="personal-confirm-error"/); assert.equal(h.app.authSession.getState().user.status, 'active');
  await h.submit('delete', { password: 'password 12345', confirm: true });
  assert.equal(h.windowLike.location.hash, '#/me/account-status');
  assert.doesNotMatch(h.root.innerHTML, /App 主导航/);
  await h.navigate('#/learning'); assert.equal(h.windowLike.location.hash, '#/me/account-status');
  await h.click('authAction', 'cancel-deletion');
  assert.equal(h.windowLike.location.hash, '#/learning'); assert.equal(h.app.authSession.getState().user.status, 'active');
});
