import { icon } from './icons.js';

export const PERSONAL_ROUTES = Object.freeze(['me', 'profile', 'settings', 'security', 'clear-learning-data', 'delete-account', 'about', 'confirm-email-change']);
const AVATARS = Object.freeze(Array.from({ length: 6 }, (_, index) => `avatar_0${index + 1}`));
const PREFERENCE_KEYS = ['sound_enabled', 'volume', 'show_reading', 'autoplay_title_audio', 'autoplay_example_audio', 'theme'];
const escape = value => String(value ?? '').replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;').replaceAll("'", '&#039;');
const ERRORS = {
  network_error: '网络连接失败，请检查网络后重试。', invalid_password: '当前密码不正确，请重新输入。',
  validation_error: '请检查填写内容。', confirmation_required: '请确认操作的影响范围。',
  email_in_use: '新邮箱无法使用，请更换邮箱。', csrf_failed: '安全验证失败，请刷新页面后重试。',
  invalid_or_expired_token: '链接无效或已过期，请返回个人资料重新申请新邮箱验证。',
  token_already_used: '这个链接已使用，请返回个人资料确认邮箱。',
  rate_limited: '操作过于频繁，请稍后重试。'
};
const routeButton = (route, label) => `<button class="personal-link" type="button" data-route="${route}">${label}</button>`;
const backButton = (route, label) => `<button class="icon-button personal-back" type="button" data-route="${route}" aria-label="${escape(label)}" title="${escape(label)}">${icon('arrowLeft')}</button>`;
const avatar = key => `<span class="personal-avatar personal-avatar--${AVATARS.includes(key) ? key : 'avatar_01'}">${icon('user')}</span>`;
const notice = view => `<p class="personal-notice${view.phase === 'error' ? ' personal-notice--error' : ''}" data-personal-notice role="${view.phase === 'error' ? 'alert' : 'status'}" tabindex="-1" aria-live="${view.phase === 'error' ? 'assertive' : 'polite'}" aria-atomic="true">${escape(view.message)}</p>${view.phase === 'error' && view.acceptedAction ? '<button class="personal-primary" type="button" data-personal-action="retry">重试确认保存结果</button>' : ''}`;
const frame = (title, view, content, parent = 'me') => `<section class="personal-page" aria-labelledby="personal-title" aria-busy="${['loading', 'busy'].includes(view.phase)}"><header class="personal-page-header">${parent ? backButton(parent, parent === 'security' ? '返回账号与安全' : '返回我的') : ''}<h1 id="personal-title">${title}</h1></header>${notice(view)}${content}</section>`;
const stateContent = view => view.phase === 'loading' ? '<p role="status">正在加载个人信息…</p>' : `<button class="personal-primary" type="button" data-personal-action="retry">重试</button>`;
const errorAttrs = (view, name) => view.fieldErrors?.[name] ? `aria-invalid="true" aria-describedby="personal-${name}-error"` : '';
const errorText = (view, name) => view.fieldErrors?.[name] ? `<p class="personal-field-error" id="personal-${name}-error">${escape(view.fieldErrors[name])}</p>` : '';
const unavailable = view => view.phase === 'loading' || !view.user && !view.preferences && view.phase === 'error';
const field = (view, name, label, type = 'text', value = '', autocomplete = '') => {
  const error = view.fieldErrors?.[name];
  const password = type === 'password';
  return `<div class="personal-field"><label for="personal-${name}">${label}</label><div class="personal-input-row"><input id="personal-${name}" name="${name}" type="${type}" ${password ? '' : `value="${escape(value)}"`} autocomplete="${autocomplete}" required ${name === 'nickname' ? 'maxlength="30"' : type === 'email' ? 'maxlength="254"' : password ? 'maxlength="128"' : ''} ${view.phase === 'busy' ? 'disabled' : ''} ${error ? `aria-invalid="true" aria-describedby="personal-${name}-error"` : ''}>${password ? `<button class="personal-link" type="button" data-password-target="${name}" aria-controls="personal-${name}" aria-pressed="false" ${view.phase === 'busy' ? 'disabled' : ''}>显示密码</button>` : ''}</div>${error ? `<p class="personal-field-error" id="personal-${name}-error">${escape(error)}</p>` : ''}</div>`;
};
const submitButton = (view, label, danger = false) => `<button class="personal-primary${danger ? ' personal-primary--danger' : ''}" type="submit" ${view.phase === 'busy' ? 'disabled' : ''}>${view.phase === 'busy' ? '正在保存…' : label}</button>`;

