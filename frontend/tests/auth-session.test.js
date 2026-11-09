import test from 'node:test';
import assert from 'node:assert/strict';
import { createAuthSession } from '../lib/auth-session.js';

const active = { id: 'a', status: 'active', email_verified_at: '2026-10-10T00:00:00Z' };
const preferences = { sound_enabled: true, volume: 70, show_reading: true, autoplay_title_audio: false, autoplay_example_audio: false, theme: 'system' };

test('serializes actual persistence so a delayed old write cannot overwrite the latest settings', async () => {
  let persisted = { ...preferences }; const writes = [];
  const session = createAuthSession({ accountApi: {
    me: async () => ({ user: active }), preferences: async () => ({ preferences: persisted }),
    updatePreferences: values => new Promise(resolve => writes.push(() => { persisted = { ...values }; resolve({ preferences: persisted }); }))
  } });
  await session.refresh(); await session.loadPreferences();
  const older = session.savePreferences({ ...preferences, volume: 20 });
  const newer = session.savePreferences({ ...preferences, volume: 90 });
  assert.equal(writes.length, 1, 'only the first write may reach persistence');
  writes[0](); await older;
  assert.equal(writes.length, 2); writes[1](); await newer;
  assert.equal(persisted.volume, 90); assert.equal(session.getState().preferences.volume, 90);
  assert.equal((await session.loadPreferences({ force: true })).volume, 90);
});

test('forced preferences refresh waits for pending persistence before accepting a baseline', async () => {
  let persisted = { ...preferences }, finish;
  const session = createAuthSession({ accountApi: { me: async () => ({ user: active }),
    preferences: async () => ({ preferences: persisted }),
    updatePreferences: values => new Promise(resolve => { finish = () => { persisted = values; resolve({ preferences: values }); }; })
  } });
  await session.refresh(); await session.loadPreferences();
  const save = session.savePreferences({ ...preferences, volume: 20 });
  const refresh = session.loadPreferences({ force: true });
  await new Promise(resolve => setImmediate(resolve)); finish(); await save; await refresh;
  assert.equal(session.getState().preferences.volume, persisted.volume);
});

test('identity change while an ordinary cache-miss read waits cannot publish obsolete preferences', async () => {
  let user = active, finish;
  const persisted = { a: { ...preferences }, b: { ...preferences, volume: 85 } }, writes = [];
  const session = createAuthSession({ accountApi: {
    me: async () => ({ user }), preferences: async () => ({ preferences: persisted[user.id] }),
    updatePreferences: values => { const owner = user.id; writes.push(owner); return new Promise(resolve => {
      finish = () => { persisted[owner] = { ...values }; resolve({ preferences: persisted[owner] }); };
    }); }
  } });
  await session.refresh(); await session.loadPreferences();
  const save = session.savePreferences({ ...preferences, volume: 20 });
  const obsoleteQueued = session.savePreferences({ ...preferences, volume: 10 });
  await session.refresh({ force: true });
  const obsoleteRead = session.loadPreferences(); await new Promise(resolve => setImmediate(resolve));
  user = { ...active, id: 'b' }; await session.refresh({ force: true });
  const currentRead = session.loadPreferences(); finish();
  assert.equal(await save, null); assert.equal(await obsoleteQueued, null); assert.equal(await obsoleteRead, null);
  assert.equal((await currentRead).volume, 85); assert.equal(session.getState().preferences.volume, 85);
  assert.equal(session.getState().user.id, 'b'); assert.deepEqual(writes, ['a']); assert.equal(persisted.a.volume, 20);
});

for (const [oldSuccess, newSuccess] of [[true, false], [true, true], [false, true], [false, false]]) {
  test(`serialized writes keep the latest successful snapshot: old=${oldSuccess} new=${newSuccess}`, async () => {
    const pending = [], changes = [];
    const session = createAuthSession({ accountApi: { me: async () => ({ user: active }), preferences: async () => ({ preferences }), updatePreferences: values => new Promise((resolve, reject) => pending.push({ values, resolve, reject })) } });
    await session.refresh(); await session.loadPreferences(); session.subscribePreferences(snapshot => changes.push(snapshot));
    const older = session.savePreferences({ ...preferences, show_reading: false }).catch(error => error);
    const newer = session.savePreferences({ ...preferences, volume: 90 }).catch(error => error);
    const settle = async index => {
      const success = index === 0 ? oldSuccess : newSuccess;
      if (success) pending[index].resolve({ preferences: pending[index].values });
      else pending[index].reject({ code: 'network_error' });
      await (index === 0 ? older : newer);
    };
    assert.equal(pending.length, 1);
    await settle(0);
    if (oldSuccess) assert.equal(session.getState().preferences.show_reading, false, 'older success is a confirmed baseline even while newer save is pending');
    await settle(1);
    assert.equal(session.getState().preferences.show_reading, newSuccess || !oldSuccess);
    assert.equal(session.getState().preferences.volume, newSuccess ? 90 : 70);
    assert.equal(Object.isFrozen(session.getState().preferences), true);
    assert.equal(changes.length, Number(oldSuccess) + Number(newSuccess));
  });
}

