import test from 'node:test';
import assert from 'node:assert/strict';
import {
  renderPersonalCenter, renderProfilePage, renderSettingsPage, renderSecurityPage,
  renderClearLearningDataPage, renderDeleteAccountPage, renderAboutPage,
  createPersonalCenterController, bindPersonalCenterEvents
} from '../components/personal-center.js';
import { createAuthSession } from '../lib/auth-session.js';
import { renderAppShell } from '../components/app-shell.js';
import { resolveRoute, canonicalHash, safeIntendedHash, routeToken } from '../lib/app-router.js';

const user = { id: 'a', nickname: '太郎', email: 'private@example.com', masked_email: 'p***@example.com', avatar_key: 'avatar_02', status: 'active', email_verified_at: '2026-10-10' };
const preferences = { sound_enabled: true, volume: 70, show_reading: true, autoplay_title_audio: false, autoplay_example_audio: false, theme: 'system', updated_at: '2026-10-10' };
const api = overrides => ({ me: async () => ({ user }), summary: async () => ({ cumulative_learning_days: 12, puzzle_reward_count: 4 }), preferences: async () => ({ preferences }), ...overrides });
const tick = () => new Promise(resolve => setImmediate(resolve));

test('personal home presents a cover, profile, three real statistics and the existing settings routes', () => {
  const html=renderPersonalCenter({phase:'ready',user,summary:{cumulative_learning_days:12,puzzle_reward_count:4,memorized_grammar_count:23}});
  assert.match(html,/personal-home-cover/);assert.match(html,/personal-home-hero/);
  assert.ok(html.indexOf('personal-home-cover')<html.indexOf('personal-avatar'));
  assert.match(html,/>23<\/strong>[\s\S]*背诵语法/);
  assert.doesNotMatch(html,/personal-card personal-home-hero|class="personal-edit"/);
  assert.match(html,/personal-home-cover[^>]*>[\s\S]*<h2[^>]*>太郎<\/h2>[\s\S]*personal-home-profile/);
  assert.match(html,/>12<\/strong>[\s\S]*学习天数/);
  assert.equal((html.match(/class="personal-home-stat"/g)??[]).length,3);
  for(const route of ['profile','settings','security','about','rewards'])assert.match(html,new RegExp(`data-route="${route}"`));
  const missing=renderPersonalCenter({phase:'ready',user,summary:{cumulative_learning_days:12,puzzle_reward_count:4}});
  assert.match(missing,/>—<\/strong>[\s\S]*背诵语法/);
});

test('profile identity refresh waits for dispatched settings persistence before an ordinary settings reload', async () => {
  let persisted = { ...preferences }, finish, reads = 0;
  const accountApi = api({
    preferences: async () => { reads++; return { preferences: persisted }; },
    updatePreferences: values => new Promise(resolve => { finish = () => { persisted = { ...values }; resolve({ preferences: persisted }); }; }),
    updateProfile: async () => ({ user })
  });
  const authSession = createAuthSession({ accountApi }); await authSession.refresh();
  const old = createPersonalCenterController({ route: 'settings', accountApi, authSession }); await old.start();
  const save = old.submit({ ...preferences, volume: 20 }, 'preferences'); old.dispose();
  const profile = createPersonalCenterController({ route: 'profile', accountApi, authSession }); await profile.start();
  await profile.submit({ nickname: user.nickname, avatar_key: user.avatar_key }, 'profile');
  assert.equal(authSession.getState().preferences, null);
  const reopened = createPersonalCenterController({ route: 'settings', accountApi, authSession });
  const load = reopened.start(); await tick();
  finish(); await save; await load;
  assert.equal(persisted.volume, 20); assert.equal(reopened.getState().preferences.volume, 20);
  assert.equal(authSession.getState().preferences.volume, 20);
  assert.equal((await authSession.loadPreferences()).volume, 20); assert.equal(reads, 2);
});

