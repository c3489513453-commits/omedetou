const TITLES = { login: '登录', register: '创建账号', 'verify-email': '验证邮箱', 'forgot-password': '找回密码', 'reset-password': '设置新密码', 'account-status': '账号状态' };
const MESSAGES = {
  invalid_credentials: '邮箱或密码不正确，请重试。', email_not_verified: '请先验证邮箱，再登录学习。',
  account_disabled: '账号已被停用，请联系管理员。', account_pending_deletion: '账号正在等待注销。',
  session_replaced: '当前登录已更新，或账号已在另一台设备登录并超过 3 台上限。请重新登录，学习数据仍会保留。',
  session_expired: '登录已过期，请重新登录。', unauthenticated: '登录已过期，请重新登录。',
  invalid_or_expired_token: '链接无效或已过期，请重新申请邮件。', token_already_used: '这个验证链接已使用，请登录或重新申请邮件。',
  network_error: '网络连接失败，请检查网络后重试。', csrf_failed: '安全验证失败，请刷新页面后重试。',
  deletion_window_expired: '撤销期限已过，无法撤销注销。', validation_error: '请检查填写内容。'
};
const escape = value => String(value ?? '').replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;').replaceAll("'", '&#039;');
const errorMessage = error => error.code === 'rate_limited' ? `操作过于频繁，请${error.retryAfter ? `在 ${error.retryAfter} 秒后` : '稍后'}重试。` : MESSAGES[error.code] ?? '请求失败，请稍后重试。';

export function createAuthPageController({ route, accountApi, authSession, token = '', user = null, reason = null, onChange = () => {}, onNavigate = () => {}, onTokenUsed = () => {} } = {}) {
  let state = Object.freeze({ phase: 'idle', values: {}, fieldErrors: {}, user, code: reason, message: MESSAGES[reason] ?? '' });
  let alive = true;
  let cancellationAccepted = false;
  const publish = values => { state = Object.freeze({ ...state, ...values }); if (alive) onChange(state); };
  const fail = error => publish({ phase: 'error', code: error.code ?? 'http_error', message: errorMessage(error), canRetryVerification: route === 'verify-email' && Boolean(token) && !['invalid_or_expired_token', 'token_already_used'].includes(error.code) });
  function validation(values, action) {
    const errors = {};
    if (['login', 'register', 'forgot-password'].includes(route) || route === 'verify-email' && action !== 'verify') {
      if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/u.test(values.email ?? '') || (values.email ?? '').length > 254) errors.email = '请填写有效的邮箱地址。';
    }
    const passwordKey = route === 'reset-password' ? 'new_password' : 'password';
    if (['login', 'register', 'reset-password'].includes(route)) {
      const length = [...(values[passwordKey] ?? '')].length;
      if (length < 10 || length > 128) errors[passwordKey] = '密码须为 10–128 个字符。';
    }
    if (route === 'register' && (!values.nickname || [...values.nickname].length > 30 || /[\p{Cc}\p{Cf}]/u.test(values.nickname))) errors.nickname = '昵称须为 1–30 个字符，不能包含控制字符。';
    if (route === 'reset-password' && values.new_password !== values.confirm_password) errors.confirm_password = '两次输入的密码不一致。';
    return errors;
  }
  async function submit(input = {}, action = route === 'verify-email' ? 'resend' : 'submit') {
    if (!alive || state.phase === 'busy') return;
    const values = { ...input, email: String(input.email ?? '').trim(), nickname: String(input.nickname ?? '').trim() };
    publish({ values: { email: values.email, nickname: values.nickname, remember_me: Boolean(values.remember_me) }, fieldErrors: {}, code: null, message: '' });
    if ((route === 'verify-email' && action === 'verify' || route === 'reset-password') && !token) { fail({ code: 'invalid_or_expired_token' }); return; }
    const fieldErrors = validation(values, action);
    if (Object.keys(fieldErrors).length) { publish({ phase: 'error', fieldErrors, code: 'validation_error', message: MESSAGES.validation_error }); return; }
    publish({ phase: 'busy', message: '正在处理…' });
    try {
      let result, destination;
      if (route === 'login') destination = await authSession.login({ email: values.email, password: values.password, remember_me: Boolean(values.remember_me) });
      else if (route === 'register') result = await accountApi.register({ email: values.email, password: values.password, nickname: values.nickname });
      else if (route === 'forgot-password') result = await accountApi.forgotPassword({ email: values.email });
      else if (route === 'reset-password') {
        result = await accountApi.resetPassword({ token, new_password: values.new_password });
        authSession?.clear({ preserveIntent: true }); if (alive) onTokenUsed(); token = '';
      } else if (route === 'verify-email') {
        result = action === 'verify' ? await accountApi.verifyEmail({ token }) : await accountApi.resendVerification({ email: values.email });
        if (action === 'verify') { if (alive) onTokenUsed(); token = ''; }
      } else if (route === 'account-status' && action === 'cancel-deletion' && user?.status === 'pending_deletion') {
        if (!cancellationAccepted) { await accountApi.cancelDeletion(); cancellationAccepted = true; }
        await authSession.refresh({ force: true }); destination = authSession.resume();
      } else if (route === 'account-status' && action === 'logout') {
        await authSession.logout(); destination = '#/login';
      } else { publish({ phase: 'idle', message: '' }); return; }
      if (!alive) return;
      const message = route === 'register' ? '如果该邮箱可以注册，我们已发送验证邮件。'
        : route === 'forgot-password' ? '如果该邮箱存在可恢复的账号，我们已发送密码重置邮件。'
        : route === 'verify-email' ? (action === 'verify' ? '邮箱验证已完成，请登录。' : '如果该邮箱存在待验证账号，我们已发送验证邮件。')
        : route === 'reset-password' ? '密码已更新，请重新登录。' : result?.message ?? '操作已完成。';
      publish({ phase: 'success', message, fieldErrors: {}, canRetryVerification: false });
      if (destination) onNavigate(destination);
    } catch (error) {
      if (!alive) return;
      if (['account_disabled', 'email_not_verified'].includes(error.code) && route === 'login') {
        authSession.handleError(error); fail(error); onNavigate(error.code === 'account_disabled' ? '#/me/account-status' : '#/verify-email');
      } else if (route === 'account-status' && authSession?.handleError(error)) { fail(error); onNavigate('#/login'); }
      else fail(error);
    }
  }
  return Object.freeze({ getState: () => state, submit, start: () => route === 'verify-email' && token ? submit({}, 'verify') : Promise.resolve(), dispose() { alive = false; } });
}

