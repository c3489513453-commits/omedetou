import { renderTextbookCover as cover, formatTextbookLevels } from '../components/textbook-cover.js';
// Fixtures are used only by the explicit preview entry. Live mode receives its catalog and API.
export const PREVIEW_BOOKS = [
  { title: '蓝宝书', subtitle: '日本语能力考试文法', level: 'N1—N5', total: 850, completed: 230, round: 2, color: '#687e87', description: '从基础句型到进阶表达，按等级梳理日语语法。通过含义、接续与例句，逐步建立完整的语法知识体系。' },
  { title: '新完全掌握', subtitle: '日语能力考试 · 文法', level: 'N2', total: 230, completed: 0, round: 1, color: '#89977e', description: '围绕相近表达和常见考点展开学习。在比较中理解语法差异，在练习中掌握准确用法。' },
  { title: '大家的日本语', subtitle: '初级语法 · 一步一步', level: 'N4—N5', total: 125, completed: 0, round: 1, color: '#bd9290', description: '从日常生活中的基础句型出发，循序渐进地理解日语表达，适合初学者建立语法基础。' },
  { title: '日本语综合教程', subtitle: '把知识连成体系', level: 'N1—N3', total: 430, completed: 0, round: 1, color: '#ad9a76', description: '以主题串联语法与表达，结合例句理解使用情境，让零散的知识点逐渐形成体系。' },
  { title: '日语句型辞典', subtitle: '从句型理解表达', level: 'N1—N5', total: 650, completed: 0, round: 1, color: '#8d8297', description: '按句型整理日语表达，结合使用场景比较近义语法，适合学习与查阅。' },
  { title: 'TRY! 日语文法', subtitle: '在阅读中学习语法', level: 'N3', total: 180, completed: 0, round: 1, color: '#b28c70', description: '从短篇阅读出发，理解句型在上下文中的使用方法。' },
  { title: '日语语法新思维', subtitle: '理解语言的逻辑', level: 'N2—N4', total: 320, completed: 0, round: 1, color: '#7f9994', description: '从表达意图理解句型，让语法学习更有条理。' },
  { title: '标准日本语', subtitle: '基础与应用', level: 'N4—N5', total: 275, completed: 0, round: 1, color: '#b196a5', description: '通过日常场景学习基础表达，逐步建立语法体系。' },
  { title: '语法随身记', subtitle: '每天积累一点', level: 'N1', total: 200, completed: 0, round: 1, color: '#929274', description: '整理常用进阶句型，适合分阶段复习与巩固。' },
  { title: '日本语表达进阶', subtitle: '让表达更自然', level: 'N1—N2', total: 380, completed: 0, round: 1, color: '#74869c', description: '结合情境理解语气、接续与表达差异，提升表达的准确性。' },
];
export function dailyOptions(total) {
  if (!Number.isInteger(total) || total < 1) return [];
  return [...new Set([...Array.from({ length: Math.floor(total / 50) }, (_, i) => (i + 1) * 50), ...(total % 50 ? [total % 50] : [])])];
}
const remainingGrammar = book => Math.max(0, (book?.total || 0) - (book?.completed || 0));
const selectedDailyGoal = book => {
  const options = dailyOptions(remainingGrammar(book));
  return options.reduce((best, value) => Math.abs(value - (book.daily_goal || 50)) < Math.abs(best - (book.daily_goal || 50)) ? value : best, options[0] || 0);
};
export const planDays = (total, completed, daily) => Math.ceil(Math.max(0, total - completed) / daily);
const pendingPreviewBooks = [];
const statusCopy = { failed: '解析失败 · 请检查材料后重新上传', waiting_configuration: '等待解析服务配置 · 暂不可学习', waiting_review: '内容待发布 · 暂不可学习', empty: '暂无可学习语法' };
const diagnosticDetails = b => ['failed', 'waiting_configuration'].includes(b.status) ? [...new Set([b.message, b.error_summary, ...(b.jobs ?? []).map(job => job.error_summary)].filter(value => typeof value === 'string' && value.trim()).map(value => value.trim()))].map(message => `<p class="tp-detail-status" role="status">${escape(message)}</p>`).join('') : '';
const bookDetails = (b, art = cover(b)) => `${art}<div class="tp-detail-copy"><p class="tp-eyebrow">${!b.can_append && statusCopy[b.status] || (!b.can_append && b.processing ? '正在解析 · 语法数量待解析' : `${escape(b.level)} <span>·</span> 共 ${b.total} 个语法`)}</p><h2>${escape(b.title)}</h2><p>${escape(b.description)}</p>${b.can_append ? '' : diagnosticDetails(b)}</div>`;
const escape = value => String(value ?? '').replaceAll('&', '&amp;').replaceAll('<', '&lt;').replaceAll('>', '&gt;').replaceAll('"', '&quot;');

