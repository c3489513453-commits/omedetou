import { renderCardJsonPreview, bindCardJsonPreview } from './card-json-preview.js?v=20261111-card-three-columns';
import { bindUsageCardTabs } from './usage-card-tabs.js?v=20261111-card-three-columns';
import { paginateContentItems, bindContentSelection, captureAudioWorkspace, restoreAudioWorkspace } from './content-workspace.js?v=20261111-card-three-columns';
import { buildConnectionGroups } from './connection-groups.js?v=20261111-card-three-columns';
import { updateAdminNavigation } from './navigation.js?v=20261111-card-three-columns';
import { mountProcessingRecords } from './processing-records.js?v=20261111-card-three-columns';
import { bindDifySetup } from './dify-setup.js?v=20261111-card-three-columns';
import { bindTextbookFilter } from './textbook-filter.js?v=20261111-card-three-columns';
import { mountTextbookManagement } from './textbook-ui.js?v=20261111-card-three-columns';
import { safeWorkflowReturn, prepareGrammarCard, operateGrammarCard } from './grammar-workflow-ui.js?v=20261111-card-three-columns';
import { api } from './api.js?v=20261111-card-three-columns';
import { LIST_FILTERS, STATUS_META, cardDeletionNavigation, highlightSurfaceForRange, locateHighlightSurface, parseHighlightRows, renderCompleteCardFields, renderDifyIntegration, renderHighlightDraftPreview, renderHighlightRow, renderProcessingForm, renderProcessingConnections, renderProcessingJobs, renderSourceEditor, renderSourceManagement, renderSplitDraftSaveResult, renderUsageEditorCards, statusBadge } from './components.js?v=20261111-card-three-columns';
import { renderAudioManagement } from './audio-ui.js?v=20261111-card-three-columns';
import { renderPuzzleManagement } from './puzzle-ui.js?v=20261111-card-three-columns';
import { renderUserManagement, renderDevMailManagement } from './users-ui.js?v=20261111-card-three-columns';

const root = document.querySelector('#content');
const escapeHtml = value => String(value ?? '').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const sourceLabel = type => ({ordinary_pdf:'普通 PDF', scanned_pdf:'扫描 PDF', xmind:'XMind'}[type] || type);
let searchTimer;
let processingRecordsView;
let audioTimer;
let audioRenderGeneration=0;
let audioActiveJobId = null;
const CONNECTION_FILTERS = [
  {value:'candidates',label:'候选库'},
  {value:'generating',label:'生成中'},
  {value:'failed',label:'生成失败'},
  {value:'review',label:'待审核'},
  {value:'publish',label:'待发布'},
  {value:'published',label:'已发布'},
];

function setCardParams(changes) {
  const params = new URLSearchParams(location.hash.split('?')[1] || '');
  Object.entries(changes).forEach(([key, value]) => value ? params.set(key, value) : params.delete(key));
  if (!('page' in changes)) params.set('page', '1');
  location.hash = `/cards?${params}`;
}

async function dashboard() {
  const data = await api('/api/dashboard');
  const shown = LIST_FILTERS.statuses.filter(item => item.value);
  root.innerHTML = `<header><p class="eyebrow">本地知识库</p><h1>内容总览</h1><p>审核后的卡片先进入待发布仓库，再决定何时发布。</p></header><section class="metrics">${shown.map(item => { const meta=STATUS_META[item.value]; return `<a href="#/cards?status=${item.value}" class="metric"><span>${meta.icon} ${item.label}</span><strong>${data.statuses[item.value] || 0}</strong></a>`; }).join('')}</section>`;
}

function issuePreview(issues) {
  if (!issues?.length) return '';
  return `<div class="issue-preview"><strong>${issues.every(issue=>issue.blocking===false)?'参考提示（不影响审核）：':'可能的问题：'}</strong>${issues.slice(0, 2).map(issue => `<span>${issue.blocking===false?'参考提示（不影响审核）：':''}${escapeHtml(issue.message)}</span>`).join('')}${issues.length > 2 ? `<span>另有 ${issues.length - 2} 项</span>` : ''}</div>`;
}

async function cards() {
  const loadedHash=location.hash;if(loadedHash.split('?')[0]!=='#/cards')return;
  const params = new URLSearchParams(location.hash.split('?')[1] || '');
  const workflowReturn = safeWorkflowReturn(params.get('return_to'));
  const query = new URLSearchParams({page: params.get('page') || '1', page_size: '20'});
  if (params.get('status')) query.set('workflow_status', params.get('status'));
  if (params.get('source')) query.set('document_type', params.get('source'));
  if (params.get('level')) query.set('level', params.get('level'));
  if (params.get('q')) query.set('q', params.get('q'));
  if (params.get('batch')) query.set('import_batch_id', params.get('batch'));
  if (params.get('book')) query.set('book_title', params.get('book'));
  const [data, textbooks] = await Promise.all([api(`/api/cards?${query}`), api('/api/textbooks')]);
  if(location.hash!==loadedHash)return;
  const status = params.get('status') || ''; const source = params.get('source') || ''; const level = params.get('level') || ''; const q = params.get('q') || '';
  const batchNotice = sessionStorage.getItem('cardBatchNotice') || '';
  sessionStorage.removeItem('cardBatchNotice');
  const categoryMarkup = LIST_FILTERS.statuses.map(item => { const key=item.value||'all'; return `<button class="audio-category ${status===item.value?'is-active':''}" data-status="${item.value}"><span>${item.label}</span><strong>${data.status_counts?.[key]||0}</strong></button>`; }).join('');
  const statusLabel = LIST_FILTERS.statuses.find(item=>item.value===status)?.label || '全部卡片';
  const canStage = status==='published';
  const canPublish = true;
  const batchActions = `${canStage?'<button data-action="bulk-stage-cards">批量整条下架</button>':''}${canPublish?'<button class="primary" data-action="bulk-publish-cards">批量发布卡片与含义</button>':''}<button class="danger" data-action="bulk-delete-cards">批量删除</button>`;
  root.innerHTML = `<header>${workflowReturn?`<a data-return-workflow href="${escapeHtml(workflowReturn)}">← 返回教材流程</a>`:''}<p class="eyebrow">审核工作台</p><h1>知识卡片</h1><p>共 ${data.total} 张，当前第 ${data.page}/${data.pages} 页。${params.get('batch')?` 当前仅显示导入批次 ${escapeHtml(params.get('batch'))}。`:''}</p></header>
    <nav class="knowledge-categories" aria-label="知识卡片状态分类">${categoryMarkup}</nav>
    <section class="sticky-filters knowledge-filter-panel">
      <div class="toolbar knowledge-filter-bar"><input id="search" value="${escapeHtml(q)}" placeholder="输入语法名称、接续或例句，结果会自动变化"><select id="source">${LIST_FILTERS.sources.map(item => `<option value="${item.value}" ${source===item.value?'selected':''}>${item.label}</option>`).join('')}</select><select data-role="knowledge-level"><option value="">全部等级</option>${['N1','N2','N3','N4','N5'].map(value=>`<option value="${value}" ${level===value?'selected':''}>${value}</option>`).join('')}<option value="none" ${level==='none'?'selected':''}>未标等级</option></select></div>
    </section>
    ${data.items.length?`<section class="knowledge-batch-bar"><strong>${statusLabel} ${data.total} 项</strong><div><label><input type="checkbox" data-action="select-all-knowledge"> 本页全选</label>${batchActions}</div></section>`:''}
    ${batchNotice?`<p class="batch-notice" role="status">${escapeHtml(batchNotice)}</p>`:''}
    <section class="card-list">${data.items.map(item => `<article class="knowledge-row"><label class="knowledge-row-select"><input type="checkbox" data-role="select-knowledge-card" value="${item.id}"><span>选择</span></label><a class="row" data-card-id="${item.id}" href="#/cards/${item.id}?${params}"><div class="row-main"><div class="source-line"><span class="source-badge">${sourceLabel(item.document_type)}</span><small>${escapeHtml(item.source_display)}${item.level?` · ${escapeHtml(item.level)}`:''}</small></div><h2>${escapeHtml(item.grammar)}</h2>${issuePreview(item.issues)}</div>${statusBadge(item.workflow_status)}</a></article>`).join('') || '<div class="empty">没有符合条件的卡片</div>'}</section>
    <nav class="pagination" aria-label="卡片分页"><button id="prev" ${data.page<=1?'disabled':''}>← 上一页</button><span>第 ${data.page} 页 / 共 ${data.pages} 页</span><button id="next" ${data.page>=data.pages?'disabled':''}>下一页 →</button></nav>`;
  root.querySelectorAll('[data-status]').forEach(button => button.addEventListener('click', () => setCardParams({status:button.dataset.status})));
  root.querySelectorAll('[data-card-id]').forEach(link => link.addEventListener('click', () => sessionStorage.setItem('card-review-queue', JSON.stringify({ ids:data.queue, context:params.toString() }))));
  bindTextbookFilter(root, '#source', textbooks.items ?? [], params.get('book'), book => setCardParams({book}));
  root.querySelector('#source').addEventListener('change', event => setCardParams({source:event.target.value}));
  root.querySelector('[data-role="knowledge-level"]').addEventListener('change', event => setCardParams({level:event.target.value}));
  root.querySelector('#search').addEventListener('input', event => { clearTimeout(searchTimer); const value=event.target.value.trim(); searchTimer=setTimeout(() => setCardParams({q:value}), 250); });
  root.querySelector('[data-action="select-all-knowledge"]')?.addEventListener('change',event=>root.querySelectorAll('[data-role="select-knowledge-card"]').forEach(input=>{input.checked=event.currentTarget.checked;}));
  const selectedCardIds=()=>[...root.querySelectorAll('[data-role="select-knowledge-card"]:checked')].map(input=>input.value);
  const runCardBatch=async action=>{const ids=selectedCardIds();if(!ids.length)return;let success=0;const failures=[];for(const id of ids){try{if(action==='stage')await operateGrammarCard(api,await api(`/api/cards/${id}`),'unpublish_grammar',params.get('workflow_book')||'');else if(action==='publish')await api(`/api/cards/${id}/disposition`,{method:'POST',body:JSON.stringify({action:'publish',expected_version:(await api(`/api/cards/${id}`)).version_number,learning_modes:['cards','meaning']})});else await api(`/api/cards/${id}`,{method:'DELETE'});success+=1;}catch(error){failures.push(`${id}：${error.message}`);}}sessionStorage.setItem('cardBatchNotice',`批量操作完成：成功 ${success} 张，失败 ${failures.length} 张${failures.length?`。${failures.join('；')}`:''}`);await cards();};
  root.querySelector('[data-action="bulk-stage-cards"]')?.addEventListener('click',()=>runCardBatch('stage'));
  root.querySelector('[data-action="bulk-publish-cards"]')?.addEventListener('click',()=>runCardBatch('publish'));
  root.querySelector('[data-action="bulk-delete-cards"]')?.addEventListener('click',()=>{const ids=selectedCardIds();if(ids.length&&confirm(`确定删除选中的 ${ids.length} 张知识卡片吗？删除前会自动备份。`))return runCardBatch('delete');});
  root.querySelector('#prev').addEventListener('click', () => setCardParams({page:String(data.page-1)}));
  root.querySelector('#next').addEventListener('click', () => setCardParams({page:String(data.page+1)}));
  bindContentSelection(root,'cards');
}