test('reopened settings retain the old successful baseline when the queued newer write fails', async () => {
  const pending = [];
  const accountApi = api({ updatePreferences: values => new Promise((resolve, reject) => pending.push({ values, resolve, reject })) });
  const authSession = createAuthSession({ accountApi }); await authSession.refresh();
  const old = createPersonalCenterController({ route: 'settings', accountApi, authSession }); await old.start();
  const older = old.submit({ ...preferences, show_reading: false }, 'preferences'); old.dispose();
  const reopened = createPersonalCenterController({ route: 'settings', accountApi, authSession }); await reopened.start();
  const newer = reopened.submit({ ...preferences, volume: 90 }, 'preferences');
  assert.equal(pending.length, 1, 'reopening a controller shares the same persistence queue');
  pending[0].resolve({ preferences: pending[0].values }); await older;
  assert.equal(reopened.getState().phase, 'busy'); assert.equal(reopened.getState().preferences.volume, 90); assert.equal(reopened.getState().preferences.show_reading, true, 'new optimistic form is not replaced by the older confirmation');
  assert.equal(authSession.getState().preferences.show_reading, false);
  pending[1].reject({ code: 'network_error' }); await newer;
  assert.equal(reopened.getState().phase, 'error');
  assert.equal(reopened.getState().preferences.show_reading, false); assert.equal(reopened.getState().preferences.volume, 70);
  assert.equal(reopened.getState().preferences, authSession.getState().preferences);
  assert.doesNotMatch(renderSettingsPage(reopened.getState()), /name="show_reading" checked/);
  reopened.dispose(); const again = createPersonalCenterController({ route: 'settings', accountApi, authSession }); await again.start();
  assert.equal(again.getState().preferences.show_reading, false); assert.equal(again.getState().preferences.volume, 70);
});

test('reopened settings follow a late old-page confirmation and roll back a later failure to that snapshot', async () => {
  const pending = [];
  const accountApi = api({ updatePreferences: values => new Promise((resolve, reject) => pending.push({ values, resolve, reject })) });
  const authSession = createAuthSession({ accountApi }); await authSession.refresh();
  const old = createPersonalCenterController({ route: 'settings', accountApi, authSession }); await old.start();
  const older = old.submit({ ...preferences, volume: 55 }, 'preferences'); old.dispose();
  const reopened = createPersonalCenterController({ route: 'settings', accountApi, authSession }); await reopened.start();
  assert.equal(reopened.getState().preferences.volume, 70);
  pending[0].resolve({ preferences: { ...preferences, volume: 55 } }); await older;
  assert.equal(reopened.getState().preferences, authSession.getState().preferences);
  assert.match(renderSettingsPage(reopened.getState()), /name="volume"[^>]*value="55"/);
  const newer = reopened.submit({ ...preferences, volume: 90 }, 'preferences');
  pending[1].reject({ code: 'network_error' }); await newer;
  assert.equal(reopened.getState().phase, 'error'); assert.equal(reopened.getState().preferences.volume, 55);
  reopened.dispose(); const disposed = reopened.getState();
  const later = authSession.savePreferences({ ...preferences, volume: 35 }); pending[2].resolve({ preferences: { ...preferences, volume: 35 } }); await later;
  assert.equal(reopened.getState(), disposed, 'disposed settings no longer receive confirmations');
});

test('reopened newer settings submission persists after the older write', async () => {
  const pending = [];
  const accountApi = api({ updatePreferences: values => new Promise(resolve => pending.push({ values, resolve })) });
  const authSession = createAuthSession({ accountApi }); await authSession.refresh();
  const old = createPersonalCenterController({ route: 'settings', accountApi, authSession }); await old.start();
  const older = old.submit({ ...preferences, volume: 55 }, 'preferences'); old.dispose();
  const reopened = createPersonalCenterController({ route: 'settings', accountApi, authSession }); await reopened.start();
  const newer = reopened.submit({ ...preferences, volume: 90 }, 'preferences');
  assert.equal(pending.length, 1);
  pending[0].resolve({ preferences: { ...preferences, volume: 55 } }); await older;
  assert.equal(reopened.getState().phase, 'busy'); assert.equal(reopened.getState().preferences.volume, 90);
  pending[1].resolve({ preferences: { ...preferences, volume: 90 } }); await newer;
  assert.equal(reopened.getState().preferences.volume, 90); assert.equal(authSession.getState().preferences.volume, 90);
});