export function renderAuthPage(route, state = {}) {
  const busy = state.phase === 'busy';
  const errors = state.fieldErrors ?? {};
  const values = state.values ?? {};
  const field = (name, label, type = 'text', autocomplete = '') => {
    const password = type === 'password';
    const limits = type === 'email' ? 'maxlength="254"' : name === 'nickname' ? 'maxlength="30"' : password ? 'minlength="10" maxlength="128"' : '';
    return `<div class="auth-field"><label for="auth-${name}">${label}</label><div class="auth-input-row"><input id="auth-${name}" name="${name}" type="${type}" autocomplete="${autocomplete}" ${limits} required ${busy ? 'disabled' : ''} ${errors[name] ? `aria-invalid="true" aria-describedby="auth-${name}-error"` : ''} ${password ? '' : `value="${escape(values[name])}"`}>${password ? `<button type="button" data-password-target="${name}" aria-controls="auth-${name}" aria-pressed="false" ${busy ? 'disabled' : ''}>显示密码</button>` : ''}</div>${errors[name] ? `<p class="auth-field-error" id="auth-${name}-error">${escape(errors[name])}</p>` : ''}</div>`;
  };
  const link = (name, label) => `<button class="auth-link" type="button" data-route="${name}" ${busy ? 'disabled' : ''}>${label}</button>`;
  const submit = label => `<button class="auth-primary" type="submit" ${busy ? 'disabled' : ''}>${busy ? '正在处理…' : label}</button>`;
  const alert = state.phase === 'error' || state.code && state.phase !== 'success' && state.phase !== 'busy';
  const message = state.message || MESSAGES[state.code] || '';
  const status = `<p class="auth-notice${alert ? ' auth-notice--error' : ''}" data-auth-notice role="${alert ? 'alert' : 'status'}" tabindex="-1" aria-live="${alert ? 'assertive' : 'polite'}" aria-atomic="true">${escape(message)}</p>`;
  let content;
  if (route === 'account-status') {
    const pending = state.user?.status === 'pending_deletion' || state.code === 'account_pending_deletion';
    const canLogout = Boolean(state.user);
    content = `<p>${pending ? '账号处于 14 天注销等待期，学习暂不可用。期限内可以撤销申请。' : '账号已被停用，学习暂不可用。请联系管理员了解恢复方式。'}</p>${pending && state.user?.deletion_scheduled_at ? `<p>预计注销：<time datetime="${escape(state.user.deletion_scheduled_at)}">${escape(state.user.deletion_scheduled_at)}</time></p>` : ''}<div class="auth-actions">${pending && state.user ? `<button class="auth-primary" type="button" data-auth-action="cancel-deletion" ${busy ? 'disabled' : ''}>撤销注销</button>` : ''}${canLogout ? `<button class="auth-link" type="button" data-auth-action="logout" ${busy ? 'disabled' : ''}>退出当前设备</button>` : link('login', '返回登录')}</div>`;
  } else if (route === 'reset-password' && state.phase === 'success') content = link('login', '前往登录');
  else {
    let fields = '', label;
    if (['login', 'register', 'forgot-password', 'verify-email'].includes(route)) fields += field('email', '邮箱', 'email', 'email');
    if (['login', 'register'].includes(route)) fields += field('password', '密码', 'password', route === 'login' ? 'current-password' : 'new-password');
    if (route === 'register') fields += field('nickname', '昵称', 'text', 'nickname');
    if (route === 'reset-password') fields += field('new_password', '新密码', 'password', 'new-password') + field('confirm_password', '确认新密码', 'password', 'new-password');
    if (route === 'login') fields += `<label class="auth-remember"><input type="checkbox" name="remember_me" ${values.remember_me ? 'checked' : ''} ${busy ? 'disabled' : ''}>保持登录（30 天）</label>`;
    label = { login: '登录', register: '注册并发送验证邮件', 'verify-email': '重新发送验证邮件', 'forgot-password': '发送重置邮件', 'reset-password': '更新密码' }[route];
    content = `${route === 'verify-email' ? '<p>邮箱验证完成后才能学习。验证链接有效期为 24 小时；重新发送后请使用最新邮件。</p>' : ''}${state.canRetryVerification ? `<button class="auth-primary" type="button" data-auth-action="verify" ${busy ? 'disabled' : ''}>重试验证链接</button>` : ''}<form data-auth-form novalidate>${fields}${submit(label)}</form><div class="auth-actions">${route === 'login' ? link('forgot-password', '忘记密码') + link('register', '创建账号') : link('login', '返回登录')}${route === 'reset-password' ? link('forgot-password', '重新申请重置邮件') : ''}</div>`;
  }
  return `<section class="auth-page" aria-labelledby="auth-title" aria-busy="${busy}"><header><p class="eyebrow">おめでどう</p><h1 id="auth-title">${TITLES[route]}</h1>${route === 'login' ? '<p>每个账号同一时间只允许一台设备登录。</p>' : ''}</header>${status}${content}</section>`;
}

export function bindAuthPageEvents(root, controller) {
  const form = root.querySelector('[data-auth-form]');
  form?.addEventListener('submit', event => {
    event.preventDefault();
    const values = {};
    for (const name of ['email', 'password', 'nickname', 'new_password', 'confirm_password', 'remember_me']) {
      const input = form.elements.namedItem(name);
      if (input) values[name] = name === 'remember_me' ? input.checked : input.value;
    }
    void controller.submit(values);
  });
  root.querySelectorAll('[data-auth-action]').forEach(button => button.addEventListener('click', () => { void controller.submit({}, button.dataset.authAction); }));
  root.querySelectorAll('[data-password-target]').forEach(button => button.addEventListener('click', () => {
    const input = root.querySelector(`[name="${button.dataset.passwordTarget}"]`);
    if (!input) return;
    input.type = input.type === 'password' ? 'text' : 'password';
    button.setAttribute('aria-pressed', String(input.type === 'text')); button.textContent = input.type === 'text' ? '隐藏密码' : '显示密码';
  }));
  if (controller.getState().phase === 'error') root.querySelector('[data-auth-notice]')?.focus();
}