export function renderPersonalCenter(view = {}) {
  if (view.phase === 'loading' || !view.user || !view.summary) return frame('我的', view, stateContent(view), null);
  const { user, summary } = view;
  const entry = (route, label, description, glyph) => `<button class="personal-menu-row" type="button" data-route="${route}" aria-label="${label}"><span class="personal-menu-icon">${icon(glyph)}</span><span class="personal-menu-copy"><span class="personal-menu-label">${label}</span><span class="personal-menu-description">${description}</span></span><span class="personal-menu-arrow">${icon('arrowRight')}</span></button>`;
  const memorized = Number.isInteger(summary.memorized_grammar_count) ? summary.memorized_grammar_count : '—';
  return `<section class="personal-page personal-page--home" aria-labelledby="personal-title" aria-busy="false">
    <h1 id="personal-title" class="sr-only">我的</h1>${notice(view)}
    <div class="personal-home">
      <section class="personal-home-hero" aria-label="个人信息与学习摘要">
        <div class="personal-home-cover"><h2 class="personal-home-name">${escape(user.nickname)}</h2></div>
        <div class="personal-home-profile">${avatar(user.avatar_key)}
          <div class="personal-home-identity"><p>${escape(user.masked_email)}</p></div>
        </div>
        <section class="personal-home-summary" aria-label="学习摘要">
          <div class="personal-home-stat"><div class="personal-home-number"><strong>${escape(summary.cumulative_learning_days)}</strong></div><span>学习天数</span></div>
          <button class="personal-home-stat" type="button" data-route="rewards" aria-label="查看拼图收藏"><span class="personal-home-number"><strong>${escape(summary.puzzle_reward_count)}</strong></span><span>拼图数量</span></button>
          <div class="personal-home-stat"><div class="personal-home-number"><strong>${escape(memorized)}</strong></div><span>背诵语法</span></div>
        </section>
      </section>
      ${summary.cumulative_learning_days === 0 && summary.puzzle_reward_count === 0 ? '<p class="personal-hint">开始学习，积累学习日和拼图收藏。</p>' : ''}
      <div class="personal-home-menu">${entry('profile', '个人资料', '头像、昵称与邮箱', 'user')}${entry('settings', '设置', '声音、读音与显示', 'volume')}${entry('security', '账号与安全', '密码与账号管理', 'circle-check')}${entry('about', '关于', '了解おめでどう', 'book')}</div>
    </div>
  </section>`;
}

export function renderProfilePage(view = {}) {
  if (unavailable(view)) return frame('个人资料', view, stateContent(view));
  const user = view.user ?? {};
  const selected = view.values?.avatar_key ?? user.avatar_key;
  return frame('个人资料', view, `<form data-personal-form="profile" novalidate><fieldset ${view.phase === 'busy' ? 'disabled' : ''} ${errorAttrs(view, 'avatar_key')}><legend>系统头像</legend><div class="personal-avatars">${AVATARS.map((key, index) => `<label><input type="radio" name="avatar_key" value="${key}" ${selected === key ? 'checked' : ''} required aria-label="系统头像 ${index + 1}">${avatar(key)}</label>`).join('')}</div>${errorText(view, 'avatar_key')}</fieldset>${field(view, 'nickname', '昵称', 'text', view.values?.nickname ?? user.nickname, 'nickname')}${submitButton(view, '保存个人资料')}</form><section class="personal-card"><h2>更换邮箱</h2><p>当前邮箱：${escape(user.masked_email)}</p><p>请完成新邮箱验证。在验证前，当前邮箱继续有效。</p><form data-personal-form="email" novalidate>${field(view, 'email', '新邮箱', 'email', '', 'email')}${field(view, 'password', '当前密码', 'password', '', 'current-password')}${submitButton(view, '发送新邮箱验证邮件')}</form></section>`);
}

