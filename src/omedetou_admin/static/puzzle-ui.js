import { api } from './api.js?v=2026-10-08-puzzle-actions';

const escapeHtml = value => String(value ?? '').replace(/[&<>"']/g, char => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[char]));
const latestVersion = puzzle => puzzle.versions.at(-1) ?? null;
const localMonth = () => new Intl.DateTimeFormat('en-CA', {timeZone:'Asia/Shanghai', year:'numeric', month:'2-digit'}).format(new Date()).slice(0, 7);

function imageCell(asset, puzzle, editable) {
  const version = puzzle ? latestVersion(puzzle) : null;
  const preview = version?.thumbnail_url || asset?.preview_url || '';
  const name = asset?.original_filename || '历史拼图素材';
  const replace = puzzle && editable ? `<div class="puzzle-replace-picker"><input id="replace-${puzzle.id}" form="edit-${puzzle.id}" name="file" type="file" accept="image/png,image/jpeg,image/webp"><label for="replace-${puzzle.id}">替换图片</label></div>` : '';
  return `<td class="puzzle-image-cell"><img src="${escapeHtml(preview)}" alt="${escapeHtml(name)}"><small>${escapeHtml(name)}</small>${replace}</td>`;
}

function unconfiguredRow(asset) {
  return `<tr>${imageCell(asset, null, false)}<td><input form="configure-${asset.id}" name="name" required placeholder="拼图名称"></td><td><input form="configure-${asset.id}" name="year_month" type="month" required></td><td><span class="puzzle-state">未生成</span></td><td class="puzzle-row-actions"><form id="configure-${asset.id}" data-configure-asset="${asset.id}"><button class="primary" type="submit">生成 5 × 5 拼图</button><p role="status"></p></form><button class="danger" data-delete-asset="${asset.id}">删除</button></td></tr>`;
}

function configuredRow(asset, puzzle, rewards, month) {
  const version = latestVersion(puzzle);
  const historical = puzzle.year_month < month;
  const current = puzzle.year_month === month;
  const editable = !historical;
  const formId = `edit-${puzzle.id}`;
  const name = editable ? `<input form="${formId}" name="name" required value="${escapeHtml(puzzle.name)}">` : escapeHtml(puzzle.name);
  const effectiveMonth = editable ? `<input form="${formId}" name="year_month" type="month" required value="${escapeHtml(puzzle.year_month)}" ${current?'disabled':''}>${current?`<input form="${formId}" type="hidden" name="year_month" value="${escapeHtml(puzzle.year_month)}">`:''}` : escapeHtml(puzzle.year_month);
  const publish = version && version.status !== 'published' && version.piece_count === 25 ? `<button class="primary" data-publish-puzzle="${version.id}">发布</button>` : '';
  const unpublish = !current && version?.status === 'published' ? `<button data-unpublish-puzzle="${puzzle.id}">取消发布</button>` : '';
  const controls = historical ? '<span class="puzzle-lock">历史月份已锁定</span>' : `<form id="${formId}" data-edit-puzzle="${puzzle.id}"><button type="submit">保存</button><p role="status"></p></form>${publish}${unpublish}${!current?`<button class="danger" data-delete-puzzle="${puzzle.id}">删除</button>`:''}`;
  return `<tr class="${historical?'is-locked':''}">${imageCell(asset, puzzle, editable)}<td>${name}</td><td>${effectiveMonth}</td><td><span class="puzzle-state">${version?.status==='published'?'已发布':'未发布'}</span><small>${version?.piece_count ?? 0}/25 块</small></td><td class="puzzle-row-actions">${controls}</td></tr>`;
}

export function puzzleWorkspaceMarkup(data, rewardData, assetData, month = localMonth()) {
  const configuredByAsset = new Map();
  data.items.forEach(puzzle => { const assetId = latestVersion(puzzle)?.asset_id; if (assetId) configuredByAsset.set(assetId, puzzle); });
  const rows = assetData.items.map(asset => configuredByAsset.has(asset.id) ? configuredRow(asset, configuredByAsset.get(asset.id), rewardData.items, month) : unconfiguredRow(asset));
  const linkedPuzzleIds = new Set(configuredByAsset.values().map(puzzle => puzzle.id));
  data.items.filter(puzzle => !linkedPuzzleIds.has(puzzle.id)).forEach(puzzle => rows.push(configuredRow(null, puzzle, rewardData.items, month)));
  const table = rows.length ? `<div class="puzzle-table-wrap"><table class="puzzle-table"><thead><tr><th>图片</th><th>名称</th><th>生效月份</th><th>是否发布</th><th>操作</th></tr></thead><tbody>${rows.join('')}</tbody></table></div>` : '<div class="empty">还没有图片素材，请先上传。</div>';
  return `<header><p class="eyebrow">月度学习奖励</p><h1>拼图</h1></header><section class="puzzle-upload-section"><form id="puzzle-upload-form" class="puzzle-upload-form"><div><h2>上传图片素材</h2><p>这里只保存到素材库，不会创建月份配置。</p></div><input name="file" type="file" accept="image/png,image/jpeg,image/webp" required><button class="primary" type="submit">上传素材</button><p id="puzzle-message" role="status"></p></form></section>${table}`;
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
  const [data,assets]=await Promise.all([api('/api/puzzles'),api('/api/puzzle-assets')]);
  root.innerHTML=puzzleWorkspaceMarkup(data,{items:[]},assets);
  root.querySelector('#puzzle-upload-form').addEventListener('submit',async event=>{event.preventDefault();const form=event.currentTarget;const message=root.querySelector('#puzzle-message');try{await api('/api/puzzle-assets',{method:'POST',body:new FormData(form)});await renderPuzzleManagement(root);}catch(error){message.textContent=`上传失败：${error.message}`;}});
  root.querySelectorAll('[data-configure-asset]').forEach(form=>form.addEventListener('submit',async event=>{event.preventDefault();const asset=assets.items.find(item=>item.id===Number(form.dataset.configureAsset));const values=new FormData(form);const message=form.querySelector('[role=status]');try{await api('/api/puzzles/configure',{method:'POST',body:JSON.stringify({asset_id:asset.id,name:values.get('name'),year_month:values.get('year_month'),...centeredCrop(asset)})});await renderPuzzleManagement(root);}catch(error){message.textContent=`生成失败：${error.message}`;}}));
  root.querySelectorAll('[data-edit-puzzle]').forEach(form=>form.addEventListener('submit',async event=>{event.preventDefault();const values=new FormData(form);const message=form.querySelector('[role=status]');try{await api(`/api/puzzles/${form.dataset.editPuzzle}`,{method:'PATCH',body:JSON.stringify({name:values.get('name'),year_month:values.get('year_month')})});const file=values.get('file');if(file?.size){const upload=new FormData();upload.append('file',file);await api(`/api/puzzles/${form.dataset.editPuzzle}/replace`,{method:'POST',body:upload});}await renderPuzzleManagement(root);}catch(error){message.textContent=`保存失败：${error.message}`;}}));
  root.querySelectorAll('[data-publish-puzzle]').forEach(button=>button.addEventListener('click',async()=>{await api(`/api/puzzles/versions/${button.dataset.publishPuzzle}/publish`,{method:'POST'});await renderPuzzleManagement(root);}));
  root.querySelectorAll('[data-unpublish-puzzle]').forEach(button=>button.addEventListener('click',async()=>{await api(`/api/puzzles/${button.dataset.unpublishPuzzle}/deactivate`,{method:'POST'});await renderPuzzleManagement(root);}));
  root.querySelectorAll('[data-delete-asset]').forEach(button=>button.addEventListener('click',()=>inlineDelete(button,`/api/puzzle-assets/${button.dataset.deleteAsset}`,root)));
  root.querySelectorAll('[data-delete-puzzle]').forEach(button=>button.addEventListener('click',()=>inlineDelete(button,`/api/puzzles/${button.dataset.deletePuzzle}`,root)));
}