async function cardDetail(id) {
  const loadedHash=location.hash;
  const params = new URLSearchParams(location.hash.split('?')[1] || '');
  const workflowReturn = safeWorkflowReturn(params.get('return_to'));
  const neighborQuery = new URLSearchParams();
  if (params.get('status')) neighborQuery.set('workflow_status', params.get('status'));
  if (params.get('source')) neighborQuery.set('document_type', params.get('source'));
  if (params.get('level')) neighborQuery.set('level', params.get('level'));
  if (params.get('q')) neighborQuery.set('q', params.get('q'));
  if (params.get('batch')) neighborQuery.set('import_batch_id', params.get('batch'));
  const storedQueue = JSON.parse(sessionStorage.getItem('card-review-queue') || 'null');
  const fallbackNeighbors = api(`/api/cards/${id}/neighbors?${neighborQuery}`);
  const card = await api(`/api/cards/${id}`);
  let neighbors = await fallbackNeighbors;
  if (storedQueue?.context === params.toString() && storedQueue.ids?.includes(id)) {
    const index = storedQueue.ids.indexOf(id);
    neighbors = { previous:index > 0 ? storedQueue.ids[index - 1] : null, next:index + 1 < storedQueue.ids.length ? storedQueue.ids[index + 1] : null };
  }
  if(location.hash!==loadedHash)return;
  const p = card.draft_payload; const context = params.toString();let draftDirty=false;
  root.innerHTML = `<header class="detail-header"><a data-return-workflow href="${escapeHtml(workflowReturn||`#/cards?${context}`)}">← ${workflowReturn?'返回教材流程':'返回列表'}</a><div class="neighbor-nav"><a class="neighbor ${neighbors.previous?'':'disabled'}" ${neighbors.previous?`href="#/cards/${neighbors.previous}?${context}"`:''}>← 上一张</a><a class="neighbor ${neighbors.next?'':'disabled'}" ${neighbors.next?`href="#/cards/${neighbors.next}?${context}"`:''}>下一张 →</a></div><h1>${escapeHtml(p.content.grammar)}</h1><p class="detail-reading" lang="ja">${escapeHtml(p.content.reading)}</p><div id="detail-status">${statusBadge(card.workflow_status)}</div></header><form id="editor" class="editor card-editor"><div class="detail-columns"><div class="card-json-column">${renderCardJsonPreview(p)}<details class="card-audit-disclosure"><summary>完整字段与复核信息</summary>${renderCompleteCardFields(p)}</details></div><div class="card-metadata-column">${renderSourceEditor(p.source)}</div><div class="editor-workspace">${renderUsageEditorCards(p.content.grammar, p.content.reading, p.content.variants, p.content.usages)}</div></div><footer class="card-editor-footer"><div class="actions"><button type="submit">保存草稿</button><button type="button" id="store-card">放入仓库</button><button type="button" id="publish" data-publish-whole-grammar class="primary">发布整条语法</button><button type="button" id="delete-card" class="danger">删除这张卡片</button></div><p id="message" role="status"></p></footer></form>`;
  const cardJsonPreview=bindCardJsonPreview(root,p);
  const usageTabs=bindUsageCardTabs(root.querySelector('.usage-card-switcher'));
  root.querySelectorAll('.usage-editor-card').forEach(item => { const index=Number(item.dataset.usageIndex); item.querySelector(`[name="grammar-${index}"]`).addEventListener('input',event=>{item.querySelector('.usage-card-grammar').textContent=event.currentTarget.value;}); item.querySelector(`[name="reading-${index}"]`).addEventListener('input',event=>{item.querySelector('.usage-card-reading').textContent=event.currentTarget.value;}); });
  root.querySelectorAll('[data-remove-usage]').forEach(button => button.addEventListener('click', () => { const cards=[...root.querySelectorAll('.usage-editor-card')]; if(cards.length<=1) return; if(!confirm('确定移除这个用法吗？保存草稿后才会写入数据库。')) return; draftDirty=true;button.closest('.usage-editor-card').remove(); const remaining=[...root.querySelectorAll('.usage-editor-card')]; remaining.forEach((item,index)=>{item.querySelector('.usage-card-kicker').textContent=`知识卡片 ${index+1}`; item.querySelector('[data-remove-usage]').disabled=remaining.length===1;}); usageTabs.refresh(); root.querySelector('#message').textContent='这个用法已从页面移除，请点击“保存草稿”确认修改。'; }));
  const highlightRows=item=>[...item.querySelectorAll('[data-highlight-row]')].map(row=>Object.fromEntries([...row.querySelectorAll('[data-highlight-field]')].map(field=>[field.dataset.highlightField,field.value])));
  const locateHighlightRow=(row,ja)=>{const surface=row.querySelector('[data-highlight-field="surface"]');const start=row.querySelector('[data-highlight-field="start"]');const end=row.querySelector('[data-highlight-field="end"]');const result=locateHighlightSurface(ja,surface.value,start.value);start.value=result.start;end.value=result.end;row.dataset.surfaceError=result.error;};
  const updateHighlightPreview=item=>{const index=Number(item.dataset.usageIndex);const ja=item.querySelector(`[name="usage-${index}-ja"]`).value;const inputErrors=[...item.querySelectorAll('[data-highlight-row]')].map(row=>row.dataset.surfaceError).filter(Boolean);item.querySelector('[data-highlight-preview]').innerHTML=inputErrors.length?`<div class="highlight-errors" role="alert">${inputErrors.map(error=>`<p>${escapeHtml(error)}</p>`).join('')}</div>`+renderHighlightDraftPreview(ja,highlightRows(item)):renderHighlightDraftPreview(ja,highlightRows(item));};
  root.querySelectorAll('[data-add-highlight]').forEach(button => button.addEventListener('click', () => { draftDirty=true;const item=button.closest('.usage-editor-card');const host=button.closest('.highlight-editor').querySelector('[data-highlight-rows]'); host.insertAdjacentHTML('beforeend',renderHighlightRow(Number(button.dataset.addHighlight),{},host.children.length));updateHighlightPreview(item); }));
  root.querySelector('#editor').addEventListener('input',event=>{draftDirty=true;const item=event.target.closest('.usage-editor-card');if(!item)return;const field=event.target.closest('[data-highlight-field]');const ja=item.querySelector(`[name="usage-${item.dataset.usageIndex}-ja"]`).value;if(field){const row=field.closest('[data-highlight-row]');if(field.dataset.highlightField==='surface'){locateHighlightRow(row,ja);}else if(field.dataset.highlightField==='start' && row.dataset.surfaceError){locateHighlightRow(row,ja);}else if(['start','end'].includes(field.dataset.highlightField)){const actual=highlightSurfaceForRange(ja,row.querySelector('[data-highlight-field="start"]').value,row.querySelector('[data-highlight-field="end"]').value);row.dataset.surfaceError='';if(actual!==null)row.querySelector('[data-highlight-field="surface"]').value=actual;}}else if(event.target.name===`usage-${item.dataset.usageIndex}-ja`){item.querySelectorAll('[data-highlight-row]').forEach(row=>locateHighlightRow(row,ja));}if(field||event.target.name===`usage-${item.dataset.usageIndex}-ja`)updateHighlightPreview(item);});
  root.querySelector('#editor').addEventListener('click', event => { const button=event.target.closest('[data-remove-highlight]'); if(button){draftDirty=true;const item=button.closest('.usage-editor-card');button.closest('[data-highlight-row]').remove();updateHighlightPreview(item);} });
  root.querySelector('#editor').addEventListener('change',()=>{draftDirty=true;});
  root.querySelector('#editor').addEventListener('submit', async event => { event.preventDefault(); const form=event.currentTarget; const message=root.querySelector('#message'); try { const f=new FormData(form); const cards=[...root.querySelectorAll('.usage-editor-card')].map(item=>{const index=Number(item.dataset.usageIndex); const rows=highlightRows(item); return {usage_index:index,grammar:f.get(`grammar-${index}`),reading:f.get(`reading-${index}`),variants:f.get(`variants-${index}`).split(/\r?\n/).map(v=>v.trim()).filter(Boolean),usage:{...p.content.usages[index],meaning:f.get(`usage-${index}-meaning`),connection:f.get(`usage-${index}-connection`)||null,collocations:f.get(`usage-${index}-collocations`).split(/\r?\n/).map(v=>v.trim()).filter(Boolean),example:{ja:f.get(`usage-${index}-ja`)||null,reading:f.get(`usage-${index}-reading`)||null,zh:f.get(`usage-${index}-zh`)||null,highlights:parseHighlightRows(rows)},notes:f.get(`usage-${index}-notes`)||null}};}); const source={...p.source,document_title:f.get('source-document-title'),book_title:f.get('source-book-title'),document_type:f.get('source-document-type'),level:f.get('source-level')||null,volume:f.get('source-volume')||null,lesson:f.get('source-lesson')||null,page:f.get('source-page')?Number(f.get('source-page')):null,display:f.get('source-display')}; const result=await api(`/api/cards/${id}/split-draft`,{method:'PUT',body:JSON.stringify({cards,source,expected_version:card.version_number})}); if(!form.isConnected)return; if(result.card?.draft_payload)cardJsonPreview.update(result.card.draft_payload); const outcome=renderSplitDraftSaveResult(result.created_card_ids,context);if(outcome.shouldReload){sessionStorage.setItem('cardNotice','草稿已保存。');location.reload();return;}message.innerHTML=outcome.html;if(outcome.disableSave)form.querySelector('button[type="submit"]').disabled=true;if(outcome.disableCardActions)form.querySelectorAll('[data-review-choice],#publish,#store-card').forEach(button=>{button.disabled=true;});card.version_number=result.card.version_number; } catch(error) { message.textContent=`保存失败：${error.message}`; } });
  root.querySelector('#publish').textContent='发布卡片与音频';
  let dispositionBusy=false;
  const disposeCard=async action=>{const message=root.querySelector('#message');if(dispositionBusy)return;if(draftDirty){message.textContent='有未保存的修改，请先保存草稿，再入库或发布。';return;}dispositionBusy=true;const controls=[...root.querySelectorAll('.card-editor-footer button')];controls.forEach(button=>button.disabled=true);message.textContent=action==='warehouse'?'正在放入仓库…':'正在校验所选学习类型…';try{const result=await api(`/api/cards/${id}/disposition`,{method:'POST',body:JSON.stringify({action,expected_version:card.version_number})});Object.assign(card,result.card);if(card.draft_payload)cardJsonPreview.update(card.draft_payload);root.querySelector('#detail-status').innerHTML=statusBadge(card.workflow_status);message.textContent=result.message;}catch(error){message.textContent=(action==='warehouse'?'入库未完成：':'发布未完成：')+error.message+(action==='publish'?'。请在教材管理中检查开放类型及对应环节。':'');}finally{dispositionBusy=false;controls.forEach(button=>{if(button.isConnected)button.disabled=false;});}};
  root.querySelector('#publish').addEventListener('click',()=>disposeCard('publish'));
  root.querySelector('#store-card').addEventListener('click',()=>disposeCard('warehouse'));
  root.querySelector('#delete-card').addEventListener('click', async () => { if(!confirm('确定删除这张卡片吗？删除前会自动备份。')) return; const navigation=cardDeletionNavigation(storedQueue,id,neighbors); await api(`/api/cards/${id}`,{method:'DELETE'}); if(navigation.queue) sessionStorage.setItem('card-review-queue',JSON.stringify(navigation.queue)); location.hash=navigation.destination?`/cards/${navigation.destination}?${context}`:`/cards?${context}`; });
  const cardNotice=sessionStorage.getItem('cardNotice'); if(cardNotice){root.querySelector('#message').textContent=cardNotice;sessionStorage.removeItem('cardNotice');}
}