export function renderSettingsPage(view = {}) {
  if (!view.preferences) return frame('设置', view, stateContent(view));
  const prefs = view.preferences;
  const toggle = (name, label) => `<label class="personal-toggle"><span>${label}</span><input type="checkbox" name="${name}" ${prefs[name] ? 'checked' : ''}></label>`;
  return frame('设置', view, `<form data-personal-form="preferences" novalidate><fieldset ${view.phase === 'busy' ? 'disabled' : ''}><legend>声音与播放</legend>${toggle('sound_enabled', '声音总开关')}<label class="personal-field" for="personal-volume">音量<input id="personal-volume" name="volume" type="range" min="0" max="100" step="1" value="${escape(prefs.volume)}" ${errorAttrs(view, 'volume')}><output for="personal-volume">${escape(prefs.volume)}%</output></label>${errorText(view, 'volume')}${toggle('autoplay_title_audio', '标题音频自动播放')}${toggle('autoplay_example_audio', '例句音频自动播放')}</fieldset><fieldset ${view.phase === 'busy' ? 'disabled' : ''}><legend>显示</legend>${toggle('show_reading', '练习与简览显示读音')}<label class="personal-field" for="personal-theme">主题<select id="personal-theme" name="theme" ${errorAttrs(view, 'theme')}><option value="system" ${prefs.theme === 'system' ? 'selected' : ''}>跟随系统</option><option value="light" ${prefs.theme === 'light' ? 'selected' : ''}>浅色</option><option value="dark" disabled>深色（即将开放）</option></select></label>${errorText(view, 'theme')}<p class="personal-hint">当前跟随系统与浅色均使用浅色外观。</p></fieldset>${submitButton(view, '保存设置')}</form>`);
}

export function renderSecurityPage(view = {}) {
  return frame('账号与安全', view, `<form data-personal-form="password" novalidate><h2>修改密码</h2>${field(view, 'current_password', '当前密码', 'password', '', 'current-password')}${field(view, 'new_password', '新密码（10–128 个字符）', 'password', '', 'new-password')}${field(view, 'confirm_password', '确认新密码', 'password', '', 'new-password')}${submitButton(view, '修改密码并重新登录')}</form><div class="personal-entries"><button class="personal-link" type="button" data-personal-action="logout" ${view.phase === 'busy' ? 'disabled' : ''}>退出当前设备</button><p class="personal-hint">退出只结束当前会话，服务端学习数据会保留。</p>${routeButton('clear-learning-data', '清空学习数据')}${routeButton('delete-account', '注销账号')}</div>`);
}

function destructiveForm(view, action, label) {
  if (view.phase === 'success') return backButton('me', '返回我的');
  if (view.acceptedAction) return '';
  return `<form data-personal-form="${action}" novalidate>${field(view, 'password', '当前密码', 'password', '', 'current-password')}<label class="personal-toggle"><input type="checkbox" name="confirm" required ${view.phase === 'busy' ? 'disabled' : ''} ${view.fieldErrors?.confirm ? 'aria-invalid="true" aria-describedby="personal-confirm-error"' : ''}><span>我已了解以上影响，确认${label}</span></label>${view.fieldErrors?.confirm ? `<p class="personal-field-error" id="personal-confirm-error">${escape(view.fieldErrors.confirm)}</p>` : ''}${submitButton(view, label, true)}</form>`;
}

export function renderClearLearningDataPage(view = {}) {
  return frame('清空学习数据', view, `<section class="personal-card"><p>将删除练习记录、错题状态、未完成练习轮次和普通学习日汇总。</p><p>保留账号与个人资料、个人设置、已经获得的拼图奖励及其奖励日依据。</p><p>累计学习天数根据保留的奖励日重新计算，因此可能不为零。清空后不可恢复。</p></section>${destructiveForm(view, 'clear', '清空学习数据')}`, 'security');
}

export function renderDeleteAccountPage(view = {}) {
  return frame('注销账号', view, `<section class="personal-card"><p>确认后进入 14 天注销等待期，学习功能不可用。等待期内可以撤销注销申请。</p><p>到期后按正式隐私规则删除账号个人信息及账号所属数据，仅保留匿名安全审计依据。</p><p>注销不是退出登录。退出当前设备不会删除账号或学习数据。</p></section>${destructiveForm(view, 'delete', '申请注销账号')}`, 'security');
}