for (const transition of ['login', 'different-user', 'restricted', 'forced-refresh', 'clear']) test(`write reconciliation candidates cannot cross ${transition}`, async () => {
  const pending = []; let user = active;
  const session = createAuthSession({ accountApi: { me: async () => ({ user }), login: async () => ({ user: { ...active, id: 'b' } }), preferences: async () => ({ preferences }), updatePreferences: values => new Promise((resolve, reject) => pending.push({ values, resolve, reject })) } });
  await session.refresh(); await session.loadPreferences();
  const older = session.savePreferences({ ...preferences, show_reading: false });
  const newer = session.savePreferences({ ...preferences, volume: 90 });
  if (transition === 'login') await session.login({});
  else if (transition === 'different-user' || transition === 'restricted') { user = { ...active, ...(transition === 'different-user' ? { id: 'b' } : { status: 'disabled' }) }; await session.refresh(); }
  else if (transition === 'forced-refresh') await session.refresh({ force: true });
  else session.clear();
  const currentRead = session.loadPreferences();
  pending[0].resolve({ preferences: pending[0].values });
  const current = await currentRead;
  assert.equal(await older, null); assert.equal(await newer, null); assert.equal(session.getState().preferences, current);
  assert.equal(pending.length, 1, 'queued writes from the previous identity must never be sent');
});

test('confirmed preferences are immutable snapshots shared by readers and successful settings saves', async () => {
  const source = { ...preferences }; let reads = 0;
  const session = createAuthSession({ accountApi: { me: async () => ({ user: active }), preferences: async () => { reads++; return { preferences: source }; }, updatePreferences: async values => ({ preferences: { ...values, volume: 55 } }) } });
  await session.refresh();
  const first = await session.loadPreferences();
  assert.equal(Object.isFrozen(first), true); source.volume = 99; assert.equal(first.volume, 70);
  assert.equal(await session.loadPreferences(), first); assert.equal(reads, 1);
  const saved = await session.savePreferences({ ...preferences, theme: 'light' });
  assert.equal(saved.volume, 55); assert.equal(session.getState().preferences, saved);
});

for (const transition of ['clear', 'login', 'logout', 'different-user', 'restricted']) test(`${transition} invalidates pending and cached preferences`, async () => {
  const reads = []; let user = active;
  const session = createAuthSession({ accountApi: { me: async () => ({ user }), preferences: () => new Promise(resolve => reads.push(resolve)), login: async () => ({ user: active }), logout: async () => ({}) } });
  await session.refresh(); const stale = session.loadPreferences();
  if (transition === 'different-user' || transition === 'restricted') { user = { ...active, ...(transition === 'different-user' ? { id: 'b' } : { status: 'disabled' }) }; await session.refresh(); }
  else await session[transition]({});
  reads[0]({ preferences }); assert.equal(await stale, null); assert.equal(session.getState().preferences, null);
});

test('a settings save supersedes an older preference read and failed saves retain confirmed values', async () => {
  let release, fail = false;
  const session = createAuthSession({ accountApi: { me: async () => ({ user: active }), preferences: () => new Promise(resolve => { release = resolve; }), updatePreferences: async values => { if (fail) throw { code: 'network_error' }; return { preferences: values }; } } });
  await session.refresh(); const stale = session.loadPreferences();
  const saved = await session.savePreferences({ ...preferences, volume: 100 });
  release({ preferences }); assert.equal(await stale, null); assert.equal(session.getState().preferences, saved);
  fail = true; await assert.rejects(session.savePreferences({ ...preferences, volume: 0 })); assert.equal(session.getState().preferences, saved);
});

test('forced identity refresh invalidates confirmed preferences rather than retaining a superseded session snapshot', async () => {
  let reads = 0;
  const session = createAuthSession({ accountApi: { me: async () => ({ user: active }), preferences: async () => { reads++; return { preferences: { ...preferences, volume: reads === 1 ? 70 : 55 } }; } } });
  await session.refresh(); await session.loadPreferences();
  await session.refresh({ force: true }); assert.equal(session.getState().preferences, null);
  assert.equal((await session.loadPreferences()).volume, 55); assert.equal(reads, 2);
});

test('late preference save success or auth error cannot alter a newer logged-in account', async () => {
  for (const rejectOld of [false, true]) {
    let finish;
    const session = createAuthSession({ accountApi: { me: async () => ({ user: active }), preferences: async () => ({ preferences }), login: async () => ({ user: { ...active, id: 'b' } }), updatePreferences: () => new Promise((resolve, reject) => { finish = () => rejectOld ? reject({ code: 'session_replaced', status: 401 }) : resolve({ preferences: { ...preferences, volume: 0 } }); }) } });
    await session.refresh(); const pending = session.savePreferences(preferences);
    await session.login({}); const currentRead = session.loadPreferences();
    finish(); const confirmed = await currentRead;
    assert.equal(await pending, null); assert.equal(session.getState().user.id, 'b'); assert.equal(session.getState().preferences, confirmed);
  }
});
for (const [user, target] of [[null, '#/login'], [{ ...active, status: 'pending_verification', email_verified_at: null }, '#/verify-email'],
  [{ ...active, email_verified_at: null }, '#/verify-email'], [{ ...active, status: 'disabled' }, '#/me/account-status'],
  [{ ...active, status: 'pending_deletion' }, '#/me/account-status'], [active, null]]) {
  test(`guards protected routes for ${user?.status ?? 'anonymous'} verified=${Boolean(user?.email_verified_at)}`, async () => {
    const session = createAuthSession({ accountApi: { me: async () => { if (!user) throw Object.assign(new Error(), { status: 401, code: 'session_expired' }); return { user }; } } });
    await session.refresh();
    for (const hash of ['#/learning', '#/learning/cards', '#/rewards', '#/me']) assert.equal(session.guard(hash), target ?? hash);
  });
}