async function processing() {
  processingRecordsView?.dispose();
  const [integration, connectionIntegration, capabilities, textbookOptions] = await Promise.all([ api('/api/integrations/dify'), api('/api/integrations/connection-dify'), api('/api/processing-capabilities').catch(()=>({auto_complete:false})),api('/api/textbook-options')]);
  const targetBooks=textbookOptions.items;
  const requestedTarget=new URLSearchParams(location.hash.split('?')[1]||'').get('target_book_id');
  const initialTarget=requestedTarget?{book_mode:'existing',textbook_id:requestedTarget}:{};
  if (!location.hash.startsWith('#/processing')) return;
  root.innerHTML = `<div class="processing-workspace"><header class="processing-page-header"><div><p class="eyebrow">自动处理链路</p><h1>资料解析</h1><p>上传材料、新建或补充教材，在同一处跟进处理记录。</p></div>${renderProcessingConnections(integration,connectionIntegration)}</header><section class="processing-layout"><div class="processing-upload-panel"><header class="processing-upload-heading"><h2>新建处理任务</h2><p>上传一次材料，选择解析或一键生成。</p></header><div id="processing-form-host">${renderProcessingForm('ordinary_pdf',targetBooks,initialTarget)}</div></div><div data-processing-records></div></section></div>`;
  bindDifySetup(root.querySelector('#dify-form'), api, '/api/integrations/dify');
  bindDifySetup(root.querySelector('#connection-dify-form'), api, '/api/integrations/connection-dify');
  const connectionsPanel=root.querySelector('.processing-connections');
  root.querySelector('[data-close-connections]').onclick=()=>{connectionsPanel.open=false;connectionsPanel.querySelector('summary').focus();};
  connectionsPanel.addEventListener('keydown',event=>{if(event.key==='Escape'){connectionsPanel.open=false;connectionsPanel.querySelector('summary').focus();}});
  const attachForm = () => {
    const form = root.querySelector('#processing-form');
    form.addEventListener('invalid',event=>{const section=event.target.closest('details');if(section)section.open=true;},true);
    const disableSubmit = disabled => form.querySelectorAll('button[type="submit"]').forEach(button => { button.disabled = disabled || (button.dataset.fullWorkflow === 'true' && !capabilities.auto_complete); });
    disableSubmit(false);
    if (!capabilities.auto_complete) form.querySelector('[data-full-workflow]').title = '后台尚未升级，请更新数据库并重启后台后使用一键流程';
    const mode=form.elements.book_mode, picker=form.elements.textbook_id, newTitle=form.elements.book_title;
    const syncTarget=()=>{
      const existing=mode.value==='existing';
      form.querySelector('[data-existing-textbook]').hidden=!existing;form.querySelector('[data-new-textbook]').hidden=existing;
      picker.disabled=!existing;picker.required=existing;newTitle.disabled=existing;newTitle.required=!existing;
      const book=existing?targetBooks.find(b=>b.id===picker.value):null;
      form.querySelector('[data-textbook-target-hint]').textContent=book?`补充到「${book.title}」${book.custom?'（用户：'+(book.owner_email||book.owner_user_id)+'，仅本人可见）':''}，原有内容和学习进度保留。`:'';
      form.querySelector('.textbook-levels').hidden=!!book?.custom;
      form.querySelectorAll('[name="coverage_levels"]').forEach(input=>{input.disabled=!!book?.custom;});
    };
    mode.onchange=syncTarget;picker.onchange=syncTarget;syncTarget();
    form.elements.textbook_search.addEventListener('input',event=>{
      const query=event.target.value.trim().toLocaleLowerCase(),selected=picker.value;
      const filtered=targetBooks.filter(book=>[book.title,book.owner_email,book.owner_user_id].join(' ').toLocaleLowerCase().includes(query));
      picker.innerHTML='<option value="">请选择教材</option>'+filtered.map(book=>`<option value="${escapeHtml(book.id)}">${escapeHtml(book.title)} · ${book.custom?'用户教材：'+escapeHtml(book.owner_email||book.owner_user_id):'公共教材'}</option>`).join('');
      picker.value=filtered.some(book=>book.id===selected)?selected:'';syncTarget();
    });
    newTitle.addEventListener('input',()=>{delete form.dataset.createdBookId;delete form.dataset.createdBookTitle;});
    form.elements.document_type.addEventListener('change',event=>{
      const state={...Object.fromEntries(new FormData(form)),book_title:newTitle.value,textbook_id:picker.value},coverage=[...form.querySelectorAll('[name="coverage_levels"]:checked')].map(input=>input.value);
      const cached={id:form.dataset.createdBookId,title:form.dataset.createdBookTitle};
      root.querySelector('#processing-form-host').innerHTML=renderProcessingForm(event.target.value,targetBooks,state);
      const next=root.querySelector('#processing-form');
      if(cached.id){next.dataset.createdBookId=cached.id;next.dataset.createdBookTitle=cached.title;}
      next.querySelectorAll('[name="coverage_levels"]').forEach(input=>{input.checked=coverage.includes(input.value);});attachForm();
    });
    form.querySelector('[name="source_file"]').addEventListener('change', async event => {
      const title=form.querySelector('[name="document_title"]'); const file=event.target.files[0];
      if(!title.value&&file) title.value=file.name.replace(/\.[^.]+$/,'');
      if(form.querySelector('[name="document_type"]').value!=='xmind'||!file) return;
      const host=form.querySelector('#xmind-lessons'); const button=form.querySelector('button[type="submit"]');
      delete form.dataset.sourceId;
      disableSubmit(true); host.innerHTML='<legend>选择要处理的课程</legend><p>正在本地读取课次…</p>';
      try {
        const sourceBody=new FormData(); sourceBody.append('file',file); sourceBody.append('document_type','xmind');
        const source=await api('/api/sources',{method:'POST',body:sourceBody});
        const lessons=await api(`/api/sources/${source.id}/xmind-lessons`); form.dataset.sourceId=source.id;
        if(!lessons.items.length){host.innerHTML='<legend>选择要处理的课程</legend><p>未识别到清晰的“第…课”节点，请检查 XMind 层级。</p>';return;}
        host.innerHTML=`<legend>选择要处理的课程</legend><div><button type="button" id="select-all-lessons">全选有内容课程</button> 共 ${lessons.items.length} 课</div>${lessons.items.map((lesson,index)=>`<label><input type="checkbox" name="xmind_lesson" value="${index}" data-path="${escapeHtml(JSON.stringify(lesson.path))}" data-title="${escapeHtml(lesson.title)}" ${lesson.topic_count===0?'disabled':''}>${escapeHtml(lesson.title)}（${lesson.topic_count} 个语法主题）</label>`).join('')}`;
        host.querySelector('#select-all-lessons').addEventListener('click',()=>{host.querySelectorAll('[name="xmind_lesson"]:not(:disabled)').forEach(item=>{item.checked=true;});disableSubmit(!host.querySelector('[name="xmind_lesson"]:checked')); });
        host.addEventListener('change',()=>{disableSubmit(!host.querySelector('[name="xmind_lesson"]:checked')); });
      } catch(error) { host.innerHTML=`<legend>选择要处理的课程</legend><p>课次读取失败：${escapeHtml(error.message)}</p>`; }
    });
    form.addEventListener('submit', async event => {
      event.preventDefault(); const full = event.submitter?.dataset.fullWorkflow === 'true'; if (full && !capabilities.auto_complete) return; const message=form.querySelector('#processing-message'); const button=form.querySelector('button[type="submit"]');
      const values=new FormData(form),controls=[...form.querySelectorAll('input,select,textarea')].map(input=>[input,input.disabled]);
      controls.forEach(([input])=>input.disabled=true);disableSubmit(true); message.textContent='正在上传并创建任务…';
      try {
        const type=values.get('document_type'); let sourceId=form.dataset.sourceId;
        let textbookId=values.get('textbook_id');
        if(values.get('book_mode')==='existing'&&!targetBooks.some(book=>book.id===textbookId))throw new Error('请选择要补充的教材');
        const lessons=type==='xmind'?[...form.querySelectorAll('[name="xmind_lesson"]:checked')]:[];
        if(type==='xmind'&&!lessons.length)throw new Error('请至少选择一课');
        if(!sourceId){const sourceBody=new FormData();sourceBody.append('file',values.get('source_file'));sourceBody.append('document_type',type);sourceId=(await api('/api/sources',{method:'POST',body:sourceBody})).id;}
        if(values.get('book_mode')==='new'){
          const title=String(values.get('book_title')||'').trim();if(!title)throw new Error('请填写新教材名称');
          if(form.dataset.createdBookId&&form.dataset.createdBookTitle===title)textbookId=form.dataset.createdBookId;
          else{
            const created=await api('/api/textbooks',{method:'POST',body:JSON.stringify({title,levels:values.getAll('coverage_levels')})});
            textbookId=created.item.id;form.dataset.createdBookId=textbookId;form.dataset.createdBookTitle=title;
          }
        }
        const materialName=String(values.get('document_title')||'').trim()||values.get('source_file')?.name?.replace(/\.[^.]+$/,'');
        const base={auto_complete:full,source_file_id:Number(sourceId),document_title:materialName,textbook_id:textbookId,coverage_levels:values.getAll('coverage_levels'),document_type:type,pdf_start:values.get('pdf_start')?Number(values.get('pdf_start')):null,pdf_end:values.get('pdf_end')?Number(values.get('pdf_end')):null,declared_level:values.get('declared_level')||null};
        if(type==='xmind'){
          const selected=lessons;
          if(!selected.length) throw new Error('请至少选择一课');
          await Promise.all(selected.map(item=>api('/api/processing-jobs',{method:'POST',body:JSON.stringify({...base,document_title:`${base.document_title} ${item.dataset.title}`,xmind_lesson_path:JSON.parse(item.dataset.path)})})));
        }else await api('/api/processing-jobs',{method:'POST',body:JSON.stringify(base)});
        if(form.isConnected){const next=new URLSearchParams(location.hash.split('?')[1]||'');next.set('target_book_id',textbookId);next.set('book_id',textbookId);history.replaceState(null,'',location.pathname+location.search+'#/processing?'+next);await processing();}
      } catch(error) { message.textContent=`创建失败：${error.message}`;controls.forEach(([input,disabled])=>input.disabled=disabled);disableSubmit(false); }
    });
  };
  attachForm();
  processingRecordsView=mountProcessingRecords(root.querySelector('[data-processing-records]'),api);
}