export function renderAboutPage() {
  return frame('关于', {}, '<section class="personal-card"><h2>おめでどう</h2><p>版本 0.1.0</p><p>学习记录与拼图收藏按账号保存。</p><p>本地开发邮件箱不向真实邮箱发送邮件；正式邮件服务尚待配置。</p></section>');
}

function renderEmailConfirmation(view) {
  return frame('验证新邮箱', view, `<p>请使用申请变更邮箱时的账号登录，再确认新邮箱。确认后新的邮箱才会生效。</p>${view.phase === 'success' ? backButton('profile', '返回个人资料') : `<button class="personal-primary" type="button" data-personal-action="confirm-email" ${view.phase === 'busy' || ['invalid_or_expired_token', 'token_already_used'].includes(view.code) ? 'disabled' : ''}>${view.phase === 'busy' ? '正在验证…' : '确认新邮箱'}</button>${backButton('profile', '返回个人资料重新申请')}`}`);
}

export function renderPersonalPage(route, view) {
  return ({ me: renderPersonalCenter, profile: renderProfilePage, settings: renderSettingsPage, security: renderSecurityPage, 'clear-learning-data': renderClearLearningDataPage, 'delete-account': renderDeleteAccountPage, about: renderAboutPage, 'confirm-email-change': renderEmailConfirmation })[route](view);
}

