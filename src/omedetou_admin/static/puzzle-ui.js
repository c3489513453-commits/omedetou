import { api } from './api.js?v=20261111-card-three-columns';

const escapeHtml = value => String(value ?? '').replace(/[&<>"']/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
const latestVersion = puzzle => puzzle.versions.at(-1) ?? null;
const localMonth = () => new Intl.DateTimeFormat('en-CA', {timeZone:'Asia/Shanghai', year:'numeric', month:'2-digit'}).format(new Date()).slice(0, 7);
const views = new WeakMap();
const rowData = (asset, puzzle, month) => `data-puzzle-row data-search="${escapeHtml(`${puzzle?.name || ''} ${asset?.original_filename || ''}`)}" data-month="${escapeHtml(puzzle?.year_month || '')}" data-state="${!puzzle ? 'unconfigured' : puzzle.year_month < month ? 'historical' : latestVersion(puzzle)?.status === 'published' ? 'published' : 'draft'}"`;

function imageCell(asset, puzzle, editable) {
  const version = puzzle ? latestVersion(puzzle) : null;
  const preview = version?.thumbnail_url || asset?.preview_url || '';
  const name = asset?.original_filename || '历史拼图素材';
  const replace = puzzle && editable ? `<div class="puzzle-replace-picker"><input id="replace-${puzzle.id}" form="edit-${puzzle.id}" name="file" type="file" accept="image/png,image/jpeg,image/webp"><label for="replace-${puzzle.id}">替换图片</label></div>` : '';
  return `<td class="puzzle-image-cell"><img src="${escapeHtml(preview)}" alt="${escapeHtml(name)}"><small>${escapeHtml(name)}</small>${replace}</td>`;
}

function unconfiguredRow(asset) {
  return `<tr ${rowData(asset, null)}>${imageCell(asset, null, false)}<td><input form="configure-${asset.id}" name="name" required placeholder="拼图名称" aria-label="拼图名称"></td><td><input form="configure-${asset.id}" name="year_month" type="month" required aria-label="生效月份"></td><td><span class="puzzle-state">未生成</span></td><td class="puzzle-row-actions"><form id="configure-${asset.id}" data-configure-asset="${asset.id}"><button class="primary" type="submit">生成 5 × 5 拼图</button><p role="status"></p></form><button class="danger" data-delete-asset="${asset.id}">删除</button></td></tr>`;
}

function configuredRow(asset, puzzle, rewards, month) {
  const version = latestVersion(puzzle);
  const historical = puzzle.year_month < month;
  const current = puzzle.year_month === month;
  const editable = !historical;
  const formId = `edit-${puzzle.id}`;
  const name = editable ? `<input form="${formId}" name="name" required aria-label="拼图名称" value="${escapeHtml(puzzle.name)}">` : escapeHtml(puzzle.name);
  const effectiveMonth = editable ? `<input form="${formId}" name="year_month" type="month" required aria-label="生效月份" value="${escapeHtml(puzzle.year_month)}" ${current?'disabled':''}>${current?`<input form="${formId}" type="hidden" name="year_month" value="${escapeHtml(puzzle.year_month)}">`:''}` : escapeHtml(puzzle.year_month);
  const publish = version && version.status !== 'published' && version.piece_count === 25 ? `<button class="primary" data-publish-puzzle="${version.id}">发布</button>` : '';
  const unpublish = !current && version?.status === 'published' ? `<button data-unpublish-puzzle="${puzzle.id}">取消发布</button>` : '';
  const controls = historical ? '<span class="puzzle-lock">历史月份已锁定</span>' : `<form id="${formId}" data-edit-puzzle="${puzzle.id}"><button type="submit">保存</button><p role="status"></p></form>${publish}${unpublish}${!current?`<button class="danger" data-delete-puzzle="${puzzle.id}">删除</button>`:''}`;
  return `<tr class="${historical?'is-locked':''}" ${rowData(asset, puzzle, month)}>${imageCell(asset, puzzle, editable)}<td>${name}</td><td>${effectiveMonth}${current?'<small>当前月份</small>':''}</td><td><span class="puzzle-state ${version?.status==='published'?'is-published':''}">${version?.status==='published'?'已发布':'未发布'}</span><small>${version?.piece_count ?? 0}/25 块</small></td><td class="puzzle-row-actions">${controls}</td></tr>`;
}

export function puzzleWorkspaceMarkup(data, rewardData, assetData, month = localMonth()) {
  const configuredByAsset = new Map();
  data.items.forEach(puzzle => { const assetId = latestVersion(puzzle)?.asset_id; if (assetId) configuredByAsset.set(assetId, puzzle); });
  const rows = assetData.items.map(asset => configuredByAsset.has(asset.id) ? configuredRow(asset, configuredByAsset.get(asset.id), rewardData.items, month) : unconfiguredRow(asset));
  const linkedPuzzleIds = new Set(Array.from(configuredByAsset.values(), puzzle => puzzle.id));
  data.items.filter(puzzle => !linkedPuzzleIds.has(puzzle.id)).forEach(puzzle => rows.push(configuredRow(null, puzzle, rewardData.items, month)));
  const table = rows.length ? `<div class="puzzle-table-wrap"><table class="puzzle-table"><thead><tr><th>图片</th><th>名称</th><th>生效月份</th><th>是否发布</th><th>操作</th></tr></thead><tbody>${rows.join('')}<tr data-puzzle-empty hidden><td colspan="5">暂无符合条件的素材。</td></tr></tbody></table></div>` : '<div class="empty">还没有图片素材，请先上传。</div>';
  return `<header class="management-heading"><div><p class="eyebrow">月度学习奖励</p><h1>拼图</h1></div><span class="management-tag">5 × 5 月度拼图</span></header><section class="puzzle-upload-section"><form id="puzzle-upload-form" class="puzzle-upload-form"><div><h2>上传图片素材</h2><p>这里只保存到素材库，不会创建月份配置。</p></div><input name="file" type="file" aria-label="选择拼图图片" accept="image/png,image/jpeg,image/webp" required><button class="primary" type="submit">上传素材</button><p id="puzzle-message" role="status"></p></form></section><section class="management-list puzzle-workspace"><div class="management-list-title"><h2>素材与月份</h2><span data-puzzle-count>共 ${rows.length} 项</span></div><form class="management-filters" data-puzzle-filters><label class="management-search">搜索<input data-puzzle-search placeholder="拼图名称或文件名" type="search"></label><label>状态<select data-puzzle-status><option value="">全部状态</option><option value="unconfigured">未生成</option><option value="draft">未发布</option><option value="published">已发布</option><option value="historical">历史月份</option></select></label><label>生效月份<input type="month" data-puzzle-month></label><button type="reset">清除</button></form>${table}<nav class="admin-pagination" aria-label="拼图分页"><button data-puzzle-prev>上一页</button><span data-puzzle-page></span><button data-puzzle-next>下一页</button></nav></section>`;
}

export function bindPuzzleFilters(root) {
  const rows = Array.from(root.querySelectorAll('[data-puzzle-row]'));
  const search = root.querySelector('[data-puzzle-search]');
  const status = root.querySelector('[data-puzzle-status]');
  const month = root.querySelector('[data-puzzle-month]');
  let page = 1;
  const update = () => {
    const term = search.value.trim().toLocaleLowerCase();
    const matching = rows.filter(row => {
      const text = `${row.dataset.search} ${row.querySelector('input[name=name]')?.value || ''}`.toLocaleLowerCase();
      // Published/draft filters include historical rows; the lock is independent.
      const state = status.value === 'historical' || status.value === 'unconfigured'
        ? row.dataset.state === status.value
        : !status.value || row.querySelector('.puzzle-state')?.textContent === (status.value === 'published' ? '已发布' : '未发布');
      return (!term || text.includes(term)) && state && (!month.value || row.dataset.month === month.value);
    });
    const pages = Math.max(1, Math.ceil(matching.length / 10));
    page = Math.min(page, pages);
    const visible = new Set(matching.slice((page-1)*10, page*10));
    rows.forEach(row => { row.hidden = !visible.has(row); });
    root.querySelector('[data-puzzle-empty]')?.toggleAttribute('hidden', matching.length > 0);
    root.querySelector('[data-puzzle-count]').textContent = `共 ${matching.length} 项`;
    root.querySelector('[data-puzzle-page]').textContent = `第 ${page} / ${pages} 页`;
    root.querySelector('[data-puzzle-prev]').disabled = page <= 1;
    root.querySelector('[data-puzzle-next]').disabled = page >= pages;
  };
  root.querySelector('[data-puzzle-filters]').addEventListener('submit', event => event.preventDefault());
  root.querySelector('[data-puzzle-filters]').addEventListener('reset', () => {
    search.value = status.value = month.value = ''; page = 1; update();
  });
  search.addEventListener('input', () => { page = 1; update(); });
  [status, month].forEach(input => input.addEventListener('change', () => { page = 1; update(); }));
  root.querySelector('[data-puzzle-prev]').addEventListener('click', () => { if(page>1) { page--; update(); } });
  root.querySelector('[data-puzzle-next]').addEventListener('click', () => { if(!root.querySelector('[data-puzzle-next]').disabled) { page++; update(); } });
  update();
}

function centeredCrop(asset) { const size=Math.min(asset.width,asset.height); return {x:Math.floor((asset.width-size)/2),y:Math.floor((asset.height-size)/2),size}; }
async function inlineDelete(button, path, root) {
  if (button.dataset.confirmDelete !== 'true') {
    button.dataset.confirmDelete = 'true';
    button.textContent = '确认删除';
    return;
  }
  try { await api(path,{method:'DELETE'}); await renderPuzzleManagement(root); }
  catch (error) { button.textContent = `删除失败：${error.message}`; }
}

export async function renderPuzzleManagement(root) {
  if(globalThis.location && !location.hash.startsWith('#/puzzles')) return;
  const token = {}; views.set(root, token);
  const hash = globalThis.location?.hash;
  const [data,assets]=await Promise.all([api('/api/puzzles'),api('/api/puzzle-assets')]);
  if(views.get(root)!==token || globalThis.location?.hash!==hash) return;
  root.innerHTML=puzzleWorkspaceMarkup(data,{items:[]},assets);
  bindPuzzleFilters(root);
  root.querySelector('#puzzle-upload-form').addEventListener('submit',async event=>{event.preventDefault();const form=event.currentTarget;const message=root.querySelector('#puzzle-message');try{await api('/api/puzzle-assets',{method:'POST',body:new FormData(form)});await renderPuzzleManagement(root);}catch(error){message.textContent=`上传失败：${error.message}`;}});
  root.querySelectorAll('[data-configure-asset]').forEach(form=>form.addEventListener('submit',async event=>{event.preventDefault();const asset=assets.items.find(item=>item.id===Number(form.dataset.configureAsset));const values=new FormData(form);const message=form.querySelector('[role=status]');try{await api('/api/puzzles/configure',{method:'POST',body:JSON.stringify({asset_id:asset.id,name:values.get('name'),year_month:values.get('year_month'),...centeredCrop(asset)})});await renderPuzzleManagement(root);}catch(error){message.textContent=`生成失败：${error.message}`;}}));
  root.querySelectorAll('[data-edit-puzzle]').forEach(form=>form.addEventListener('submit',async event=>{event.preventDefault();const values=new FormData(form);const message=form.querySelector('[role=status]');try{await api(`/api/puzzles/${form.dataset.editPuzzle}`,{method:'PATCH',body:JSON.stringify({name:values.get('name'),year_month:values.get('year_month')})});const file=values.get('file');if(file?.size){const upload=new FormData();upload.append('file',file);await api(`/api/puzzles/${form.dataset.editPuzzle}/replace`,{method:'POST',body:upload});}await renderPuzzleManagement(root);}catch(error){message.textContent=`保存失败：${error.message}`;}}));
  const publishAction = async (button, path) => {
    if(button.disabled) return;
    button.disabled = true;
    const message = button.closest('tr').querySelector('[role=status]');
    try { await api(path,{method:'POST'}); await renderPuzzleManagement(root); }
    catch(error) { if(button.isConnected && message) message.textContent = `操作失败：${error.message}`; }
    finally { if(button.isConnected) button.disabled = false; }
  };
  root.querySelectorAll('[data-publish-puzzle]').forEach(button=>button.addEventListener('click',()=>publishAction(button,`/api/puzzles/versions/${button.dataset.publishPuzzle}/publish`)));
  root.querySelectorAll('[data-unpublish-puzzle]').forEach(button=>button.addEventListener('click',()=>publishAction(button,`/api/puzzles/${button.dataset.unpublishPuzzle}/deactivate`)));
  root.querySelectorAll('[data-delete-asset]').forEach(button=>button.addEventListener('click',()=>inlineDelete(button,`/api/puzzle-assets/${button.dataset.deleteAsset}`,root)));
  root.querySelectorAll('[data-delete-puzzle]').forEach(button=>button.addEventListener('click',()=>inlineDelete(button,`/api/puzzles/${button.dataset.deletePuzzle}`,root)));
}