test('verified login resumes only a safe intended in-app route and consumes it once', async () => {
  const locationLike = { hash: '#/rewards' };
  const session = createAuthSession({ locationLike, accountApi: { login: async () => ({ user: active }) } });
  assert.equal(session.guard(locationLike.hash), '#/login');
  assert.equal(await session.login({}), '#/rewards');
  assert.equal(await session.login({}), '#/learning');
  for (const hash of ['https://evil.test', '#//evil.test', '#/login?next=https://evil.test', '#/learning?token=secret', '#/me%2f..%2flogin', '#/unknown']) {
    session.clear(); session.guard(hash);
    assert.equal(await session.login({}), '#/learning');
  }
});

test('restricted login keeps the intended route until deletion cancellation restores a verified user', async () => {
  let user = { ...active, status: 'pending_deletion' };
  const session = createAuthSession({ accountApi: { login: async () => ({ user }), me: async () => ({ user }) } });
  session.guard('#/learning/cards');
  assert.equal(await session.login({}), '#/me/account-status');
  assert.equal(session.guard('#/register'), '#/me/account-status');
  assert.equal(session.guard('#/login'), '#/login');
  user = active; await session.refresh();
  assert.equal(session.resume(), '#/learning/cards');
});

test('session replacement clears identity, preserves intent and never turns a network error into logout', async () => {
  const session = createAuthSession({ accountApi: { me: async () => ({ user: active }) } });
  await session.refresh();
  assert.equal(session.handleError({ code: 'network_error' }, '#/me'), false);
  assert.equal(session.getState().user.id, 'a');
  assert.equal(session.handleError({ status: 401, code: 'session_replaced' }, '#/rewards'), true);
  assert.equal(session.getState().user, null);
  assert.equal(session.getState().reason, 'session_replaced');
  assert.equal(session.guard('#/rewards'), '#/login');
});

test('refresh ignores stale identity after session invalidation', async () => {
  let release;
  const session = createAuthSession({ accountApi: { me: () => new Promise(resolve => { release = resolve; }) } });
  const refresh = session.refresh();
  session.handleError({ status: 401, code: 'session_replaced' }, '#/learning');
  release({ user: active }); await refresh;
  assert.equal(session.getState().user, null);
});

test('logout failure retains identity, success clears it without persisted credentials', async () => {
  let fail = true;
  const session = createAuthSession({ accountApi: { me: async () => ({ user: active }), logout: async () => { if (fail) throw Object.assign(new Error(), { code: 'network_error' }); } } });
  await session.refresh(); await assert.rejects(session.logout());
  assert.equal(session.getState().user.id, 'a');
  fail = false; await session.logout(); assert.equal(session.getState().user, null);
});

test('password-reset invalidation can retain a safe learning intent for the next verified login', async () => {
  const session = createAuthSession({ accountApi: { login: async () => ({ user: active }) } });
  session.guard('#/rewards'); session.clear({ preserveIntent: true });
  assert.equal(await session.login({}), '#/rewards');
});

test('forced refresh ignores older reads and their completion cannot discard the fresh in-flight read', async () => {
  const reads = [];
  const session = createAuthSession({ accountApi: { me: () => new Promise(resolve => reads.push(resolve)) } });
  const older = session.refresh(); const fresh = session.refresh({ force: true });
  assert.equal(reads.length, 2);
  reads[0]({ user: { ...active, status: 'pending_deletion' } }); assert.equal(await older, null);
  const joined = session.refresh(); assert.equal(reads.length, 2, 'old finalization must not clear the new read');
  reads[1]({ user: active }); await Promise.all([fresh, joined]);
  assert.equal(session.getState().user.status, 'active');
});

for (const mutation of ['clear', 'login', 'logout']) test(`${mutation} prevents a later refresh from coalescing with a pre-mutation read`, async () => {
  const reads = [];
  const session = createAuthSession({ accountApi: {
    me: () => new Promise(resolve => reads.push(resolve)), login: async () => ({ user: active }), logout: async () => ({})
  } });
  const older = session.refresh(); await session[mutation]({});
  const fresh = session.refresh(); assert.equal(reads.length, 2);
  reads[1]({ user: active }); await fresh;
  reads[0]({ user: { ...active, status: 'pending_deletion' } }); await older;
  assert.equal(session.getState().user.status, 'active');
});