export function createPersonalCenterController({ route, accountApi, authSession, token = '', onChange = () => {}, onNavigate = () => {}, onAccountError = () => false, onTokenUsed = () => {}, onIdentityChanged = () => {} } = {}) {
  let state = Object.freeze({ phase: 'loading', fieldErrors: {} });
  let alive = true;
  let confirmedPreferences;
  let accepted;
  const publish = patch => { if (!alive) return; state = Object.freeze({ ...state, ...patch }); onChange(state); };
  const unsubscribePreferences = route === 'settings' ? authSession?.subscribePreferences?.(preferences => {
    if (!alive || !preferences) return;
    confirmedPreferences = preferences;
    // A confirmed snapshot updates rollback state immediately, but the current
    // form keeps its own pending values until its submission finishes.
    if (state.phase !== 'busy') publish({ phase: 'ready', preferences, fieldErrors: {}, code: null, message: '' });
  }) : null;
  const fail = error => {
    if (!alive || onAccountError(error)) return;
    publish({ phase: 'error', code: error.code, message: ERRORS[error.code] ?? '操作失败，请稍后重试。', ...(confirmedPreferences ? { preferences: confirmedPreferences } : {}) });
  };
  async function start() {
    if (!alive || state.phase === 'busy') return;
    publish({ phase: 'loading', message: '', fieldErrors: {} });
    try {
      if (route === 'me') {
        const [identity, summary] = await Promise.all([accountApi.me(), accountApi.summary()]);
        publish({ phase: 'ready', user: Object.freeze({ ...identity.user }), summary: Object.freeze({ ...summary }) });
      } else if (route === 'profile') { const result = await accountApi.me(); publish({ phase: 'ready', user: Object.freeze({ ...result.user }) }); }
      else if (route === 'settings') {
        const loaded = authSession?.loadPreferences ? await authSession.loadPreferences() : Object.freeze({ ...(await accountApi.preferences()).preferences });
        const preferences = authSession?.loadPreferences && authSession.getState ? authSession.getState().preferences : loaded;
        if (!preferences) return;
        confirmedPreferences = preferences; publish({ phase: 'ready', preferences: confirmedPreferences });
      }
      else publish({ phase: 'ready' });
    } catch (error) { fail(error); }
  }
  async function finishAccepted() {
    const { action, result } = accepted;
    const refreshed = await authSession.refresh({ force: true });
    if (!refreshed || authSession.getState && refreshed !== authSession.getState()) return;
    // The status destination itself is guarded and does not retain the
    // destructive form as the cancellation's intended learning destination.
    if (action === 'delete' && alive) { onNavigate('#/me/account-status'); return; }
    // Refresh can accept a restricted identity or handle a 401 without throwing.
    // Let the shared guard replace this page before any successful-save paint.
    if (onIdentityChanged({ guardOnly: true })) return;
    if (!alive) { onIdentityChanged(); return; }
    if (refreshed.user?.status !== 'active' || !refreshed.user.email_verified_at) {
      if (action === 'delete') onNavigate('#/me/account-status');
      return;
    }
    accepted = null;
    publish({ phase: 'success', acceptedAction: null, user: refreshed.user, values: {}, message: action === 'profile' ? '个人资料已保存。' : action === 'confirm-email' ? '新邮箱验证已完成。' : '注销申请已受理。' });
    return result;
  }
  async function submit(input = {}, action) {
    if (!alive || state.phase === 'busy') return;
    if (action === 'retry') {
      if (accepted) action = accepted.action;
      else if (route === 'confirm-email-change') action = 'confirm-email';
      else return start();
    }
    const errors = {};
    const values = {};
    let payload;
    if (!accepted) {
      if (action === 'profile') {
        payload = { nickname: String(input.nickname ?? '').trim(), avatar_key: input.avatar_key };
        Object.assign(values, payload);
        if (!payload.nickname || [...payload.nickname].length > 30 || /[\p{Cc}\p{Cf}]/u.test(payload.nickname)) errors.nickname = '昵称须为 1–30 个字符，不能包含控制字符。';
        if (!AVATARS.includes(payload.avatar_key)) errors.avatar_key = '请选择系统头像。';
      } else if (action === 'preferences') {
        payload = Object.fromEntries(PREFERENCE_KEYS.map(key => [key, input[key]]));
        if (!Number.isInteger(payload.volume) || payload.volume < 0 || payload.volume > 100) errors.volume = '音量须为 0–100 的整数。';
        if (!['system', 'light'].includes(payload.theme)) errors.theme = '请选择跟随系统或浅色。';
        if (PREFERENCE_KEYS.filter(key => !['volume', 'theme'].includes(key)).some(key => typeof payload[key] !== 'boolean')) errors.preferences = '请检查设置值。';
      } else if (action === 'email') {
        payload = { email: String(input.email ?? '').trim(), password: input.password };
        if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/u.test(payload.email) || payload.email.length > 254) errors.email = '请填写有效的邮箱地址。';
        if (!payload.password || [...payload.password].length > 128) errors.password = '请填写当前密码。';
      } else if (action === 'password') {
        payload = { current_password: input.current_password, new_password: input.new_password };
        if (!payload.current_password || [...payload.current_password].length > 128) errors.current_password = '请填写当前密码。';
        if ([...(payload.new_password ?? '')].length < 10 || [...payload.new_password].length > 128) errors.new_password = '密码须为 10–128 个字符。';
        if (payload.new_password !== input.confirm_password) errors.confirm_password = '两次输入的密码不一致。';
      } else if (['clear', 'delete'].includes(action)) {
        payload = { password: input.password, confirm: input.confirm === true };
        if (!payload.password || [...payload.password].length > 128) errors.password = '请填写当前密码。';
        if (!payload.confirm) errors.confirm = '请确认操作的影响范围。';
      } else if (action === 'confirm-email') {
        if (!token) { fail({ code: 'invalid_or_expired_token' }); return; }
        payload = { token };
      } else if (action !== 'logout') return;
    }
    if (Object.keys(errors).length) { publish({ phase: 'error', fieldErrors: errors, values, message: '请检查填写内容。' }); return; }
    publish({ phase: 'busy', fieldErrors: {}, values, focusField: PREFERENCE_KEYS.includes(input.focusField) ? input.focusField : null, code: null, message: '正在保存…', ...(action === 'preferences' && !accepted ? { preferences: Object.freeze({ ...payload }) } : {}) });
    try {
      if (accepted) { await finishAccepted(); return; }
      if (action === 'profile') {
        const result = await accountApi.updateProfile(payload);
        if (!alive) return;
        if (authSession) { accepted = { action, result }; publish({ acceptedAction: action }); await finishAccepted(); }
        else publish({ phase: 'success', user: Object.freeze({ ...state.user, ...result.user }), values: {}, message: '个人资料已保存。' });
      } else if (action === 'preferences') {
        const preferences = authSession?.savePreferences ? await authSession.savePreferences(payload) : Object.freeze({ ...(await accountApi.updatePreferences(payload)).preferences });
        if (!alive || !preferences) return;
        confirmedPreferences = preferences; publish({ phase: 'success', preferences: confirmedPreferences, message: '设置已保存。' });
      } else if (action === 'email') {
        const result = await accountApi.changeEmail(payload); publish({ phase: 'success', message: `新邮箱验证邮件已申请发送至 ${result.pending_email}。请完成验证；当前邮箱继续有效。` });
      } else if (action === 'password') {
        await accountApi.changePassword(payload);
        // The server revoked the cookie even when navigation disposed this form.
        authSession.clear({ preserveIntent: true });
        if (!alive) { onIdentityChanged(); return; }
        publish({ phase: 'success', message: '密码已修改，请重新登录。' }); onNavigate('#/login');
      } else if (action === 'logout') {
        await authSession.logout();
        // Logout revoked the session even if navigation disposed this form.
        if (onIdentityChanged() || !alive) return;
        publish({ phase: 'success', message: '已退出当前设备。' }); onNavigate('#/login');
      } else if (action === 'clear') {
        const result = await accountApi.clearLearningData(payload); publish({ phase: 'success', message: `学习数据已清空，拼图奖励已保留。累计学习天数为 ${result.cumulative_learning_days} 天。` });
      } else if (action === 'delete') {
        const result = await accountApi.requestDeletion(payload);
        // This accepted response is authoritative before the follow-up read.
        // Cancellation returns to learning, never to the destructive form.
        authSession.handleError?.({ code: 'account_pending_deletion' }, '#/learning');
        if (!alive) onIdentityChanged();
        accepted = { action, result }; publish({ acceptedAction: action }); await finishAccepted();
      } else if (action === 'confirm-email') {
        const result = await accountApi.confirmEmailChange(payload); if (!alive) return;
        onTokenUsed(); token = ''; accepted = { action, result }; publish({ acceptedAction: action }); await finishAccepted();
      }
    } catch (error) { fail(error); }
  }
  return Object.freeze({ getState: () => state, start, submit, dispose() { alive = false; unsubscribePreferences?.(); } });
}