test('reopened settings do not restore a cached read after a newer save confirms in the same microtask turn', async () => {
  let finish;
  const accountApi = api({ updatePreferences: () => new Promise(resolve => { finish = resolve; }) });
  const authSession = createAuthSession({ accountApi }); await authSession.refresh();
  const old = createPersonalCenterController({ route: 'settings', accountApi, authSession }); await old.start();
  const pending = old.submit({ ...preferences, volume: 55 }, 'preferences'); old.dispose();
  finish({ preferences: { ...preferences, volume: 55 } });
  const reopened = createPersonalCenterController({ route: 'settings', accountApi, authSession });
  await reopened.start(); await pending;
  assert.equal(authSession.getState().preferences.volume, 55); assert.equal(reopened.getState().preferences.volume, 55);
});

test('active settings synchronize accepted preference reads and use them as the next rollback baseline', async () => {
  let server = preferences;
  const accountApi = api({ preferences: async () => ({ preferences: server }), updatePreferences: async () => { throw { code: 'network_error' }; } });
  const authSession = createAuthSession({ accountApi }); await authSession.refresh();
  const controller = createPersonalCenterController({ route: 'settings', accountApi, authSession }); await controller.start();
  server = { ...preferences, volume: 35 }; await authSession.loadPreferences({ force: true });
  assert.equal(controller.getState().preferences.volume, 35);
  await controller.submit({ ...preferences, volume: 90 }, 'preferences');
  assert.equal(controller.getState().phase, 'error'); assert.equal(controller.getState().preferences.volume, 35);
});

test('settings consume the session snapshot and confirmed saves update subsequent card consumers', async () => {
  let reads = 0;
  const accountApi = api({ preferences: async () => { reads++; return { preferences }; }, updatePreferences: async values => ({ preferences: { ...values, updated_at: 'new' } }) });
  const authSession = createAuthSession({ accountApi }); await authSession.refresh();
  const first = await authSession.loadPreferences();
  const controller = createPersonalCenterController({ route: 'settings', accountApi, authSession });
  await controller.start(); assert.equal(controller.getState().preferences, first); assert.equal(reads, 1);
  await controller.submit({ ...preferences, sound_enabled: false, theme: 'light' }, 'preferences');
  assert.equal(authSession.getState().preferences, controller.getState().preferences);
  assert.equal(authSession.getState().preferences.sound_enabled, false); assert.equal(authSession.getState().preferences.theme, 'light');
});

test('home uses only approved real fields and escapes profile data', () => {
  const html = renderPersonalCenter({ phase: 'ready', user: { ...user, nickname: '<img src=x onerror=alert(1)>', masked_email: '"><script>x</script>', level: 'N1', accuracy: 99, streak: 88, wrong_count: 77 }, summary: { cumulative_learning_days: 12, puzzle_reward_count: 4 } });
  assert.match(html, /&lt;img/); assert.match(html, /&quot;&gt;&lt;script/); assert.doesNotMatch(html, /<img|<script|private@example/);
  assert.match(html, />12<\/strong>[\s\S]*学习天数/); assert.match(html, />4<\/strong>[\s\S]*拼图数量/);
  for (const route of ['rewards', 'profile', 'settings', 'security', 'about']) assert.match(html, new RegExp(`data-route="${route}"`));
  assert.doesNotMatch(html, /等级|验证|注册|签名|正确率|连续|错题|积分|奖章|成就|设备列表|导出/);
});

test('loading and failed summary never flash zero and real zero includes guidance', () => {
  assert.doesNotMatch(renderPersonalCenter({ phase: 'loading' }), />0</);
  const failed = renderPersonalCenter({ phase: 'error', message: '加载失败' });
  assert.match(failed, /role="alert"/); assert.match(failed, /data-personal-action="retry"/); assert.doesNotMatch(failed, />0</);
  const empty = renderPersonalCenter({ phase: 'ready', user, summary: { cumulative_learning_days: 0, puzzle_reward_count: 0 } });
  assert.equal((empty.match(/>0</g) ?? []).length, 2); assert.match(empty, /开始学习/);
});

test('profile offers six stable shared-icon avatars with accessible selection and email change', () => {
  const html = renderProfilePage({ phase: 'ready', user });
  for (let index = 1; index <= 6; index++) assert.match(html, new RegExp(`value="avatar_0${index}"`));
  assert.equal((html.match(/data-icon="user"/g) ?? []).length, 6);
  assert.match(html, /value="avatar_02"[^>]*checked/); assert.match(html, /<legend>系统头像/);
  assert.match(html, /更换邮箱/); assert.match(html, /新邮箱验证/); assert.doesNotMatch(html, /type="file"/);
});