async function connections() {
  const loadedHash=location.hash;if(loadedHash.split('?')[0]!=='#/connections')return;
  root.innerHTML='<div class="empty">正在加载接续练习…</div>';
  const params = new URLSearchParams(location.hash.split('?')[1] || '');
  const bookQuery = params.get('book') ? `?${new URLSearchParams({book_title:params.get('book')})}` : '';
  const [candidates, exercises, jobs, integration, textbooks] = await Promise.all([api(`/api/connection-candidates${bookQuery}`), api(`/api/connection-exercises${bookQuery}`), api(`/api/connection-generation-jobs${bookQuery}`), api('/api/integrations/connection-dify'), api('/api/textbooks')]);
  if(location.hash!==loadedHash)return;
  const view = CONNECTION_FILTERS.some(item=>item.value===params.get('view')) ? params.get('view') : 'candidates';
  const query=params.get('q')||''; const source=params.get('source')||''; const level=params.get('level')||'';
  const groups = buildConnectionGroups(candidates.items,exercises.items,jobs.items,{q:query,source,level});
  const renderCandidate = item => `<label class="row connection-row"><input type="checkbox" data-connection-candidate="${item.id}"><div class="row-main"><h2>${escapeHtml(item.grammar)}</h2><p>${escapeHtml(item.connection)}</p><small lang="ja">${escapeHtml(item.example_ja)}</small></div><span class="status">候选</span></label>`;
  const renderJob = item => `<article class="row connection-row"><div class="row-main"><div class="source-line"><span class="source-badge">任务 ${item.id}</span><small>候选 ${item.candidate_id}</small></div><h2>${escapeHtml(candidates.items.find(candidate=>candidate.id===item.candidate_id)?.grammar||(item.status==='generation_failed'?'生成失败':'正在生成'))}</h2>${item.error_summary?`<p class="connection-error">${escapeHtml(item.error_summary)}</p>`:''}</div>${item.status==='generation_failed'?`<div class="connection-job-actions"><button class="retry-connection" data-retry-connection-job="${item.id}">重新生成</button><button class="danger" data-delete-connection-job="${item.id}">删除记录</button></div>`:`<span class="status">处理中</span>`}</article>`;
  const renderExercise = item => `<article class="row connection-row"><input type="checkbox" data-select-connection-exercise="${item.id}"><a class="row-main connection-exercise-link" data-connection-exercise-link href="#/connections/${item.id}?${params}"><div class="source-line"><span class="source-badge">${sourceLabel(item.payload?.source?.document_type||'未知来源')}</span><small>${escapeHtml(item.payload?.source?.display||'来源待补充')} · ${escapeHtml(item.payload?.source?.level||'未标等级')}</small></div><h2>${escapeHtml(item.payload?.grammar || item.id)}</h2><p>${escapeHtml(item.payload?.connection || '')}</p></a><span class="status status-${escapeHtml(item.status)}">${view==='review'?'待审核':view==='publish'?'待发布':'已发布'}</span></article>`;
  const items = groups[view];
  const paged=paginateContentItems(items,params.get('page'));
  const content = view==='candidates' ? paged.items.map(renderCandidate).join('') : ['generating','failed'].includes(view) ? paged.items.map(renderJob).join('') : paged.items.map(renderExercise).join('');
  const exerciseBatchMode=['review','publish','published'].includes(view);
  root.innerHTML = `<header class="connection-header"><div><p class="eyebrow">usage 级生产线</p><h1>接续练习</h1><p>按语法用法管理接续题目；学习端开放类型在教材管理中设置。</p></div><details id="connection-settings" class="connection-settings"><summary>${integration.reachable?'● Dify 已连接':'○ Dify 设置'}</summary><div class="content-service-panel"><form id="connection-dify-form"><input name="api_key" type="password" placeholder="app-..." autocomplete="off"><button type="submit">保存并检测</button></form><p>${integration.configured?`已配置（末四位 ${escapeHtml(integration.masked_suffix)}），${integration.reachable?'连接正常':'暂时无法连接'}`:'尚未配置独立工作流密钥'}</p></div></details></header>
    <section class="connection-metrics">${CONNECTION_FILTERS.map(item=>`<button class="connection-metric ${view===item.value?'active':''}" data-connection-filter="${item.value}"><span>${item.label}</span><strong>${groups[item.value].length}</strong></button>`).join('')}</section>
    <section class="sticky-filters connection-filter-panel"><div class="toolbar"><input data-connection-search value="${escapeHtml(query)}" placeholder="输入语法名称、接续或例句，结果会自动变化"><select data-connection-source><option value="">全部来源</option>${[['ordinary_pdf','普通 PDF'],['scanned_pdf','扫描 PDF'],['xmind','XMind']].map(([value,label])=>`<option value="${value}" ${source===value?'selected':''}>${label}</option>`).join('')}</select><select data-connection-level><option value="">全部等级</option>${['N1','N2','N3','N4','N5'].map(value=>`<option value="${value}" ${level===value?'selected':''}>${value}</option>`).join('')}<option value="none" ${level==='none'?'selected':''}>未标等级</option></select></div></section>
    <section class="connection-toolbar"><div><strong>${CONNECTION_FILTERS.find(item=>item.value===view).label}</strong><span> ${items.length} 项</span></div>${view==='candidates'?`<div class="connection-batch-actions"><label><input type="checkbox" data-select-all-connections> 本页全选</label><button id="generate-selected-connections" ${items.length?'':'disabled'}>生成选中卡片</button><button id="generate-all-connections" class="primary" ${items.length?'':'disabled'}>一键生成全部候选</button></div>`:exerciseBatchMode?`<div class="connection-batch-actions"><label><input type="checkbox" data-select-all-exercises> 本页全选</label><button data-bulk-pending-connections ${items.length?'':'disabled'}>批量放入待发布</button><button class="primary" data-bulk-publish-connections ${items.length?'':'disabled'}>批量发布</button><button class="danger" data-bulk-delete-connections ${items.length?'':'disabled'}>批量删除</button></div>`:''}</section>
    <p id="connection-message" role="status"></p><section id="connection-card-list" class="card-list">${content||'<div class="empty">这个分类暂时没有内容</div>'}</section><nav class="pagination" aria-label="接续分页"><button data-connection-page="${paged.page-1}"${paged.page<=1?' disabled':''}>上一页</button><span>共 ${paged.total} 项 · 第 ${paged.page}/${paged.pages} 页</span><button data-connection-page="${paged.page+1}"${paged.page>=paged.pages?' disabled':''}>下一页</button></nav>`;
  const updateConnectionParams=changes=>{const next=new URLSearchParams(params);if(!Object.hasOwn(changes,'page'))next.delete('page');Object.entries(changes).forEach(([key,value])=>value?next.set(key,value):next.delete(key));history.replaceState(null,'',`#/connections?${next}`);connections();};
  root.querySelectorAll('[data-connection-page]').forEach(button=>button.addEventListener('click',()=>updateConnectionParams({page:button.dataset.connectionPage})));
  root.querySelectorAll('[data-connection-filter]').forEach(button=>button.addEventListener('click',()=>updateConnectionParams({view:button.dataset.connectionFilter})));
  bindTextbookFilter(root, '[data-connection-source]', textbooks.items ?? [], params.get('book'), book => updateConnectionParams({book}));
  root.querySelector('[data-connection-source]')?.addEventListener('change',event=>updateConnectionParams({source:event.currentTarget.value}));
  root.querySelector('[data-connection-level]')?.addEventListener('change',event=>updateConnectionParams({level:event.currentTarget.value}));
  root.querySelector('[data-connection-search]')?.addEventListener('input',event=>{clearTimeout(searchTimer);const value=event.currentTarget.value.trim();searchTimer=setTimeout(()=>updateConnectionParams({q:value}),250);});
  root.querySelector('#connection-dify-form')?.addEventListener('submit',async event=>{event.preventDefault();const button=event.currentTarget.querySelector('button');button.disabled=true;try{await api('/api/integrations/connection-dify',{method:'PUT',body:JSON.stringify({api_key:new FormData(event.currentTarget).get('api_key')})});await connections();}catch(error){root.querySelector('#connection-message').textContent=`密钥保存失败：${error.message}`;button.disabled=false;}});
  root.querySelectorAll('[data-retry-connection-job]').forEach(button=>button.addEventListener('click',async()=>{button.disabled=true;const message=root.querySelector('#connection-message');message.textContent='正在重新生成…';try{await api(`/api/connection-generation-jobs/${button.dataset.retryConnectionJob}/retry`,{method:'POST'});location.hash='/connections?view=generating';await connections();}catch(error){message.textContent=`重试失败：${error.message}`;button.disabled=false;}}));
  root.querySelectorAll('[data-delete-connection-job]').forEach(button=>button.addEventListener('click',async()=>{if(!confirm('确定删除这条失败记录吗？对应卡片会回到候选库。'))return;button.disabled=true;const message=root.querySelector('#connection-message');message.textContent='正在删除失败记录…';try{await api(`/api/connection-generation-jobs/${button.dataset.deleteConnectionJob}`,{method:'DELETE'});await connections();}catch(error){message.textContent=`删除失败：${error.message}`;button.disabled=false;}}));
  root.querySelector('[data-select-all-connections]')?.addEventListener('change',event=>root.querySelectorAll('[data-connection-candidate]').forEach(input=>{input.checked=event.currentTarget.checked;}));
  root.querySelector('[data-select-all-exercises]')?.addEventListener('change',event=>root.querySelectorAll('[data-select-connection-exercise]').forEach(input=>{input.checked=event.currentTarget.checked;}));
  root.querySelectorAll('[data-connection-exercise-link]').forEach(link=>link.addEventListener('click',()=>sessionStorage.setItem('connection-review-queue',JSON.stringify({context:params.toString(),ids:items.map(item=>item.id)}))));
  const generateConnections=async(ids,button)=>{const message=root.querySelector('#connection-message');if(!ids.length){message.textContent='请先勾选至少一个候选。';return;}button.disabled=true;message.textContent='正在创建生成任务…';try{const result=await api('/api/connection-generation-jobs',{method:'POST',body:JSON.stringify({candidate_ids:ids})});sessionStorage.setItem('connectionNotice',result.configured?`任务 ${result.job_ids.join('、')} 已开始生成。`:`任务 ${result.job_ids.join('、')} 已排队；请先配置接续练习 Dify 密钥。`);await connections();root.querySelector('#connection-message').textContent=sessionStorage.getItem('connectionNotice');sessionStorage.removeItem('connectionNotice');}catch(error){message.textContent=`创建失败：${error.message}`;button.disabled=false;}};
  root.querySelector('#generate-selected-connections')?.addEventListener('click',event=>generateConnections([...root.querySelectorAll('[data-connection-candidate]:checked')].map(item=>Number(item.dataset.connectionCandidate)),event.currentTarget));
  root.querySelector('#generate-all-connections')?.addEventListener('click',event=>generateConnections(items.map(item=>Number(item.id)),event.currentTarget));
  const selectedExercises=()=>[...root.querySelectorAll('[data-select-connection-exercise]:checked')].map(input=>items.find(item=>item.id===input.dataset.selectConnectionExercise)).filter(Boolean);
  const bulkExerciseAction=async(action,button)=>{const selected=selectedExercises();const message=root.querySelector('#connection-message');if(!selected.length){message.textContent='请先勾选至少一张卡片。';return;}if(action==='delete'&&!confirm(`确定删除选中的 ${selected.length} 张接续练习卡片吗？来源知识卡片不会删除。`))return;button.disabled=true;try{for(let index=0;index<selected.length;index+=1){const item=selected[index];message.textContent=`正在处理 ${index+1}/${selected.length}…`;if(action==='delete')await api(`/api/connection-exercises/${item.id}`,{method:'DELETE'});else if(action==='publish'){if(item.status==='needs_review')await api(`/api/connection-exercises/${item.id}/approve-and-publish?expected_version=${item.version_number}`,{method:'POST'});else if(item.status==='approved')await api(`/api/connection-exercises/${item.id}/publish?expected_version=${item.version_number}`,{method:'POST'});}else if(action==='pending'){if(item.status==='needs_review')await api(`/api/connection-exercises/${item.id}/approve?expected_version=${item.version_number}`,{method:'POST'});else if(item.status==='published')await api(`/api/connection-exercises/${item.id}/return-to-approved?expected_version=${item.version_number}`,{method:'POST'});}}await connections();root.querySelector('#connection-message').textContent=`已完成 ${selected.length} 张卡片的批量操作。`;}catch(error){message.textContent=`批量操作中断：${error.message}`;button.disabled=false;}};
  root.querySelector('[data-bulk-delete-connections]')?.addEventListener('click',event=>bulkExerciseAction('delete',event.currentTarget));
  root.querySelector('[data-bulk-publish-connections]')?.addEventListener('click',event=>bulkExerciseAction('publish',event.currentTarget));
  root.querySelector('[data-bulk-pending-connections]')?.addEventListener('click',event=>bulkExerciseAction('pending',event.currentTarget));
  bindContentSelection(root,'connections');
}

