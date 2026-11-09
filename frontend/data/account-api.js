import { httpError } from './http-error.js';

export function readCsrfCookie(cookie = globalThis.document?.cookie ?? '') {
  const value = cookie.split(';').map(part => part.trim()).find(part => part.startsWith('omedetou_csrf='))?.slice(14);
  try { return value ? decodeURIComponent(value) : ''; } catch { return ''; }
}

export function createAccountApi({ fetchImpl = globalThis.fetch, readCookie = () => globalThis.document?.cookie ?? '' } = {}) {
  async function request(path, method = 'GET', payload, authenticated = true) {
    const headers = { Accept: 'application/json' };
    if (payload !== undefined) headers['Content-Type'] = 'application/json';
    if (authenticated && method !== 'GET') {
      const csrf = readCsrfCookie(readCookie());
      if (csrf) headers['X-CSRF-Token'] = csrf;
    }
    let response;
    try {
      response = await fetchImpl(path, { method, credentials: 'same-origin', cache: 'no-store', headers, ...(payload !== undefined ? { body: JSON.stringify(payload) } : {}) });
    } catch {
      throw Object.assign(new Error('网络连接失败，请重试。'), { code: 'network_error', status: 0 });
    }
    if (!response.ok) {
      const error = await httpError(response, '请求失败，请稍后重试。');
      error.serverCode = error.code;
      if (authenticated && response.status === 401 && ['unauthenticated', 'http_error'].includes(error.code)) error.code = 'session_expired';
      const retryAfter = Number(response.headers?.get?.('Retry-After'));
      error.retryAfter = Number.isFinite(retryAfter) && retryAfter > 0 ? retryAfter : null;
      throw error;
    }
    return response.json();
  }
  const publicPost = (name, data) => request(`/api/auth/${name}`, 'POST', data, false);
  const accountPost = (name, data) => request(`/api/me/${name}`, 'POST', data);
  return Object.freeze({
    me: () => request('/api/me'),
    register: data => publicPost('register', data),
    login: data => publicPost('login', data),
    verifyEmail: data => publicPost('verify-email', data),
    resendVerification: data => publicPost('resend-verification', data),
    forgotPassword: data => publicPost('forgot-password', data),
    resetPassword: data => publicPost('reset-password', data),
    logout: () => request('/api/auth/logout', 'POST', {}),
    updateProfile: data => request('/api/me/profile', 'PATCH', data),
    changeEmail: data => accountPost('change-email', data),
    confirmEmailChange: data => accountPost('confirm-email-change', data),
    changePassword: data => accountPost('change-password', data),
    preferences: () => request('/api/me/preferences'),
    updatePreferences: data => request('/api/me/preferences', 'PUT', data),
    summary: () => request('/api/me/summary'),
    clearLearningData: data => accountPost('clear-learning-data', data),
    requestDeletion: data => accountPost('request-deletion', data),
    cancelDeletion: () => accountPost('cancel-deletion', { confirm: true })
  });
}