test('settings render confirmed values and disable coming dark theme', () => {
  const html = renderSettingsPage({ phase: 'ready', preferences });
  assert.match(html, /name="volume"[^>]*value="70"/); assert.match(html, /name="show_reading"[^>]*checked/);
  assert.match(html, /value="dark"[^>]*disabled[^>]*>深色（即将开放）/);
  assert.doesNotMatch(html, /默认学习等级/);
});

test('destructive screens explain exact consequences and require password and confirmation', () => {
  const clear = renderClearLearningDataPage({ phase: 'ready' });
  for (const text of ['练习记录', '错题状态', '未完成练习轮次', '普通学习日汇总', '个人资料', '个人设置', '拼图奖励', '奖励日', '可能不为零', '不可恢复']) assert.ok(clear.includes(text), text);
  const deletion = renderDeleteAccountPage({ phase: 'ready' });
  for (const text of ['14 天', '学习功能不可用', '可以撤销', '隐私', '退出登录']) assert.ok(deletion.includes(text), text);
  for (const html of [clear, deletion]) { assert.match(html, /name="password" type="password"/); assert.match(html, /name="confirm"[^>]*required/); assert.match(html, /data-password-target="password"/); }
  assert.match(renderSecurityPage({ phase: 'ready' }), /name="confirm_password"/);
  assert.match(renderAboutPage(), /0\.1\.0/);
});

test('registered personal subroutes keep me navigation active and predictable parents', () => {
  for (const [route, hash, parent] of [['profile', '#/me/profile', 'me'], ['settings', '#/me/settings', 'me'], ['security', '#/me/security', 'me'], ['clear-learning-data', '#/me/clear-learning-data', 'security'], ['delete-account', '#/me/delete-account', 'security'], ['about', '#/about', 'me']]) {
    assert.equal(resolveRoute(hash), route); assert.equal(canonicalHash(hash), hash); assert.equal(safeIntendedHash(hash), hash);
    const html = renderAppShell(({ profile: renderProfilePage, settings: renderSettingsPage, security: renderSecurityPage, 'clear-learning-data': renderClearLearningDataPage, 'delete-account': renderDeleteAccountPage, about: renderAboutPage })[route]({ phase: 'ready', user, preferences }), { route });
    assert.match(html, /data-route="me" aria-current="page"/); assert.match(html, new RegExp(`class="icon-button personal-back"[^>]*data-route="${parent}"[^>]*aria-label="返回`));
  }
});

test('backend email-change link is protected and retained safely across login', async () => {
  const hash = '#/confirm-email-change?token=abc_123';
  assert.equal(resolveRoute(hash), 'confirm-email-change'); assert.equal(routeToken(hash), 'abc_123'); assert.equal(canonicalHash(hash), hash); assert.equal(safeIntendedHash(hash), hash);
  assert.equal(safeIntendedHash('#/me/profile?token=abc'), null);
  const auth = createAuthSession({ accountApi: api({ login: async () => ({ user }) }) });
  assert.equal(auth.guard(hash), '#/login'); assert.equal(await auth.login({}), hash);
});

test('summary failure is retryable without converting network error into empty data', async () => {
  let fail = true;
  const controller = createPersonalCenterController({ route: 'me', accountApi: api({ summary: async () => { if (fail) throw { code: 'network_error' }; return { cumulative_learning_days: 0, puzzle_reward_count: 0 }; } }) });
  const pending = controller.start(); assert.equal(controller.getState().phase, 'loading'); await pending;
  assert.equal(controller.getState().phase, 'error'); assert.equal(controller.getState().summary, undefined);
  fail = false; await controller.submit({}, 'retry'); assert.equal(controller.getState().summary.cumulative_learning_days, 0);
});

test('profile commits real server values and refreshes identity after the mutation', async () => {
  let saved, refreshed = 0;
  const controller = createPersonalCenterController({ route: 'profile', accountApi: api({ updateProfile: async payload => { saved = payload; return { user: { nickname: '新昵称', avatar_key: 'avatar_06' } }; } }), authSession: { refresh: async options => { assert.equal(options.force, true); refreshed++; return { user: { ...user, nickname: '新昵称', avatar_key: 'avatar_06' } }; } } });
  await controller.start(); await controller.submit({ nickname: ' 新昵称 ', avatar_key: 'avatar_06' }, 'profile');
  assert.deepEqual(saved, { nickname: '新昵称', avatar_key: 'avatar_06' }); assert.equal(refreshed, 1); assert.equal(controller.getState().user.nickname, '新昵称'); assert.equal(controller.getState().phase, 'success');
});