export function bindPersonalCenterEvents(root, controller) {
  root.querySelectorAll('[data-personal-form]').forEach(form => {
    const save = event => {
      event.preventDefault();
      const values = {};
      for (const name of ['nickname', 'avatar_key', 'email', 'password', 'current_password', 'new_password', 'confirm_password', 'confirm', ...PREFERENCE_KEYS]) {
        const input = form.elements.namedItem(name); if (!input) continue;
        values[name] = ['confirm', 'sound_enabled', 'show_reading', 'autoplay_title_audio', 'autoplay_example_audio'].includes(name) ? input.checked : name === 'volume' ? Number(input.value) : input.value;
      }
      if (form.dataset.personalForm === 'preferences') values.focusField = event.target?.name;
      void controller.submit(values, form.dataset.personalForm);
    };
    form.addEventListener('submit', save);
    if (form.dataset.personalForm === 'preferences') form.addEventListener('change', save);
  });
  root.querySelectorAll('[data-personal-action]').forEach(button => button.addEventListener('click', () => { void controller.submit({}, button.dataset.personalAction); }));
  root.querySelectorAll('[data-password-target]').forEach(button => button.addEventListener('click', () => {
    const input = root.querySelector(`[name="${button.dataset.passwordTarget}"]`); if (!input) return;
    input.type = input.type === 'password' ? 'text' : 'password'; button.setAttribute('aria-pressed', String(input.type === 'text')); button.textContent = input.type === 'text' ? '隐藏密码' : '显示密码';
  }));
  if (controller.getState().phase === 'error') root.querySelector('[data-personal-notice]')?.focus();
  else if (controller.getState().phase === 'success' && PREFERENCE_KEYS.includes(controller.getState().focusField)) root.querySelector(`[name="${controller.getState().focusField}"]`)?.focus();
}