function renderConnectionSentence(payload) {
  const question=payload.question; const sentence=question.original_sentence;
  let grammarRanges=question.grammar_highlights||[];
  if(!grammarRanges.length){const surface=payload.grammar.replace(/^～|～$/g,'');const start=sentence.indexOf(surface);if(start>=0)grammarRanges=[{start,end:start+surface.length,surface}];}
  const ranges=[...grammarRanges.map(item=>({...item,style:'grammar'})),{start:question.answer_start,end:question.answer_end,style:'answer'}].sort((a,b)=>a.start-b.start);
  let cursor=0; let html='';
  for(const range of ranges){if(range.start<cursor||range.end<=range.start||range.end>sentence.length)continue;html+=escapeHtml(sentence.slice(cursor,range.start));const text=escapeHtml(sentence.slice(range.start,range.end));html+=range.style==='grammar'?`<span class="grammar-highlight">${text}</span>`:`<mark>${text}</mark>`;cursor=range.end;}
  return html+escapeHtml(sentence.slice(cursor));
}

async function connectionDetail(id) {
  const item = await api(`/api/connection-exercises/${id}`); const p=item.payload;
  if(!p) throw new Error('接续练习还没有可审核的内容');
  const params=new URLSearchParams(location.hash.split('?')[1]||'');
  const workflowReturn=safeWorkflowReturn(params.get('return_to'));
  const defaultView=item.status==='needs_review'?'review':item.status==='approved'?'publish':'published';
  const view=params.get('view')||defaultView;
  params.set('view',view); const context=params.toString();
  const statusByView={review:'needs_review',publish:'approved',published:'published'};
  const fetchedQueue=(await api(`/api/connection-exercises?status=${statusByView[view]||item.status}`)).items.map(entry=>entry.id);
  const storedQueue=JSON.parse(sessionStorage.getItem('connection-review-queue')||'null');
  const queue=storedQueue?.context===context&&storedQueue.ids?.includes(id)?storedQueue.ids:fetchedQueue;
  if(queue.includes(id))sessionStorage.setItem('connection-review-queue',JSON.stringify({context,ids:queue}));
  const index=queue.indexOf(id);
  const previous=index>0?queue[index-1]:null;
  const next=index>=0&&index+1<queue.length?queue[index+1]:null;
  const q=p.question; const sentence=renderConnectionSentence(p);
  const issues=(p.review?.issues||[]).map(issue=>`<li>${escapeHtml(issue)}</li>`).join('');
  root.innerHTML=`<header class="detail-header connection-detail-header"><div class="detail-topbar"><a data-return-connection href="${escapeHtml(workflowReturn||`#/connections?${context}`)}">← ${workflowReturn?'返回教材流程':'返回接续练习'}</a><nav class="neighbor-nav" aria-label="接续练习切换"><a class="neighbor ${previous?'':'disabled'}" ${previous?`href="#/connections/${previous}?${context}"`:''}>← 上一张</a><a class="neighbor ${next?'':'disabled'}" ${next?`href="#/connections/${next}?${context}"`:''}>下一张 →</a></nav></div><p class="eyebrow">接续练习审核</p><h1>${escapeHtml(p.grammar)}</h1><p>${escapeHtml(p.connection)}</p><span class="status status-${escapeHtml(item.status)}">${item.status==='needs_review'?'待审核':item.status==='approved'?'待发布':'已发布'}</span></header>
    <section class="connection-review"><article class="review-panel"><h2>题目预览</h2><p class="exercise-sentence" lang="ja">${sentence}</p><ol class="exercise-options">${p.options.map(option=>`<li class="${option.id===p.correct_option_id?'correct':''}"><input name="connection-option-${escapeHtml(option.id)}" value="${escapeHtml(option.text)}" aria-label="选项 ${escapeHtml(option.id.slice(-1))}">${option.id===p.correct_option_id?' <strong>正确答案</strong>':''}</li>`).join('')}</ol></article>
    <article class="review-panel"><h2>生成说明</h2><dl class="question-metadata"><dt>例句 reading</dt><dd lang="ja">${escapeHtml(q.reading||'待补充')}</dd><dt>中文翻译</dt><dd>${escapeHtml(q.translation_zh||'待补充')}</dd><dt>语法意思</dt><dd>${escapeHtml(p.grammar_meaning_zh||'待补充')}</dd><dt>辞书形</dt><dd>${escapeHtml(p.analysis.dictionary_form)}</dd><dt>词性</dt><dd>${escapeHtml(p.analysis.part_of_speech)}</dd><dt>接续形</dt><dd>${escapeHtml(p.analysis.connection_form)}</dd><dt>解释</dt><dd>${escapeHtml(p.explanation)}</dd></dl>${issues?`<h3>需要确认</h3><ul>${issues}</ul>`:''}</article></section>
    <div class="connection-detail-footer"><p id="connection-detail-message" role="status"></p><div class="actions"><button data-save-connection>保存修改</button>${item.status==='needs_review'?'<button data-approve-connection>放到待发布</button><button class="primary" data-approve-publish-connection>发布</button>':''}${item.status==='approved'?'<button class="primary" data-publish-connection>发布到学习端</button>':''}${item.status==='published'?'<button data-return-approved-connection>放入待发布</button>':''}<button class="danger" data-delete-connection>删除卡片</button></div></div>`;
  const updatedPayload=()=>({...p,options:p.options.map(option=>({...option,text:root.querySelector(`[name="connection-option-${option.id}"]`).value.trim()}))});
  const save=async()=>api(`/api/connection-exercises/${id}/draft`,{method:'PUT',body:JSON.stringify({payload:updatedPayload(),expected_version:item.version_number})});
  const showDetail=async(_activeView,notice)=>{history.replaceState(null,'',`#/connections/${id}?${context}`);sessionStorage.setItem('connectionDetailNotice',notice);await connectionDetail(id);};
  const run=async(button,action)=>{const message=root.querySelector('#connection-detail-message');button.disabled=true;message.textContent='正在保存…';try{if(action==='return-to-approved'){message.textContent='正在撤下发布…';const returned=await api(`/api/connection-exercises/${id}/return-to-approved?expected_version=${item.version_number}`,{method:'POST'});const saved=await api(`/api/connection-exercises/${id}/draft`,{method:'PUT',body:JSON.stringify({payload:updatedPayload(),expected_version:returned.version_number})});await api(`/api/connection-exercises/${id}/approve?expected_version=${saved.version_number}`,{method:'POST'});await showDetail(view,'已放入待发布。');return;}const saved=await save();if(action){message.textContent='正在更新状态…';if(action==='approve')await api(`/api/connection-exercises/${id}/approve?expected_version=${saved.version_number}`,{method:'POST'});else await api(`/api/connection-exercises/${id}/approve-and-publish?expected_version=${saved.version_number}`,{method:'POST'});}await showDetail(view,action==='approve'?'已放到待发布。':action==='approve-and-publish'?'已发布到学习端。':'修改已保存。');}catch(error){message.textContent=`操作失败：${error.message}`;button.disabled=false;}};
  root.querySelector('[data-save-connection]')?.addEventListener('click',event=>run(event.currentTarget,null));
  root.querySelector('[data-approve-connection]')?.addEventListener('click',event=>run(event.currentTarget,'approve'));
  root.querySelector('[data-approve-publish-connection]')?.addEventListener('click',event=>run(event.currentTarget,'approve-and-publish'));
  root.querySelector('[data-publish-connection]')?.addEventListener('click',event=>run(event.currentTarget,'approve-and-publish'));
  root.querySelector('[data-return-approved-connection]')?.addEventListener('click',event=>run(event.currentTarget,'return-to-approved'));
  root.querySelector('[data-return-connection]')?.addEventListener('click',event=>{event.preventDefault();root.innerHTML='<div class="empty">正在加载接续练习…</div>';history.replaceState(null,'',workflowReturn||`#/connections?${context}`);route();});
  root.querySelector('[data-delete-connection]')?.addEventListener('click',async event=>{if(!confirm('确定删除这张接续练习卡片吗？来源知识卡片不会删除。'))return;event.currentTarget.disabled=true;try{await api(`/api/connection-exercises/${id}`,{method:'DELETE'});history.replaceState(null,'',workflowReturn||`#/connections?${context}`);await route();}catch(error){root.querySelector('#connection-detail-message').textContent=`删除失败：${error.message}`;event.currentTarget.disabled=false;}});
  const notice=sessionStorage.getItem('connectionDetailNotice');if(notice){root.querySelector('#connection-detail-message').textContent=notice;sessionStorage.removeItem('connectionDetailNotice');}
}