test('settings failure rolls visible optimistic values back to confirmed server settings', async () => {
  let reject, sent;
  const controller = createPersonalCenterController({ route: 'settings', accountApi: api({ updatePreferences: payload => { sent = payload; return new Promise((_resolve, fail) => { reject = fail; }); } }) });
  await controller.start(); const pending = controller.submit({ ...preferences, show_reading: false }, 'preferences');
  assert.equal(controller.getState().preferences.show_reading, false); assert.equal(controller.getState().phase, 'busy'); assert.equal(Object.hasOwn(sent, 'updated_at'), false);
  reject({ code: 'network_error' }); await pending;
  assert.equal(controller.getState().preferences.show_reading, true); assert.equal(controller.getState().phase, 'error'); assert.match(renderSettingsPage(controller.getState()), /name="show_reading"[^>]*checked/);
});

test('invalid profile and unsupported settings never reach writes', async () => {
  let calls = 0;
  const controller = createPersonalCenterController({ route: 'profile', accountApi: api({ updateProfile: async () => { calls++; } }) });
  await controller.start(); await controller.submit({ nickname: '\u0001', avatar_key: 'avatar_99' }, 'profile');
  assert.equal(calls, 0); assert.ok(controller.getState().fieldErrors.nickname); assert.ok(controller.getState().fieldErrors.avatar_key);
  const settings = createPersonalCenterController({ route: 'settings', accountApi: api({ updatePreferences: async () => { calls++; } }) }); await settings.start();
  await settings.submit({ ...preferences, volume: 101, theme: 'dark' }, 'preferences'); assert.equal(calls, 0);
});

test('password confirmation blocks mismatch and successful change clears identity for login', async () => {
  let payload, cleared = 0, destination;
  const controller = createPersonalCenterController({ route: 'security', accountApi: api({ changePassword: async data => { payload = data; return {}; } }), authSession: { clear: () => { cleared++; } }, onNavigate: hash => { destination = hash; } });
  await controller.start(); await controller.submit({ current_password: 'old password', new_password: 'new password', confirm_password: 'different' }, 'password');
  assert.equal(payload, undefined); assert.match(renderSecurityPage(controller.getState()), /aria-describedby="personal-confirm_password-error"/);
  await controller.submit({ current_password: 'old password', new_password: 'new password', confirm_password: 'new password' }, 'password');
  assert.deepEqual(payload, { current_password: 'old password', new_password: 'new password' }); assert.equal(cleared, 1); assert.equal(destination, '#/login');
  assert.doesNotMatch(JSON.stringify(controller.getState()), /old password|new password/);
});

for (const [route, method, action] of [['clear-learning-data', 'clearLearningData', 'clear'], ['delete-account', 'requestDeletion', 'delete']]) test(`${action} requires confirmation, prevents duplicates, and does not announce network success`, async () => {
  let count = 0, reject;
  const controller = createPersonalCenterController({ route, accountApi: api({ [method]: () => { count++; return new Promise((_resolve, fail) => { reject = fail; }); } }) });
  await controller.start(); await controller.submit({ password: 'old password', confirm: false }, action); assert.equal(count, 0);
  const pending = controller.submit({ password: 'old password', confirm: true }, action); await controller.submit({ password: 'old password', confirm: true }, action);
  assert.equal(count, 1); assert.equal(controller.getState().phase, 'busy'); reject({ code: 'network_error' }); await pending; assert.equal(controller.getState().phase, 'error');
});

test('clear shows the server-confirmed retained learning days only after success', async () => {
  const controller = createPersonalCenterController({ route: 'clear-learning-data', accountApi: api({ clearLearningData: async () => ({ cumulative_learning_days: 2 }) }) });
  await controller.start(); await controller.submit({ password: 'old password', confirm: true }, 'clear');
  assert.equal(controller.getState().phase, 'success'); assert.match(controller.getState().message, /2/); assert.doesNotMatch(renderClearLearningDataPage(controller.getState()), /data-personal-form/);
});