function renderWheels(book, daily) {
  const amounts = dailyOptions(remainingGrammar(book));
  const days = [...new Set(amounts.map(n => planDays(book.total, book.completed, n)))].sort((a, b) => a - b);
  return `<div class="tp-wheels">${[['daily', amounts, daily, '个', '每日学习语法'], ['days', days, planDays(book.total, book.completed, daily), '天', '完成天数']].map(([kind, values, selected, unit, label]) => `<div class="tp-wheel" data-wheel="${kind}" tabindex="0" role="group" aria-label="${label}">${values.map(value => `<button data-value="${value}" aria-pressed="${value === selected}">${value}<small> ${unit}</small></button>`).join('')}</div>`).join('')}</div>`;
}

function bindWheel(wheel, commit) {
  let timer, holding = false, drag = null, moved = false;
  const rows = [...wheel.querySelectorAll('button')];
  const nearest = () => rows.reduce((a, b) => Math.abs(b.offsetTop + b.offsetHeight / 2 - wheel.scrollTop - wheel.clientHeight / 2) < Math.abs(a.offsetTop + a.offsetHeight / 2 - wheel.scrollTop - wheel.clientHeight / 2) ? b : a);
  const settle = () => {
    clearTimeout(timer);
    timer = setTimeout(() => {
      if (!wheel.isConnected || holding) return;
      const row = nearest();
      wheel.scrollTo({ top: row.offsetTop - (wheel.clientHeight - row.offsetHeight) / 2, behavior: 'smooth' });
      commit(Number(row.dataset.value));
    }, 260);
  };
  wheel.addEventListener('scroll', settle);
  wheel.addEventListener('pointerdown', event => {
    clearTimeout(timer); holding = true; moved = false;
    if (event.pointerType === 'mouse') {
      drag = { y: event.clientY, top: wheel.scrollTop };
    }
  });
  wheel.addEventListener('pointermove', event => {
    if (!drag) return;
    if (Math.abs(event.clientY - drag.y) > 4) moved = true;
    if (moved) { wheel.setPointerCapture(event.pointerId); event.preventDefault(); wheel.style.scrollSnapType = 'none'; wheel.scrollTop = drag.top + drag.y - event.clientY; }
  });
  const release = () => { holding = false; drag = null; wheel.style.scrollSnapType = ''; settle(); };
  wheel.addEventListener('pointerup', release);
  wheel.addEventListener('pointercancel', release);
  wheel.addEventListener('click', event => {
    if (moved) { event.preventDefault(); return; }
    const row = event.target.closest('[data-value]');
    if (row) { wheel.scrollTo({ top: row.offsetTop - (wheel.clientHeight - row.offsetHeight) / 2, behavior: 'smooth' }); settle(); }
  });
  wheel.addEventListener('keydown', event => {
    if (!['ArrowUp', 'ArrowDown'].includes(event.key)) return;
    event.preventDefault();
    const index = rows.indexOf(nearest());
    const row = rows[Math.max(0, Math.min(rows.length - 1, index + (event.key === 'ArrowDown' ? 1 : -1)))];
    wheel.scrollTo({ top: row.offsetTop - (wheel.clientHeight - row.offsetHeight) / 2, behavior: 'smooth' }); settle();
  });
}

function bindShelf(shelf) {
  if (!shelf) return;
  let drag = null, moved = false;
  shelf.addEventListener('pointerdown', event => { moved = false; if (event.pointerType === 'mouse') drag = { x: event.clientX, left: shelf.scrollLeft }; });
  shelf.addEventListener('pointermove', event => {
    if (!drag) return;
    if (Math.abs(event.clientX - drag.x) > 5) { moved = true; shelf.setPointerCapture(event.pointerId); shelf.style.scrollSnapType = 'none'; shelf.scrollLeft = drag.left + drag.x - event.clientX; event.preventDefault(); }
  });
  const release = () => {
    if (drag && moved) {
      const pages = [...shelf.querySelectorAll('.tp-shelf-page')];
      const nearest = pages.reduce((a, b) => Math.abs(b.offsetLeft - shelf.scrollLeft) < Math.abs(a.offsetLeft - shelf.scrollLeft) ? b : a);
      shelf.scrollTo({ left: nearest.offsetLeft, behavior: 'smooth' });
    }
    drag = null;
    setTimeout(() => { if (shelf.isConnected) shelf.style.scrollSnapType = ''; }, 350);
  };
  shelf.addEventListener('pointerup', release);
  shelf.addEventListener('pointercancel', release);
  shelf.addEventListener('click', event => { if (moved) { event.preventDefault(); event.stopPropagation(); } }, true);
}

