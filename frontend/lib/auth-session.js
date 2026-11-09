import { ACCOUNT_ROUTES, canonicalHash, resolveRoute, safeIntendedHash } from './app-router.js';

export function createAuthSession({ accountApi, locationLike = globalThis.location } = {}) {
  let state = Object.freeze({ ready: false, user: null, reason: null, preferences: null });
  let intended = null;
  let revision = 0;
  let refreshPromise = null;
  let preferenceRevision = 0;
  let preferenceGeneration = 0;
  let confirmedPreferenceRevision = 0;
  let preferencePromise = null;
  const preferenceWrites = [];
  function drainPreferenceWrites() {
    const job = preferenceWrites[0];
    if (!job) return;
    job.run().then(value => {
      preferenceWrites.shift(); job.finish(); drainPreferenceWrites(); job.resolve(value);
    }, error => {
      preferenceWrites.shift(); job.finish(); drainPreferenceWrites(); job.reject(error);
    });
  }
  const preferenceListeners = new Set();
  const notifyPreferences = source => preferenceListeners.forEach(listener => listener(state.preferences, source));
  const invalidatePreferences = () => { preferenceGeneration++; preferenceRevision++; confirmedPreferenceRevision = preferenceRevision; preferencePromise = null; state = Object.freeze({ ...state, preferences: null }); notifyPreferences('invalidated'); };
  const publish = (user, reason = null) => {
    if (state.user?.id !== user?.id || state.user?.status !== user?.status || state.user?.email_verified_at !== user?.email_verified_at || reason) invalidatePreferences();
    state = Object.freeze({ ready: true, user: user ? Object.freeze({ ...user }) : null, reason, preferences: state.preferences });
  };
  const snapshotPreferences = values => {
    if (!values || !Number.isInteger(values.volume) || values.volume < 0 || values.volume > 100 || !['system', 'light'].includes(values.theme)
      || ['sound_enabled', 'show_reading', 'autoplay_title_audio', 'autoplay_example_audio'].some(key => typeof values[key] !== 'boolean')) throw Object.assign(new Error('个人设置响应无效。'), { code: 'invalid_preferences' });
    return Object.freeze({ ...values });
  };
  async function loadPreferences({ force = false } = {}) {
    if (state.user?.status !== 'active' || !state.user.email_verified_at) return null;
    const loadIdentity = revision, loadGeneration = preferenceGeneration;
    // Identity refresh can invalidate a still-dispatched write's response,
    // but its server commit must precede a new uncached baseline read.
    while ((force || !state.preferences) && preferenceWrites.length) {
      await preferenceWrites.at(-1).finished;
      if (loadIdentity !== revision || loadGeneration !== preferenceGeneration) return null;
    }
    if (force) { preferenceRevision++; preferencePromise = null; }
    else if (state.preferences) return state.preferences;
    if (preferencePromise?.identity === revision && preferencePromise?.revision === preferenceRevision) return preferencePromise.promise;
    const identity = revision, current = preferenceRevision;
    const pending = (async () => {
      try {
        const result = await accountApi.preferences();
        if (identity !== revision || current !== preferenceRevision) return null;
        const preferences = snapshotPreferences(result.preferences);
        confirmedPreferenceRevision = current;
        state = Object.freeze({ ...state, preferences }); notifyPreferences('load'); return preferences;
      } catch (error) {
        if (identity !== revision || current !== preferenceRevision) return null;
        throw error;
      }
    })();
    preferencePromise = { identity, revision: current, promise: pending };
    try { return await pending; } finally { if (preferencePromise?.promise === pending) preferencePromise = null; }
  }
  async function savePreferences(values) {
    const identity = revision, generation = preferenceGeneration, current = ++preferenceRevision;
    const submitted = snapshotPreferences(values);
    preferencePromise = null;
    const run = async () => {
      if (identity !== revision || generation !== preferenceGeneration) return null;
      try {
        const result = await accountApi.updatePreferences(submitted);
        if (identity !== revision || generation !== preferenceGeneration || current < confirmedPreferenceRevision) return null;
        const preferences = snapshotPreferences(result.preferences);
        // An earlier success remains the rollback baseline if a queued save fails.
        confirmedPreferenceRevision = current;
        state = Object.freeze({ ...state, preferences }); notifyPreferences('save');
        return current === preferenceRevision ? preferences : null;
      } catch (error) {
        if (identity !== revision || current !== preferenceRevision) return null;
        throw error;
      }
    };
    return new Promise((resolve, reject) => {
      const job = { run, resolve, reject };
      job.finished = new Promise(finish => { job.finish = finish; });
      preferenceWrites.push(job);
      if (preferenceWrites.length === 1) drainPreferenceWrites();
    });
  }
  const remember = hash => { const safe = safeIntendedHash(hash); if (safe) intended = safe; };
  const destination = () => {
    if (state.user?.status === 'disabled' || state.user?.status === 'pending_deletion' || ['account_disabled', 'account_pending_deletion'].includes(state.reason)) return '#/me/account-status';
    if (state.user && (state.user.status !== 'active' || !state.user.email_verified_at) || state.reason === 'email_not_verified') return '#/verify-email';
    return '#/login';
  };
  function handleError(error, hash = locationLike?.hash) {
    const code = error?.code;
    if (!['session_expired', 'session_replaced', 'unauthenticated', 'account_disabled', 'account_pending_deletion', 'email_not_verified'].includes(code) && error?.status !== 401) return false;
    // An invalid password on a public form is not loss of the current session.
    if (code === 'invalid_credentials') return false;
    remember(hash); revision++;
    const status = { account_disabled: 'disabled', account_pending_deletion: 'pending_deletion', email_not_verified: 'pending_verification' }[code];
    publish(status && state.user ? { ...state.user, status } : null, code === 'unauthenticated' ? 'session_expired' : code ?? 'session_expired');
    return true;
  }
  async function refresh({ force = false } = {}) {
    // A successful account mutation must read identity after its commit, not
    // coalesce with a response captured before it. Coalesce only one revision.
    if (force) { revision++; invalidatePreferences(); }
    if (refreshPromise?.revision === revision) return refreshPromise.promise;
    const current = revision;
    const pending = (async () => {
      let accepted = false;
      try { const result = await accountApi.me(); if (current === revision) { publish(result.user); accepted = true; } }
      catch (error) { if (current === revision) { if (!handleError(error)) throw error; accepted = true; } }
      return accepted ? state : null;
    })();
    refreshPromise = { revision: current, promise: pending };
    try { return await pending; } finally { if (refreshPromise?.promise === pending) refreshPromise = null; }
  }
  function guard(hash) {
    const normalized = canonicalHash(hash);
    const route = resolveRoute(normalized);
    const verified = state.user?.status === 'active' && Boolean(state.user.email_verified_at);
    if (verified) return route === 'account-status' ? '#/learning' : normalized;
    const restricted = destination();
    if (ACCOUNT_ROUTES.includes(route)) {
      if (restricted === '#/me/account-status' && !['account-status', 'login', 'forgot-password', 'reset-password'].includes(route)) return restricted;
      if (route === 'account-status' && restricted !== '#/me/account-status') return restricted;
      return normalized;
    }
    remember(hash);
    return restricted;
  }
  function resume() {
    if (state.user?.status !== 'active' || !state.user.email_verified_at) return destination();
    const hash = intended ?? '#/learning'; intended = null; return hash;
  }
  return Object.freeze({
    getState: () => state, guard, refresh, handleError, resume, loadPreferences, savePreferences,
    subscribePreferences(listener) { preferenceListeners.add(listener); return () => preferenceListeners.delete(listener); },
    clear({ preserveIntent = false } = {}) { revision++; invalidatePreferences(); if (!preserveIntent) intended = null; publish(null); },
    async login(data) {
      const result = await accountApi.login(data); revision++; invalidatePreferences(); publish(result.user); return resume();
    },
    async logout() { await accountApi.logout(); revision++; invalidatePreferences(); intended = null; publish(null); }
  });
}