test('deletion retries authoritative identity read without repeating an accepted mutation', async () => {
  let requests = 0, reads = 0, destination;
  const controller = createPersonalCenterController({ route: 'delete-account', accountApi: api({ requestDeletion: async () => { requests++; return { status: 'pending_deletion' }; } }), authSession: { refresh: async options => { assert.equal(options.force, true); if (++reads === 1) throw { code: 'network_error' }; return { user: { ...user, status: 'pending_deletion' } }; } }, onNavigate: hash => { destination = hash; } });
  await controller.start(); await controller.submit({ password: 'old password', confirm: true }, 'delete'); assert.equal(destination, undefined);
  await controller.submit({}, 'retry'); assert.equal(requests, 1); assert.equal(reads, 2); assert.equal(destination, '#/me/account-status');
});

test('logout clears only through the real auth session and replaced requests route with explanation', async () => {
  let logouts = 0, destination;
  const auth = createAuthSession({ accountApi: api({ logout: async () => { logouts++; } }) }); await auth.refresh();
  const controller = createPersonalCenterController({ route: 'security', accountApi: api(), authSession: auth, onNavigate: hash => { destination = hash; } });
  await controller.start(); await controller.submit({}, 'logout'); assert.equal(logouts, 1); assert.equal(auth.getState().user, null); assert.equal(destination, '#/login');
  const expired = createPersonalCenterController({ route: 'me', accountApi: api({ summary: async () => { throw { code: 'session_replaced', status: 401 }; } }), onAccountError: error => auth.handleError(error) });
  await expired.start(); assert.equal(auth.getState().reason, 'session_replaced'); assert.equal(expired.getState().phase, 'loading');
});

test('email request retains current email until confirmation and confirmed link refreshes identity', async () => {
  let sent, confirmed, refreshed = 0;
  const accountApi = api({ changeEmail: async payload => { sent = payload; return { pending_email: 'n***@example.com' }; }, confirmEmailChange: async payload => { confirmed = payload; return {}; } });
  const profile = createPersonalCenterController({ route: 'profile', accountApi }); await profile.start(); await profile.submit({ email: ' new@example.com ', password: 'old password' }, 'email');
  assert.deepEqual(sent, { email: 'new@example.com', password: 'old password' }); assert.equal(profile.getState().user.masked_email, 'p***@example.com'); assert.match(profile.getState().message, /n\*\*\*/);
  let tokenUsed = 0;
  const confirm = createPersonalCenterController({ route: 'confirm-email-change', token: 'abc', accountApi, authSession: { refresh: async () => { refreshed++; return { user }; } }, onTokenUsed: () => { tokenUsed++; } });
  await confirm.start(); await confirm.submit({}, 'confirm-email'); assert.deepEqual(confirmed, { token: 'abc' }); assert.equal(refreshed, 1); assert.equal(tokenUsed, 1);
});

test('disposed personal pages cannot paint a late account load or mutate later token location', async () => {
  let resolve, paints = 0;
  const controller = createPersonalCenterController({ route: 'me', accountApi: api({ summary: () => new Promise(done => { resolve = done; }) }), onChange: () => { paints++; } });
  const pending = controller.start(); controller.dispose(); const before = paints; resolve({ cumulative_learning_days: 1, puzzle_reward_count: 1 }); await pending; assert.equal(paints, before);
});

for (const [code, copy] of [['invalid_or_expired_token', '链接无效或已过期'], ['token_already_used', '已使用'], ['network_error', '网络']]) test(`email confirmation handles ${code} without losing the retry boundary`, async () => {
  let calls = 0, tokenUsed = 0;
  const controller = createPersonalCenterController({ route: 'confirm-email-change', token: 'abc', accountApi: api({ confirmEmailChange: async () => { calls++; throw { code }; } }), onTokenUsed: () => { tokenUsed++; } });
  await controller.start(); await controller.submit({}, 'confirm-email');
  assert.equal(controller.getState().phase, 'error'); assert.ok(controller.getState().message.includes(copy)); assert.equal(tokenUsed, 0);
  if (code === 'network_error') { await controller.submit({}, 'retry'); assert.equal(calls, 2); }
});