export function mountTextbookPreview(root, { initialTab = 'plan', currentBookTitle = '蓝宝书', onClose = () => {}, live = null, onError = () => false, onSelection = () => {} } = {}) {
  let disposed = false, pollTimer, busy = false, uploadKey = null;
  let appending = null, appendFiles = [], appendKey = null, appendLevels = [];
  let catalogEpoch = 0, pendingExpanded = true, paintedKey = null;
  let tab = new URLSearchParams(globalThis.location?.search ?? '').has('admin-preview') && !live ? 'admin' : initialTab, selected = 1, current = 1, daily = 50, notice = '';
  const catalogItems = catalog => {
    const privateBooks = catalog.items.filter(book => book.custom).reverse();
    const publicBooks = catalog.items.filter(book => !book.custom);
    const selected = publicBooks.findIndex(book => book.id === catalog.selected_id && book.status === 'ready');
    if (selected > 0) publicBooks.unshift(...publicBooks.splice(selected, 1));
    return [...privateBooks, ...publicBooks];
  };
  const normalize = b => ({ ...b, can_append: !!b.custom, custom: false, processing: ['processing', 'waiting_configuration'].includes(b.status), subtitle: b.custom ? '专属语法教材' : '日本语语法', level: formatTextbookLevels(b.levels), color: /^#[0-9a-f]{6}$/i.test(b.color) ? b.color : '#687e87' });
  const books = [{ title: '定制教材', custom: true, description: '' }, ...(live ? catalogItems(live.catalog).map(normalize) : [...pendingPreviewBooks, ...PREVIEW_BOOKS.map(b => ({ ...b }))])];
  const firstReady = live ? books.findIndex(b => b.id === live.catalog.selected_id && b.status === 'ready') : 1 + pendingPreviewBooks.length;
  const initialIndex = books.findIndex(book => book.title === currentBookTitle && !book.custom && !book.processing);
  if (!live && initialIndex >= firstReady) books.splice(firstReady, 0, books.splice(initialIndex, 1)[0]);
  current = firstReady; selected = Math.max(0, current);
  if (live && current < 1) tab = 'books';
  const draft = { name: '', description: '', color: '#687e87', files: [], file_levels: [] };
  if (live) daily = selectedDailyGoal(books[current]);
  const colors = [['#687e87', '雾蓝'], ['#89977e', '灰绿'], ['#bd9290', '玫瑰'], ['#ad9a76', '燕麦'], ['#8d8297', '灰紫'], ['#b28c70', '暖棕']];
  const previous = root.innerHTML;
  const onKey = event => { if (event.key === 'Escape') close(); };
  const dispose = () => { disposed = true; clearTimeout(pollTimer); root.removeEventListener?.('keydown', onKey); };
  root.addEventListener?.('keydown', onKey);
  const close = () => { dispose(); root.innerHTML = previous; onClose(); };
  const schedulePoll = () => {
    clearTimeout(pollTimer);
    if (!live || disposed || !books.some(b => b.processing || b.updating)) return;
    pollTimer = setTimeout(async () => {
      if (disposed) return;
      if (busy) { schedulePoll(); return; }
      if (globalThis.document?.visibilityState === 'hidden') { schedulePoll(); return; }
      try {
        const epoch = catalogEpoch;
        const catalog = await live.api.list();
        if (disposed) return;
        if (epoch !== catalogEpoch || busy) { schedulePoll(); return; }
        const selectedId = books[selected]?.id, currentId = books[current]?.id;
        books.splice(1, books.length - 1, ...catalogItems(catalog).map(normalize));
        selected = Math.max(0, books.findIndex(b => b.id === selectedId));
        current = currentId ? books.findIndex(b => b.id === currentId) : -1;
        paint(); centerWheel();
      } catch (error) { if (!disposed && !onError(error)) { notice = error.message; paint(); } }
      schedulePoll();
    }, 5000);
  };
  const paint = () => {
    const b = books[current] ?? { title: '尚未选择教材', subtitle: '请选择可学习教材', level: '', color: '#687e87', total: 0, completed: 0, round: 1 }, detail = books[selected] ?? books[0];
    const viewKey = `${tab}:${detail.id ?? (detail.custom ? 'new-book' : detail.title)}`;
    const keepPosition = paintedKey === viewKey;
    const reading = keepPosition ? {
      detail: root.querySelector('.tp-detail')?.scrollTop ?? 0,
      shelf: root.querySelector('.tp-shelf')?.scrollLeft ?? 0,
      historyOpen: root.querySelector('.tp-material-history')?.open,
      historyScroll: root.querySelector('.tp-material-history .tp-custom-files')?.scrollTop ?? 0,
      pendingScroll: root.querySelector('.tp-pending-files')?.scrollTop ?? 0,
    } : null;
    const focused = globalThis.document?.activeElement;
    const focusAttribute = keepPosition && root.contains?.(focused) && ['data-material-level','data-append-file-level','data-custom-file-level','data-custom-name','data-custom-description'].find(attr=>focused.hasAttribute(attr));
    const focusState = focusAttribute ? { attribute:focusAttribute, value:focused.getAttribute(focusAttribute), start:focused.selectionStart, end:focused.selectionEnd } : null;
    paintedKey = viewKey;
    const days = daily > 0 ? planDays(b.total, b.completed, daily) : 0;
    const date = new Date(); date.setDate(date.getDate() + Math.max(0, days - 1));
    root.innerHTML = `<section class="tp-page tp-page--${tab}"><header class="tp-header"><button data-tp="back" aria-label="返回学习首页">‹</button><div role="tablist" aria-label="教材与计划"><button role="tab" data-tab="plan" aria-selected="${tab === 'plan'}">修改计划</button><button role="tab" data-tab="books" aria-selected="${tab === 'books'}">更换教材</button></div></header>${tab === 'admin' ? admin() : tab === 'plan' ? `<div class="tp-summary">${cover(b, true)}<div><h1>${escape(b.title)}</h1><span class="tp-round">第 ${b.round} 轮 · ${b.finished ? '本轮完成' : b.completed > 0 ? '学习中' : '待开始'}</span><p>每日 ${daily} 个 · 剩余 ${days} 天</p><div class="tp-progress"><span style="width:${b.total ? b.completed / b.total * 100 : 0}%"></span></div><small>已学 ${b.completed}<span>共 ${b.total} 个语法</span></small></div></div><section class="tp-plan"><h2>制定计划</h2><p class="tp-date">预计完成 <strong>${live && !(b.total > b.completed && daily > 0) ? '—' : date.toLocaleDateString('zh-CN', { timeZone: 'Asia/Shanghai', month: 'long', day: 'numeric' })}</strong></p><div class="tp-wheel-head"><span>每日学习语法</span><span>完成天数</span></div>${b.total > 0 && daily > 0 ? renderWheels(b, daily) : '<p>暂无可学习语法，请选择其它教材。</p>'}</section>` : `<section class="tp-books"><div class="tp-shelf" aria-label="横向滑动浏览教材">${Array.from({ length: Math.ceil(books.length / 4) }, (_, page) => `<div class="tp-shelf-page">${books.slice(page * 4, page * 4 + 4).map((book, offset) => `<button data-book="${page * 4 + offset}" aria-label="查看${escape(book.title)}" aria-pressed="${selected === page * 4 + offset}">${cover(book, true)}<span>${escape(book.title)}</span></button>`).join('')}</div>`).join('')}</div><article class="tp-detail${detail.custom ? ' tp-detail--custom' : ''}">${detail.custom ? customForm() : bookDetails(detail, appendCover(detail)) + appendSection(detail)}</article></section>`}<footer class="tp-footer"><p role="status">${escape(notice)}</p>${tab !== 'admin' ? `<button class="tp-primary" data-tp="confirm"${busy || (live && tab === 'plan' && !(b.total > 0)) ? ' disabled' : ''}>${tab === 'plan' ? '保存计划' : appending === detail.id && detail.id && appendFiles.length ? '上传并解析' : detail.custom ? '定制教材' : detail.status === 'waiting_configuration' ? '等待解析服务，学习其它教材' : detail.processing ? '正在解析中，学习其它教材' : detail.status === 'failed' ? '解析失败，学习其它教材' : live && !detail.custom && detail.status !== 'ready' ? '教材尚未就绪，学习其它教材' : selected === current ? '正在学习' : '选择这本教材'}</button>` : ''}${tab === 'admin' ? '<button class="tp-admin-link" data-tp="student">返回学习端预览</button>' : ''}</footer></section>`;
    root.querySelector('.tp-pending-materials')?.addEventListener('toggle', event => { if (!disposed && event.target.isConnected) pendingExpanded = event.target.open; });
    root.querySelector('[data-tp="back"]').onclick = close;
    root.querySelectorAll('[data-tab]').forEach(el => el.onclick = () => { if (busy) return; appending = null; appendFiles = []; appendKey = null; appendLevels = []; tab = el.dataset.tab; if (tab === 'books') selected = Math.max(0, current); notice = ''; paint(); centerWheel(); });
    root.querySelectorAll('[data-book]').forEach(el => el.onclick = () => { if (busy) return; const left = root.querySelector('.tp-shelf').scrollLeft; selected = Number(el.dataset.book); appending = null; appendFiles = []; appendKey = null; appendLevels = []; notice = ''; paint(); root.querySelector('.tp-shelf').scrollLeft = left; });
    root.querySelectorAll('.tp-wheel').forEach(wheel => bindWheel(wheel, value => {
      const next = wheel.dataset.wheel === 'daily' ? value : dailyOptions(remainingGrammar(b)).filter(n => planDays(b.total, b.completed, n) === value).sort((a, c) => Math.abs(a - daily) - Math.abs(c - daily))[0];
      if (next !== daily) chooseDaily(next, wheel.dataset.wheel);
    }));
    bindShelf(root.querySelector('.tp-shelf'));
    if (busy) root.querySelectorAll('input,textarea,[data-custom-color],[data-custom-upload],[data-custom-remove]').forEach(el => { el.disabled = true; });
    const confirm = root.querySelector('[data-tp="confirm"]');
    if (confirm) confirm.onclick = async () => {
      if (busy || disposed || (live && tab === 'plan' && !(b.total > 0 && daily > 0 && b.status === 'ready'))) return;
      if (live) {
        if (tab === 'books' && !detail.custom && appending !== detail.id && detail.status !== 'ready') { close(); return; }
        if (tab === 'books' && detail.custom && (!draft.name.trim() || !draft.files.length)) { notice = !draft.name.trim() ? '请填写教材名称。' : '首次定制教材，请先上传学习材料。'; paint(); return; }
        if (appending === detail.id && detail.id && !appendFiles.length) { notice = '请先选择要追加的学习材料。'; paint(); return; }
        busy = true; catalogEpoch++; notice = tab === 'plan' ? '正在保存计划…' : (detail.custom || appending === detail.id) ? '正在上传材料…' : '正在选择教材…'; paint();
        try {
          if (tab === 'books' && appending === detail.id && detail.id) {
            appendKey ??= globalThis.crypto?.randomUUID?.() ?? `${Date.now()}-${Math.random()}`;
            const result = await live.api.append(detail.id, appendFiles, appendKey, [...appendLevels]);
            if (disposed) return;
            const index = books.findIndex(book => book.id === detail.id);
            if (index > 0) books[index] = normalize(result.item);
            appending = null; appendFiles = []; appendKey = null; appendLevels = [];
            notice = result.message || '材料已追加，将自动生成学习内容。';
            schedulePoll(); return;
          } else if (tab === 'books' && detail.custom) {
            uploadKey ??= globalThis.crypto?.randomUUID?.() ?? `${Date.now()}-${Math.random()}`;
            const result = await live.api.upload(draft, uploadKey);
            if (disposed) return;
            const item = result.item ?? result.textbook ?? result;
            const currentId = books[current]?.id;
            const existing = books.findIndex(book => book.id === item.id);
            if (existing > 0) books.splice(existing, 1);
            books.splice(1, 0, normalize(item)); current = currentId ? books.findIndex(book => book.id === currentId) : -1; selected = 1;
            draft.name = ''; draft.description = ''; draft.files = []; draft.file_levels = []; uploadKey = null; schedulePoll();
          } else if (tab === 'books') {
            await live.api.select(detail.id); if (disposed) return;
            current = books.findIndex(book => book.id === detail.id); selected = current; daily = selectedDailyGoal(detail);
            onSelection(detail); tab = 'plan';
          } else {
            await live.api.savePlan(b.id, daily); if (disposed) return;
            close(); return;
          }
          notice = '';
        } catch (error) { if (!disposed && !onError(error)) notice = error.message; }
        finally { busy = false; if (!disposed) { paint(); centerWheel(); } }
        return;
      }
      if (tab === 'books' && detail.processing) { close(); return; }
      if (tab === 'books' && detail.custom) {
        if (!draft.name.trim()) { const input = root.querySelector('[data-custom-name]'); input.setCustomValidity('请填写教材名称。'); input.reportValidity(); return; }
        if (!draft.files.length) { root.querySelector('[role="status"]').textContent = '首次定制教材，请先上传学习材料。'; root.querySelector('[data-custom-upload]').focus(); return; }
        // Preview-only state: no upload request or simulated completion timer.
        const pending = { title: draft.name.trim(), description: draft.description.trim() || '材料整理后，语法内容将在这里展示。', color: draft.color, subtitle: '专属语法教材', level: '定制教材', processing: true };
        pendingPreviewBooks.unshift(pending);
        books.splice(1, 0, pending); current++; selected = 1;
        draft.name = ''; draft.description = ''; draft.files = []; draft.file_levels = [];
        notice = '解析状态预览 · 材料尚未提交后台';
        paint();
        return;
      }
      if (tab === 'books') { const firstReady = 1 + pendingPreviewBooks.length; if (selected !== firstReady) books.splice(firstReady, 0, books.splice(selected, 1)[0]); current = firstReady; selected = current; daily = 50; tab = 'plan'; notice = '已在预览中选择教材'; } else notice = `预览计划已保存：每日 ${daily} 个语法`; paint(); centerWheel(); };
    root.querySelector('[data-append-open]')?.addEventListener('click', () => { if (!busy) root.querySelector('[data-append-files]')?.click(); });
    root.querySelector('[data-append-files]')?.addEventListener('change', event => {
      const files = [...event.target.files]; if (!files.length || busy) return;
      if (files.some(file => !/\.(pdf|png|jpe?g|webp|bmp|docx|xmind)$/i.test(file.name))) { notice = '请选择 PDF、图片、Word（.docx）或 XMind 材料。'; paint(); return; }
      appending = detail.id; pendingExpanded = true; appendFiles.push(...files); appendLevels.push(...files.map(() => '')); appendKey = null; notice = ''; paint();
    });
    root.querySelectorAll('[data-append-remove]').forEach(button => button.addEventListener('click', () => {
      if (busy) return;
      const index = Number(button.dataset.appendRemove); appendFiles.splice(index,1); appendLevels.splice(index,1);
      if (!appendFiles.length) appending = null;
      appendKey = null; notice = ''; paint();
    }));
    root.querySelectorAll('[data-append-file-level]').forEach(select => select.addEventListener('change', event => {
      if (busy) return; appendLevels[Number(select.dataset.appendFileLevel)] = event.target.value; appendKey = null;
    }));
    root.querySelectorAll('[data-custom-file-level]').forEach(select => select.addEventListener('change', event => {
      if (busy) return; draft.file_levels[Number(select.dataset.customFileLevel)] = event.target.value; uploadKey = null;
    }));
    const changeMaterial = async (materialId, level, remove = false) => {
      if (busy || disposed) return;
      const material = detail.materials.find(m => m.id === materialId);
      if (!material || material.busy) return;
      if (remove && !globalThis.confirm('移除这份材料及其生成的学习内容？其它材料和已有学习记录会保留。')) return;
      busy = true; catalogEpoch++; notice = remove ? '正在移除材料…' : '正在保存等级…';
      const scroll = root.querySelector('.tp-detail').scrollTop;
      paint();
      try {
        const result = remove ? await live.api.removeMaterial(detail.id, material.id, material.version)
          : await live.api.setMaterialLevel(detail.id, material.id, level || null, material.version);
        if (disposed) return;
        const index = books.findIndex(book => book.id === detail.id);
        if (index > 0) books[index] = normalize(result.item);
        notice = remove ? '材料及其学习内容已移除。' : '材料等级已更新。';
      } catch (error) {
        if (disposed || onError(error)) return;
        notice = error.message;
        if (error.status === 409) {
          const catalog = await live.api.list().catch(() => null);
          if (!disposed && catalog) {
            const fresh = catalog.items.find(book => book.id === detail.id), index = books.findIndex(book => book.id === detail.id);
            if (fresh && index > 0) books[index] = normalize(fresh);
          }
        }
      } finally {
        busy = false;
        if (!disposed) { paint(); root.querySelector('.tp-detail').scrollTop = scroll; const history = root.querySelector('.tp-material-history'); if (history) history.open = true; schedulePoll(); }
      }
    };
    root.querySelectorAll('[data-material-level]').forEach(select => select.addEventListener('change', event => { void changeMaterial(select.dataset.materialLevel, event.target.value); }));
    root.querySelectorAll('[data-material-remove]').forEach(button => button.addEventListener('click', () => { void changeMaterial(button.dataset.materialRemove, null, true); }));
    root.querySelector('[data-custom-name]')?.addEventListener('input', event => { draft.name = event.target.value; uploadKey = null; event.target.setCustomValidity(''); });
    root.querySelectorAll('[data-custom-color]').forEach(button => button.addEventListener('click', () => {
      draft.color = button.dataset.customColor; uploadKey = null;
      root.querySelector('[data-custom-upload]').style.backgroundColor = draft.color;
      root.querySelectorAll('[data-custom-color]').forEach(item => item.setAttribute('aria-pressed', String(item === button)));
    }));
    root.querySelector('[data-custom-description]')?.addEventListener('input', event => { draft.description = event.target.value; uploadKey = null; });
    root.querySelector('[data-custom-upload]')?.addEventListener('click', () => root.querySelector('[data-custom-files]').click());
    root.querySelector('[data-custom-files]')?.addEventListener('change', event => {
      const files = [...event.target.files];
      if (!files.length) return;
      const allowed = /\.(pdf|png|jpe?g|webp|bmp|docx|xmind)$/i;
      if (files.some(file => !allowed.test(file.name))) { root.querySelector('[role="status"]').textContent = '请选择 PDF、PNG/JPG/WebP/BMP 图片、Word（.docx）或 XMind 材料。'; return; }
      pendingExpanded = true; draft.files.push(...files); draft.file_levels.push(...files.map(() => '')); uploadKey = null;
      repaintCustom();
    });
    root.querySelectorAll('[data-custom-remove]').forEach(button => button.addEventListener('click', () => { draft.files.splice(Number(button.dataset.customRemove), 1); draft.file_levels.splice(Number(button.dataset.customRemove), 1); uploadKey = null; repaintCustom(); }));
    if (reading) {
      const history = root.querySelector('.tp-material-history');
      if (history && typeof reading.historyOpen === 'boolean') history.open = reading.historyOpen;
      for (const [selector, position] of [['.tp-material-history .tp-custom-files',reading.historyScroll],['.tp-pending-files',reading.pendingScroll],['.tp-detail',reading.detail]]) {
        const element = root.querySelector(selector); if (element) element.scrollTop = position;
      }
      const shelf = root.querySelector('.tp-shelf'); if (shelf) shelf.scrollLeft = reading.shelf;
      if (focusState) {
        const target=root.querySelector(`[${focusState.attribute}="${CSS.escape(focusState.value)}"]`);
        if (target && !target.disabled) { target.focus({preventScroll:true}); if (typeof focusState.start === 'number') target.setSelectionRange?.(focusState.start,focusState.end); }
      }
    }
    const adminLink = root.querySelector('[data-tp="admin"],[data-tp="student"]');
    if (adminLink) adminLink.onclick = () => { tab = tab === 'admin' ? 'books' : 'admin'; notice = ''; paint(); };
    root.querySelectorAll('[data-admin-page]').forEach(el => el.onclick = () => { root.querySelector('.tp-admin-title').textContent = el.dataset.adminPage; });
    root.querySelector('[data-admin-filter]')?.addEventListener('change', event => { root.querySelectorAll('[data-admin-book]').forEach(el => { el.hidden = event.target.value !== 'all' && el.dataset.adminBook !== event.target.value; }); });
    root.querySelector('[data-admin-save]')?.addEventListener('click', () => { const index = Number(root.querySelector('[data-admin-edit-book]').value); books[index].description = root.querySelector('[data-admin-description]').value; root.querySelector('[role="status"]').textContent = '简介已保存到本次预览，可返回书架查看'; });
    root.querySelector('[data-admin-edit-book]')?.addEventListener('change', event => { root.querySelector('[data-admin-description]').value = books[Number(event.target.value)].description; });
  };
  function repaintCustom() {
    const scroll = root.querySelector('.tp-detail').scrollTop;
    const listScroll = root.querySelector('.tp-custom-files')?.scrollTop ?? 0;
    paint(); root.querySelector('.tp-detail').scrollTop = scroll;
    const list = root.querySelector('.tp-custom-files');
    if (list) list.scrollTop = listScroll;
  }
  function chooseDaily(value, column) {
    const scroll = root.querySelector('.tp-page').scrollTop;
    daily = value; notice = ''; paint(); centerWheel();
    root.querySelector('.tp-page').scrollTop = scroll;
    root.querySelector(`[data-wheel="${column}"]`)?.focus({ preventScroll: true });
  }
  function centerWheel() {
    root.querySelectorAll('.tp-wheel').forEach(wheel => {
      const active = wheel.querySelector('[aria-pressed="true"]');
      if (active) wheel.scrollTop = active.offsetTop - (wheel.clientHeight - active.offsetHeight) / 2;
    });
  }
  function appendCover(book) {
    if (!live || !book.can_append) return cover(book);
    return `<div class="tp-custom-cover tp-append-cover"><button type="button" class="tp-custom-upload tp-cover tp-custom-upload--overlay" data-append-open aria-label="继续上传${escape(book.title)}的学习材料" aria-describedby="tp-append-upload-hint"${busy ? ' disabled' : ''}><span class="tp-append-cover-art" aria-hidden="true">${cover({...book, processing:false})}</span><span class="tp-append-cover-action"><span class="tp-append-cover-label"><span class="tp-upload-icon" aria-hidden="true">↑</span><span>继续上传材料</span></span><small class="tp-custom-upload-hint tp-upload-formats" id="tp-append-upload-hint">PDF · 图片 · Word · XMind</small></span></button></div>`;
  }
  function gradeOptions(value, empty = '无等级') {
    return [`<option value=""${!value ? ' selected' : ''}>${empty}</option>`, ...['N1','N2','N3','N4','N5'].map(level => `<option value="${level}"${value === level ? ' selected' : ''}>${level}</option>`)].join('');
  }
  function appendSection(book) {
    if (!live || !book.can_append) return '';
    const history = book.materials?.length ? `<details class="tp-material-history"><summary>已添加的材料（${book.materials.length}）</summary><ul class="tp-custom-files">${book.materials.map(file => `<li><span class="tp-material-name">${escape(file.filename)}</span><span class="tp-material-indicator">${materialIndicator(file)}</span>${file.id ? `<select data-material-level="${escape(file.id)}" aria-label="${escape(file.filename)}的等级"${busy || file.busy ? ' disabled' : ''}>${gradeOptions(file.level)}</select><button type="button" data-material-remove="${escape(file.id)}" aria-label="移除${escape(file.filename)}及其学习内容"${busy || file.busy ? ' disabled' : ''}>移除</button>` : ''}${file.input_check ? `<small class="tp-material-feedback">${escape(file.message)}</small>` : ''}</li>`).join('')}</ul></details>` : '';
    return `<input type="file" data-append-files accept=".pdf,.png,.jpg,.jpeg,.webp,.bmp,.docx,.xmind" multiple hidden>${history}${appending === book.id && appendFiles.length ? `<details class="tp-append-panel tp-pending-materials"${pendingExpanded ? ' open' : ''}><summary>待解析的语法（${appendFiles.length}）</summary><ul class="tp-custom-files tp-pending-files">${appendFiles.map((file,index)=>`<li><span>${escape(file.name)}</span><select data-append-file-level="${index}" aria-label="${escape(file.name)}的等级"${busy ? ' disabled' : ''}>${gradeOptions(appendLevels[index])}</select><button type="button" data-append-remove="${index}"${busy ? ' disabled' : ''}>移除</button></li>`).join('')}</ul></details>` : ''}`;
  }
  function materialIndicator(file) {
    if (file.busy || file.status === 'processing') return '<span class="tp-material-spinner" data-material-state="processing" role="status" aria-label="材料正在解析" title="材料正在解析"></span>';
    if (file.status === 'failed') return `<span class="tp-material-warning" data-material-state="failed" role="img" aria-label="${escape(file.message || '材料处理有问题')}" title="${escape(file.message || '材料处理有问题')}"><svg viewBox="0 0 20 18" aria-hidden="true"><path d="M8.3 1.1a2 2 0 0 1 3.4 0l8 13.8A2 2 0 0 1 18 18H2a2 2 0 0 1-1.7-3.1Z" fill="currentColor"/><path d="M10 5v6m0 2.5v.2" stroke="#fffdf6" stroke-width="1.8" stroke-linecap="round"/></svg></span>`;
    return '';
  }
  function customForm() {
    return `<form class="tp-custom-form" onsubmit="return false">
      <div class="tp-custom-cover"><button type="button" class="tp-custom-upload tp-cover" style="background-color:${draft.color}" data-custom-upload aria-label="添加学习材料" aria-describedby="tp-upload-hint"><span class="tp-upload-icon" aria-hidden="true">↑</span><strong>上传材料</strong><small class="tp-custom-upload-hint tp-upload-formats" id="tp-upload-hint">PDF · 图片 · Word · XMind</small></button></div>
      <div class="tp-custom-colors" role="group" aria-label="教材封面颜色">${colors.map(([color, label]) => `<button type="button" data-custom-color="${color}" style="--swatch:${color}" aria-label="${label}" aria-pressed="${draft.color === color}"></button>`).join('')}</div>
      <input type="file" data-custom-files accept=".pdf,.png,.jpg,.jpeg,.webp,.bmp,.docx,.xmind" multiple hidden>
      <label>教材名称 <span>必填</span><input data-custom-name required maxlength="60" placeholder="给你的教材起个名字" value="${escape(draft.name)}"></label>
      <label>教材简介 <span>选填</span><textarea data-custom-description rows="2" maxlength="500" placeholder="写下学习目标或材料内容">${escape(draft.description)}</textarea></label>
      ${draft.files.length ? `<details class="tp-custom-materials tp-pending-materials"${pendingExpanded ? ' open' : ''}><summary>待解析的语法（${draft.files.length}）</summary><ul class="tp-custom-files tp-pending-files">${draft.files.map((file, index) => `<li><span>${escape(file.name)}</span><select data-custom-file-level="${index}" aria-label="${escape(file.name)}的等级"${busy ? ' disabled' : ''}>${gradeOptions(draft.file_levels[index])}</select><button type="button" data-custom-remove="${index}" aria-label="移除${escape(file.name)}">移除</button></li>`).join('')}</ul></details>` : ''}</form>`;
  }
  function admin() { return `<section class="tp-admin"><p class="tp-eyebrow">Local Studio · 后台页面预览</p><nav>${['知识卡片', '接续练习', '音频管理'].map(p => `<button data-admin-page="${p}">${p}</button>`).join('')}</nav><div class="tp-admin-heading"><h1 class="tp-admin-title">知识卡片</h1><label>教材筛选<select data-admin-filter><option value="all">全部教材</option>${books.map(b => `<option>${b.title}</option>`).join('')}</select></label></div><div class="tp-admin-items">${books.map(b => `<article data-admin-book="${b.title}"><strong>${b.title}</strong><small>${b.total} 个语法 · 示例内容</small></article>`).join('')}</div><section class="tp-admin-editor"><h2>教材上传 · 基本信息</h2><label>选择教材<select data-admin-edit-book>${books.map((b, i) => `<option value="${i}">${b.title}</option>`).join('')}</select></label><label>教材简介<textarea data-admin-description rows="5">${books[0].description.replaceAll('&', '&amp;').replaceAll('<', '&lt;')}</textarea></label><p>简介将显示在学习端的教材封面下方。</p><button class="tp-primary" data-admin-save>保存简介（预览）</button></section></section>`; }
  paint(); centerWheel(); schedulePoll();
  return { dispose };
}

export function mountTextbooks(root, options) {
  if (!options?.live?.api || !options.live.catalog) throw new TypeError('Live textbooks require a catalog and API');
  return mountTextbookPreview(root, options);
}