async function audioManagement() {
  clearTimeout(audioTimer);
  const generation=++audioRenderGeneration;
  const loadedHash=location.hash;if(loadedHash.split('?')[0]!=='#/audio')return;
  const params=new URLSearchParams(location.hash.split('?')[1]||''); const filters={status:params.get('status')||'',q:params.get('q')||'',source:params.get('source')||'',level:params.get('level')||''}; const query=new URLSearchParams({page_size:'20'}); if(filters.status)query.set('status',filters.status);
  if(params.get('book'))query.set('book_title',params.get('book'));
  if(params.get('card_id'))query.set('card_id',params.get('card_id'));
  for(const [key,value] of [['q',filters.q],['document_type',filters.source],['level',filters.level]])if(value)query.set(key,value);
  query.set('page',params.get('page')||'1');
  const workflowReturn=safeWorkflowReturn(params.get('return_to'));
  const [data,health,job,voiceData,textbooks]=await Promise.all([api(`/api/audio/assets?${query}`),api('/api/audio/health'),audioActiveJobId?api(`/api/audio/jobs/${audioActiveJobId}`).catch(()=>null):null,api('/api/audio/voices').catch(()=>({items:[]})),api('/api/textbooks')]);
  if(location.hash!==loadedHash||generation!==audioRenderGeneration)return;
  const viewState=root.querySelector('.audio-card-list')?.dataset?.context===loadedHash?captureAudioWorkspace(root):null;
  root.innerHTML=(workflowReturn?`<p class="workflow-return"><a data-return-workflow href="${escapeHtml(workflowReturn)}">← 返回教材流程</a></p>`:'')+renderAudioManagement(data,filters,health,job,voiceData.items||[]);
  const navigate=changes=>{const next=new URLSearchParams(params);if(!Object.hasOwn(changes,'page'))next.delete('page');Object.entries(changes).forEach(([key,value])=>value&&value!=='all'?next.set(key,value):next.delete(key));location.hash=next.size?`/audio?${next}`:'/audio';};
  const navigateToStatus=status=>navigate({status});
  root.querySelectorAll('[data-audio-page]').forEach(button=>button.addEventListener('click',()=>navigate({page:button.dataset.audioPage})));
  root.querySelectorAll('[data-audio-status]').forEach(button=>button.addEventListener('click',()=>navigateToStatus(button.dataset.audioStatus)));
  const generate=async(ids,scope=null)=>{if(!ids.length)return;const created=await api('/api/audio/jobs',{method:'POST',body:JSON.stringify({scope:scope||(ids.length===1?'asset':'batch'),asset_ids:ids})});audioActiveJobId=created.id;await audioManagement();};
  bindTextbookFilter(root, '[data-role="audio-source"]', textbooks.items ?? [], params.get('book'), book => navigate({book}));
  root.querySelector('[data-role="audio-source"]')?.addEventListener('change',event=>navigate({source:event.currentTarget.value}));
  root.querySelector('[data-role="audio-level"]')?.addEventListener('change',event=>navigate({level:event.currentTarget.value}));
  root.querySelector('[data-role="audio-search"]')?.addEventListener('input',event=>{clearTimeout(searchTimer);const value=event.currentTarget.value.trim();searchTimer=setTimeout(()=>navigate({q:value}),250);});
  root.querySelector('[data-action="select-all-pending"]')?.addEventListener('change',event=>root.querySelectorAll('[data-role="select-audio-card"]').forEach(input=>{input.checked=event.currentTarget.checked;}));
  const regenerateCards=async cardIds=>{if(!cardIds.length)return;const voice=root.querySelector('[data-role="batch-voice"]');const styleId=Number(voice.value);let latest=null;for(const cardId of cardIds){latest=await api(`/api/audio/cards/${cardId}/regenerate`,{method:'POST',body:JSON.stringify({style_id:styleId})});}audioActiveJobId=latest?.id||null;await audioManagement();};
  const pendingCardIds=new Set(data.items.filter(item=>item.status==='pending').map(item=>item.card_id));
  root.querySelector('[data-action="generate-selected"]')?.addEventListener('click',()=>regenerateCards([...root.querySelectorAll('[data-role="select-audio-card"]:checked')].map(input=>input.value).filter(cardId=>pendingCardIds.has(cardId))));
  root.querySelector('[data-action="generate-all-pending"]')?.addEventListener('click',()=>regenerateCards([...root.querySelectorAll('[data-role="select-audio-card"]')].map(input=>input.value).filter(cardId=>pendingCardIds.has(cardId))));
  const selectedCardIds=()=>[...root.querySelectorAll('[data-role="select-audio-card"]:checked')].map(input=>input.value);
  const stageVisible=async()=>{for(const cardId of selectedCardIds()){if(filters.status==='published')await api(`/api/audio/cards/${cardId}/unpublish`,{method:'POST'});else await api(`/api/audio/cards/${cardId}/approve`,{method:'POST'});}await audioManagement();};
  const publishVisible=async()=>{for(const cardId of selectedCardIds()){if(filters.status==='generated')await api(`/api/audio/cards/${cardId}/approve`,{method:'POST'});await api(`/api/audio/cards/${cardId}/publish`,{method:'POST'});}await audioManagement();};
  root.querySelector('[data-action="stage-all-visible"]')?.addEventListener('click',stageVisible);
  root.querySelector('[data-action="publish-all-visible"]')?.addEventListener('click',publishVisible);
  root.querySelector('[data-action="delete-selected"]')?.addEventListener('click',async()=>{const cardIds=selectedCardIds();if(!cardIds.length)return;if(!confirm(`确定删除选中的 ${cardIds.length} 张卡片的全部音频吗？知识卡片本身不会删除。`))return;for(const cardId of cardIds)await api(`/api/audio/cards/${cardId}`,{method:'DELETE'});await audioManagement();});
  root.querySelectorAll('[data-action="regenerate-card"]').forEach(button=>button.addEventListener('click',async()=>{const voice=root.querySelector(`[data-role="card-voice"][data-card-id="${button.dataset.cardId}"]`);const created=await api(`/api/audio/cards/${button.dataset.cardId}/regenerate`,{method:'POST',body:JSON.stringify({style_id:Number(voice.value)})});audioActiveJobId=created.id;await audioManagement();}));
  root.querySelectorAll('[data-action="approve-card"]').forEach(button=>button.addEventListener('click',async()=>{await api(`/api/audio/cards/${button.dataset.cardId}/approve`,{method:'POST'});await audioManagement();}));
  root.querySelectorAll('[data-action="publish-card"]').forEach(button=>button.addEventListener('click',async()=>{await api(`/api/audio/cards/${button.dataset.cardId}/publish`,{method:'POST'});await audioManagement();}));
  root.querySelectorAll('[data-action="save-override"]').forEach(button=>button.addEventListener('click',async()=>{const input=root.querySelector(`[data-role="audio-override"][data-asset-id="${button.dataset.assetId}"]`);const text=input.value.trim();if(!text)return;await api(`/api/audio/assets/${button.dataset.assetId}/override`,{method:'PUT',body:JSON.stringify({expected_version:Number(input.dataset.version),text})});await audioManagement();const message=root.querySelector('#audio-message');if(message)message.textContent='文本已保存。需要更新语音时，请点击卡片上方的“换声音重新生成本卡”。';}));
  root.querySelector('[data-action="hide-job"]')?.addEventListener('click',()=>{audioActiveJobId=null;void audioManagement();});
  root.querySelector('[data-action="cancel-job"]')?.addEventListener('click',async event=>{await api(`/api/audio/jobs/${event.currentTarget.dataset.jobId}/cancel`,{method:'POST'});await audioManagement();});
  root.querySelector('[data-action="retry-job"]')?.addEventListener('click',async event=>{const created=await api(`/api/audio/jobs/${event.currentTarget.dataset.jobId}/retry`,{method:'POST'});audioActiveJobId=created.id;await audioManagement();});
  const audioList=root.querySelector('.audio-card-list');if(audioList)audioList.dataset.context=loadedHash;
  restoreAudioWorkspace(root,viewState);
  bindContentSelection(root,'audio');
  const pollAudio=()=>{if([...root.querySelectorAll('.audio-card-list audio')].some(audio=>!audio.paused&&!audio.ended)||document.activeElement?.matches('[data-role="audio-override"]')){audioTimer=setTimeout(pollAudio,2000);return;}void audioManagement();};
  if(data.items.some(item=>['queued','generating'].includes(item.status))&&document.visibilityState==='visible')audioTimer=setTimeout(pollAudio,2000);
}