test('malformed email-change links are stripped and cannot submit an empty token', async () => {
  assert.equal(routeToken('#/confirm-email-change?token=%3Cscript%3E'), '');
  assert.equal(canonicalHash('#/confirm-email-change?token=%3Cscript%3E'), '#/confirm-email-change');
  let calls = 0;
  const controller = createPersonalCenterController({ route: 'confirm-email-change', token: '', accountApi: api({ confirmEmailChange: async () => { calls++; } }) });
  await controller.start(); await controller.submit({}, 'confirm-email'); assert.equal(calls, 0); assert.equal(controller.getState().phase, 'error');
});

test('accepted profile mutation exposes retry and does not repeat writes after a failed identity read', async () => {
  let writes = 0, reads = 0;
  const controller = createPersonalCenterController({ route: 'profile', accountApi: api({ updateProfile: async () => { writes++; return { user: { nickname: 'new', avatar_key: 'avatar_03' } }; } }), authSession: { refresh: async () => { if (++reads === 1) throw { code: 'network_error' }; return { user: { ...user, nickname: 'new' } }; } } });
  await controller.start(); await controller.submit({ nickname: 'new', avatar_key: 'avatar_03' }, 'profile');
  assert.match(renderProfilePage(controller.getState()), /data-personal-action="retry"/);
  await controller.submit({}, 'retry'); assert.equal(writes, 1); assert.equal(controller.getState().user.nickname, 'new');
});

test('email confirmation retry after accepted token use reads identity without replaying the token', async () => {
  let writes = 0, reads = 0;
  const controller = createPersonalCenterController({ route: 'confirm-email-change', token: 'abc', accountApi: api({ confirmEmailChange: async () => { writes++; return {}; } }), authSession: { refresh: async () => { if (++reads === 1) throw { code: 'network_error' }; return { user }; } } });
  await controller.start(); await controller.submit({}, 'confirm-email');
  const { renderPersonalPage } = await import('../components/personal-center.js');
  assert.match(renderPersonalPage('confirm-email-change', controller.getState()), /data-personal-action="retry"/);
  await controller.submit({}, 'retry'); assert.equal(writes, 1); assert.equal(controller.getState().phase, 'success');
});

test('settings form binding restores keyboard focus after a confirmed asynchronous save', async () => {
  let focused = 0;
  const input = { focus: () => { focused++; } };
  const root = { querySelectorAll: () => [], querySelector: selector => selector === '[name="theme"]' ? input : null };
  bindPersonalCenterEvents(root, { getState: () => ({ phase: 'success', focusField: 'theme' }) });
  assert.equal(focused, 1);
});

test('invalid avatar and preference fields expose associated accessible errors', async () => {
  const profile = createPersonalCenterController({ route: 'profile', accountApi: api() }); await profile.start();
  await profile.submit({ nickname: '太郎', avatar_key: 'invalid' }, 'profile');
  assert.match(renderProfilePage(profile.getState()), /fieldset[^>]*aria-describedby="personal-avatar_key-error"/);
  const settings = createPersonalCenterController({ route: 'settings', accountApi: api() }); await settings.start();
  await settings.submit({ ...preferences, volume: 101, theme: 'dark' }, 'preferences');
  assert.match(renderSettingsPage(settings.getState()), /name="volume"[^>]*aria-describedby="personal-volume-error"/);
  assert.match(renderSettingsPage(settings.getState()), /name="theme"[^>]*aria-describedby="personal-theme-error"/);
});

test('form binding extracts named confirmation and keeps password visibility accessible', async () => {
  let submit, click, captured;
  const input = { type: 'password', value: 'old password' };
  const form = { elements: { namedItem: name => ({ password: input, confirm: { checked: true } })[name] }, addEventListener: (_type, handler) => { submit = handler; }, dataset: { personalForm: 'clear' } };
  const button = { dataset: { passwordTarget: 'password' }, addEventListener: (_type, handler) => { click = handler; }, setAttribute: (_name, value) => { button.pressed = value; } };
  const root = { querySelectorAll: selector => selector === '[data-personal-form]' ? [form] : selector === '[data-password-target]' ? [button] : [], querySelector: selector => selector === '[name="password"]' ? input : null };
  bindPersonalCenterEvents(root, { submit: async (values, action) => { captured = { values, action }; }, getState: () => ({ phase: 'ready' }) });
  submit({ preventDefault() {} }); await tick(); assert.deepEqual(captured, { values: { password: 'old password', confirm: true }, action: 'clear' });
  click(); assert.equal(input.type, 'text'); assert.equal(button.pressed, 'true'); click(); assert.equal(input.type, 'password');
});
