import { api } from './api.js?v=20261111-card-three-columns';

const escapeHtml = value => String(value ?? '').replace(/[&<>"']/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
const statuses = {pending_verification: '待验证', active: '正常', disabled: '已禁用', pending_deletion: '等待注销'};
const templates = {
  verify_email: {label: '邮箱验证', route: 'verify-email', subject: 'メールアドレスの確認'},
  reset_password: {label: '重置密码', route: 'reset-password', subject: 'パスワードの再設定'},
  change_email: {label: '变更邮箱', route: 'confirm-email-change', subject: '新しいメールアドレスの確認'},
};
const auditLabels = {
  login_session_replaced: '达到设备上限，替换旧登录', mail_delivery_failed: '开发邮件写入失败',
  password_reset: '密码重置', email_changed: '邮箱变更', password_changed: '修改密码',
  learning_data_cleared: '清空学习数据', account_deletion_requested: '申请注销',
  account_deletion_cancelled: '撤销注销', admin_user_disabled: '后台禁用账号', admin_user_restored: '后台恢复账号',
};
const lookup = (map, key) => Object.hasOwn(map, key) ? map[key] : null;
const count = (value, fallback = 0) => Number.isSafeInteger(value) && value >= 0 ? value : fallback;
const timestamp = value => typeof value === 'string' && /T.*(?:Z|[+-]\d{2}:\d{2})$/.test(value) && Number.isFinite(Date.parse(value));
const dateText = value => timestamp(value) ? new Intl.DateTimeFormat('zh-CN', {timeZone: 'Asia/Shanghai', dateStyle: 'medium', timeStyle: 'short'}).format(new Date(value)) : '—';
const disclaimer = '<p class="admin-mail-notice">本地开发基础设施：此邮件箱不会向真实邮箱发送邮件，不代表真实邮件已送达。一次性链接仅供本地测试。</p>';
const views = new WeakMap();

function userQuery(query = new URLSearchParams(), changes = {}) {
  const q = changes.q ?? query.get('q') ?? '';
  const status = changes.status ?? query.get('status') ?? '';
  const page = changes.page ?? query.get('page') ?? '1';
  const result = new URLSearchParams();
  if (q) result.set('q', q);
  if (lookup(statuses, status)) result.set('status', status);
  result.set('page', /^[1-9]\d*$/.test(String(page)) && Number.isSafeInteger(Number(page)) ? String(page) : '1');
  return result;
}

function pagination(data) {
  const page = Math.max(1, count(data.page, 1));
  const pages = Math.max(1, Math.ceil(count(data.total) / Math.max(1, count(data.page_size, 50))));
  return `<nav class="admin-pagination" aria-label="分页"><button data-page="${page - 1}" ${page <= 1 ? 'disabled' : ''}>上一页</button><span>第 ${page} / ${pages} 页，共 ${count(data.total)} 条</span><button data-page="${page + 1}" ${page >= pages ? 'disabled' : ''}>下一页</button></nav>`;
}

function phaseMarkup(phase, error, noun) {
  if (phase === 'loading') return `<p class="empty" role="status">正在加载${noun}…</p>`;
  if (phase === 'error') return `<div class="error"><p role="status">加载失败：${escapeHtml(error || '请求失败')}</p><button data-retry>重试</button></div>`;
  return '';
}

function deletionText(user, now) {
  if (user.status !== 'pending_deletion') return '—';
  if (!timestamp(user.deletion_scheduled_at)) return '注销时间暂不可用';
  const hours = Math.ceil((Date.parse(user.deletion_scheduled_at) - now.getTime()) / 3_600_000);
  return hours <= 0 ? '等待后台处理' : `剩余 ${Math.floor(hours / 24)} 天 ${hours % 24} 小时`;
}

export function usersMarkup({phase = 'loading', data = {}, error = '', q = '', status = '', now = new Date()} = {}) {
  const query = userQuery(new URLSearchParams(), {q, status, page: data.page || 1});
  const disabled = phase === 'ready' ? '' : ' disabled';
  const header = `<header class="management-heading"><div><p class="eyebrow">账号与安全</p><h1>用户管理</h1></div><span class="management-tag">最多 3 台设备同时登录</span></header><form data-user-filters class="toolbar admin-user-filters management-filters"><label class="management-search">搜索邮箱或昵称<input data-user-search type="search" maxlength="254" value="${escapeHtml(q)}" placeholder="邮箱或昵称"${disabled}></label><label>账号状态<select data-user-status${disabled}><option value="">全部状态</option>${Object.entries(statuses).map(([key, label]) => `<option value="${key}" ${status === key ? 'selected' : ''}>${label}</option>`).join('')}</select></label><button class="primary" type="submit"${disabled}>搜索</button></form>`;
  const phaseContent = phaseMarkup(phase, error, '用户');
  if (phaseContent) return header + phaseContent;
  const items = Array.isArray(data.items) ? data.items : [];
  const rows = items.map(user => `<tr><td><a href="#/users/${escapeHtml(encodeURIComponent(user.id))}?${escapeHtml(query)}">${escapeHtml(user.nickname || '未设置昵称')}</a></td><td>${escapeHtml(user.email || '—')}</td><td><span class="user-state state-${escapeHtml(lookup(statuses, user.status) ? user.status : 'unknown')}">${escapeHtml(lookup(statuses, user.status) || '未知状态')}</span></td><td>${dateText(user.created_at)}</td><td>${deletionText(user, now)}</td></tr>`).join('');
  return header + `<section class="management-list users-workspace"><div class="management-list-title"><h2>账号列表</h2><span>共 ${count(data.total)} 位用户</span></div>` + (rows ? `<div class="admin-table-wrap"><table class="admin-users-table"><thead><tr><th>昵称 / 详情</th><th>邮箱</th><th>状态</th><th>注册时间（北京时间）</th><th>注销状态</th></tr></thead><tbody>${rows}</tbody></table></div>` : '<p class="empty" role="status">暂无符合条件的用户。</p>') + pagination(data) + '</section>';
}

export function userDetailMarkup({phase = 'loading', data = {}, error = '', query = new URLSearchParams(), now = new Date()} = {}) {
  const header = `<header class="management-heading"><div><a href="#/users?${escapeHtml(userQuery(query))}">← 返回用户列表</a><h1>用户详情</h1></div></header>`;
  const phaseContent = phaseMarkup(phase, error, '用户详情');
  if (phaseContent) return header + phaseContent;
  const user = data.user || {};
  const action = user.status === 'disabled' ? 'restore' : ['active', 'pending_verification'].includes(user.status) ? 'disable' : null;
  const events = (Array.isArray(data.recent_security_events) ? data.recent_security_events : []).filter(event => event && lookup(auditLabels, event.event) && ['success', 'failure'].includes(event.result)).slice(0, 20);
  return header + `<section class="review-panel admin-user-detail"><div class="user-profile-heading"><span class="user-avatar" aria-hidden="true">${escapeHtml((user.nickname || '用').slice(0,1))}</span><div><h2>${escapeHtml(user.nickname || '未设置昵称')}</h2><span class="user-state state-${escapeHtml(lookup(statuses,user.status)?user.status:'unknown')}">${escapeHtml(lookup(statuses,user.status)||'未知状态')}</span></div></div><dl><dt>用户编号</dt><dd>${escapeHtml(user.id)}</dd><dt>邮箱</dt><dd>${escapeHtml(user.email)}</dd><dt>脱敏邮箱</dt><dd>${escapeHtml(user.masked_email)}</dd><dt>账号状态</dt><dd>${escapeHtml(lookup(statuses, user.status) || '未知状态')}</dd><dt>同时登录上限</dt><dd>3 台设备</dd><dt>邮箱验证时间</dt><dd>${dateText(user.email_verified_at)}</dd><dt>注册时间</dt><dd>${dateText(user.created_at)}</dd><dt>更新时间</dt><dd>${dateText(user.updated_at)}</dd>${user.status === 'pending_deletion' ? `<dt>注销申请时间</dt><dd>${dateText(user.deletion_requested_at)}</dd><dt>计划处理时间</dt><dd>${dateText(user.deletion_scheduled_at)} · ${deletionText(user, now)}</dd>` : ''}</dl><p>时间均为北京时间。${user.status === 'pending_deletion' ? '注销等待期内不能在后台禁用或恢复账号。' : '禁用会退出该账号所有设备；恢复后需重新登录，未验证账号仍需邮箱验证。'}</p>${action ? `<button class="${action === 'disable' ? 'danger' : 'primary'}" data-user-action="${action}">${action === 'disable' ? '禁用账号' : '恢复账号'}</button>` : ''}<p data-user-message role="status"></p></section><section class="review-panel user-security-panel"><h2>最近安全操作</h2>${events.length ? `<ul>${events.map(event => `<li>${lookup(auditLabels, event.event)} · ${event.result === 'success' ? '成功' : '失败'} · ${dateText(event.created_at)}</li>`).join('')}</ul>` : '<p>暂无安全操作记录。</p>'}</section>`;
}

export function devMailMarkup({phase = 'loading', data = {}, error = ''} = {}) {
  const header = `<header><p class="eyebrow">本地开发基础设施</p><h1>开发邮件</h1>${disclaimer}</header>`;
  const phaseContent = phaseMarkup(phase, error, '邮件');
  if (phaseContent) return header + phaseContent;
  const items = Array.isArray(data.items) ? data.items : [];
  const rows = items.map(message => `<tr><td><a href="#/dev-mail/${escapeHtml(encodeURIComponent(message.id))}?page=${Math.max(1, count(data.page, 1))}">${escapeHtml(lookup(templates, message.template)?.label || '未知邮件类型')}</a></td><td>${escapeHtml(message.to)}</td><td>${dateText(message.created_at)}</td><td>${dateText(message.expires_at)}</td></tr>`).join('');
  return header + (rows ? `<div class="admin-table-wrap"><table class="admin-users-table"><thead><tr><th>邮件 / 详情</th><th>收件人</th><th>创建时间（北京时间）</th><th>链接到期时间</th></tr></thead><tbody>${rows}</tbody></table></div>` : '<p class="empty" role="status">暂无开发邮件。</p>') + pagination(data);
}

function safeMailLink(message, publicOrigin) {
  if (!message || !['id', 'to', 'template', 'subject', 'text', 'created_at', 'expires_at'].every(key => typeof message[key] === 'string')) return null;
  const template = lookup(templates, message.template);
  if (!template || !/^mail_[a-f0-9]{32}$/.test(message.id) || message.subject !== template.subject || !/^[^\s<>@]+@[^\s<>@]+\.[^\s<>@]+$/.test(message.to) || !timestamp(message.created_at) || !timestamp(message.expires_at)) return null;
  try {
    const configured = new URL(publicOrigin);
    if (!['http:', 'https:'].includes(configured.protocol) || configured.username || configured.password || configured.pathname !== '/' || configured.search || configured.hash || /[\s<>"'\\]/.test(publicOrigin)) return null;
    const prefix = `確認リンク: ${publicOrigin.replace(/\/+$/, '')}/#/${template.route}?token=`;
    if (!message.text.startsWith(prefix) || !/^[A-Za-z0-9_-]{43}$/.test(message.text.slice(prefix.length))) return null;
    const link = message.text.slice('確認リンク: '.length);
    const target = new URL(link);
    return target.origin === configured.origin && target.pathname === '/' && !target.search && !target.username && !target.password ? link : null;
  } catch { return null; }
}

export function devMailDetailMarkup({phase = 'loading', data = {}, error = '', publicOrigin = '', query = new URLSearchParams()} = {}) {
  const page = userQuery(query).get('page');
  const header = `<header><a href="#/dev-mail?page=${page}">← 返回开发邮件</a><h1>开发邮件详情</h1>${disclaimer}</header>`;
  const phaseContent = phaseMarkup(phase, error, '邮件详情');
  if (phaseContent) return header + phaseContent;
  const link = safeMailLink(data, publicOrigin);
  if (!link) return header + '<p class="error" role="status">邮件内容无效，未显示链接。</p>';
  return header + `<section class="review-panel admin-user-detail"><h2>${escapeHtml(data.subject)}</h2><dl><dt>邮件类型</dt><dd>${lookup(templates, data.template).label}</dd><dt>收件人</dt><dd>${escapeHtml(data.to)}</dd><dt>创建时间</dt><dd>${dateText(data.created_at)}</dd><dt>链接到期时间</dt><dd>${dateText(data.expires_at)}</dd></dl><p>链接可能已经过期、使用或被新邮件替换，请以账号流程的实际结果为准。</p><a class="admin-mail-link" href="${escapeHtml(link)}" target="_blank" rel="noopener noreferrer">打开${lookup(templates, data.template).label}链接</a></section>`;
}

function startView(root, isCurrent) {
  const token = {};
  views.set(root, token);
  return () => views.get(root) === token && isCurrent();
}

export async function renderUserManagement(root, {query = new URLSearchParams(), userId = null, request = api, navigate = path => {location.hash = path;}, confirmAction = message => globalThis.confirm(message), isCurrent = () => true} = {}) {
  const valid = startView(root, isCurrent);
  const params = userQuery(query);
  let saving = false;
  const markup = state => userId ? userDetailMarkup({...state, query: params}) : usersMarkup({...state, q: params.get('q') || '', status: params.get('status') || ''});
  const go = changes => navigate(`/users?${userQuery(params, changes)}`);
  const bindFilters = ready => {
    root.querySelector('[data-user-filters]')?.addEventListener('submit', event => {
      event.preventDefault();
      if (ready && valid()) go({q: root.querySelector('[data-user-search]').value.trim(), status: root.querySelector('[data-user-status]').value, page: 1});
    });
    root.querySelector('[data-user-status]')?.addEventListener('change', () => {
      if (ready && valid()) go({status: root.querySelector('[data-user-status]').value, page: 1});
    });
  };
  const load = async () => {
    if (!valid()) return false;
    root.innerHTML = markup({phase: 'loading'});
    bindFilters(false);
    try {
      const apiQuery = new URLSearchParams(params); apiQuery.set('page_size', '50');
      const data = await request(userId ? `/api/users/${encodeURIComponent(userId)}` : `/api/users?${apiQuery}`);
      if (!valid()) return false;
      root.innerHTML = markup({phase: 'ready', data});
      bindFilters(true);
      root.querySelectorAll('[data-page]').forEach(button => button.addEventListener('click', () => {if (!button.disabled) go({page: button.dataset.page});}));
      const button = root.querySelector('[data-user-action]');
      button?.addEventListener('click', async () => {
        if (saving || !valid()) return;
        const action = button.dataset.userAction;
        if (!['disable', 'restore'].includes(action)) return;
        if (!confirmAction(action === 'disable' ? '确认禁用此账号？该账号的登录会话会立即失效。' : '确认恢复此账号？用户需要重新登录，未验证邮箱仍需验证。')) return;
        saving = true; button.disabled = true;
        const message = root.querySelector('[data-user-message]'); message.textContent = '正在保存…';
        try {
          await request(`/api/users/${encodeURIComponent(userId)}/${action}`, {method: 'POST', body: '{}'});
          if (valid() && await load()) root.querySelector('[data-user-message]').textContent = action === 'disable' ? '账号已禁用。' : '账号已恢复，请重新登录。';
        } catch (error) { if (valid()) message.textContent = `操作失败：${error.message}`; }
        finally { saving = false; button.disabled = false; }
      });
      return true;
    } catch (error) {
      if (!valid()) return false;
      root.innerHTML = markup({phase: 'error', error: error.message});
      bindFilters(false);
      root.querySelector('[data-retry]')?.addEventListener('click', load);
      return false;
    }
  };
  return load();
}

export async function renderDevMailManagement(root, {query = new URLSearchParams(), messageId = null, publicOrigin = '', request = api, navigate = path => {location.hash = path;}, isCurrent = () => true} = {}) {
  const valid = startView(root, isCurrent);
  const page = userQuery(query).get('page');
  const markup = state => messageId ? devMailDetailMarkup({...state, publicOrigin, query}) : devMailMarkup(state);
  const load = async () => {
    if (!valid()) return;
    root.innerHTML = markup({phase: 'loading'});
    try {
      const data = await request(messageId ? `/api/dev-mail/${encodeURIComponent(messageId)}` : `/api/dev-mail?page=${page}&page_size=50`);
      if (!valid()) return;
      root.innerHTML = markup({phase: 'ready', data});
      root.querySelectorAll('[data-page]').forEach(button => button.addEventListener('click', () => {if (!button.disabled) navigate(`/dev-mail?page=${button.dataset.page}`);}));
    } catch (error) {
      if (!valid()) return;
      root.innerHTML = markup({phase: 'error', error: error.message});
      root.querySelector('[data-retry]')?.addEventListener('click', load);
    }
  };
  return load();
}