async function route() { updateAdminNavigation(document.querySelector('aside nav'),location.hash); try { processingRecordsView?.dispose(); processingRecordsView=null; clearTimeout(audioTimer); const path=location.hash.slice(1)||'/dashboard'; document.body.classList.toggle('content-view',['/cards','/connections','/audio'].includes(path.split('?')[0])); document.body.classList.toggle('textbook-view',path.split('?')[0]==='/textbooks'); document.body.classList.toggle('processing-view',path.split('?')[0]==='/processing'); document.body.classList.toggle('management-view',/^\/(puzzles|users)(\/|\?|$)/.test(path)); document.body.classList.toggle('user-detail-view',/^\/users\//.test(path)); if(path.startsWith('/sources')){location.replace('#/processing'+(path.includes('?')?'?'+path.split('?')[1]:''));return;} const match=path.match(/^\/cards\/(card_[0-9a-f]{12})/); const connectionMatch=path.match(/^\/connections\/(exercise_[0-9a-f]{12})/); document.body.classList.toggle('detail-view', Boolean(match));document.body.classList.toggle('card-detail-view',Boolean(match)); if(connectionMatch) document.body.classList.add('detail-view'); if(match) await cardDetail(match[1]); else if(connectionMatch) await connectionDetail(connectionMatch[1]); else if(/^\/(users|dev-mail)(\/|\?|$)/.test(path)) {
    const hash = location.hash;
    const [pathname, search = ''] = path.split('?');
    const [, section, identifier] = pathname.split('/');
    const options = {query: new URLSearchParams(search), isCurrent: () => location.hash === hash};
    if (section === 'users') await renderUserManagement(root, {...options, userId: identifier ? decodeURIComponent(identifier) : null});
    else await renderDevMailManagement(root, {...options, messageId: identifier ? decodeURIComponent(identifier) : null, publicOrigin: document.body.dataset.publicOrigin || ''});
  } else if(path.startsWith('/textbooks')) await mountTextbookManagement(root,api); else if(path.startsWith('/cards')) await cards(); else if(path.startsWith('/connections')) await connections(); else if(path.startsWith('/puzzles')) await renderPuzzleManagement(root); else if(path.startsWith('/processing')) await processing(); else if(path.startsWith('/audio')) await audioManagement(); else await dashboard(); } catch(error) { root.innerHTML=`<div class="error"><h1>无法加载</h1><p>${escapeHtml(error.message)}</p></div>`; } }
addEventListener('hashchange', route); route();
