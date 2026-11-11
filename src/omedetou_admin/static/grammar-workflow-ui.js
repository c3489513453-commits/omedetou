import { renderResourceControls,bindWorkflowResources,renderWorkflowModes } from './workflow-resources.js?v=20261111-card-three-columns';
import { renderExamInformation } from './components.js?v=20261111-card-three-columns';
const esc=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const labels={ready:'已就绪',not_applicable:'未开放',failed:'失败',waiting_review:'待校验',pending:'未开始',processing:'生成中',blocked:'已阻塞'};
export const WORKFLOW_VIEWS={all:'全部语法',issues:'有问题',pending_release:'待发布新版本',published:'已发布',warehouse:'仓库'};
const validView=value=>Object.hasOwn(WORKFLOW_VIEWS,value)?value:'issues';
const allowedActions=new Set(['store_grammar','delete_grammar','prepare','publish_grammar','unpublish_grammar','publish_card','retry_connection','publish_connection','retry_audio','resume','publish_basic','publish_cards_only','publish_selected']);
export async function prepareGrammarCard(api,card,workflowBook='') {
  return operateGrammarCard(api,card,'prepare',workflowBook);
}
export async function operateGrammarCard(api,card,action,workflowBook='') {
  let bookId=workflowBook;
  if(!bookId){
    const source=card.draft_payload?.source||{};const scope=source.book_title||source.display;
    if(!scope)throw new Error('这张知识卡片无归属教材，不能执行语法流程操作；请先补全并保存来源教材。');
    const options=await api('/api/textbook-options?'+new URLSearchParams({scope}));
    bookId=(options.items||[]).find(book=>book.scope_title===scope)?.id;
  }
  if(!bookId)throw new Error('这张知识卡片无归属教材，不能执行语法流程操作；请先核对并保存来源教材。');
  return api(`/api/textbooks/${encodeURIComponent(bookId)}/cards/${encodeURIComponent(card.id)}/workflow-action`,{method:'POST',body:JSON.stringify({action,expected_version:card.version_number})});
}
export function safeWorkflowReturn(value) {
  return typeof value==='string'&&!/[\u0000-\u0020\u007f]/.test(value)&&/^#\/textbooks(?:\?[^#]*)?$/.test(value)?value:'';
}
export function workflowLinks(book,item,returnTo='#/textbooks') {
  const target=safeWorkflowReturn(returnTo)||'#/textbooks';
  const context=new URLSearchParams(target.split('?')[1]||'');
  context.set('workflow_book',book.id);context.set('workflow_card',item.card_id);
  const back='#/textbooks?'+context;
  const params=new URLSearchParams({return_to:back,workflow_book:book.id,workflow_card:item.card_id});
  return {card:`#/cards/${encodeURIComponent(item.card_id)}?${params}`,connection:`#/connections?${params}`,audio:`#/audio?${new URLSearchParams({card_id:item.card_id,book:book.scope_title||'',...Object.fromEntries(params)})}`};
}
function exactExercise(link,id){return link.replace('#/connections?',`#/connections/${encodeURIComponent(id)}?`);}
function status(value){return labels[value]||({published:'已发布',generated:'待审核',approved:'待发布',queued:'已排队',generating:'生成中',generation_failed:'生成失败',persisted:'生成结果已保存',input_rejected:'材料检查未通过',input_review:'材料待核对',waiting_configuration:'等待服务配置',removed:'材料已移除',archived:'已归档',stale:'内容已更新，待重新生成'}[value])||value||'待处理';}
function errorText(error){return typeof error==='string'?error:error?.message||error?.error_summary||JSON.stringify(error);}
function releaseLabel(release){
  if(!release?.managed)return '尚未发布学习版本';
  if(release.status==='published')return '已发布';
  if(['unpublished','suspended'].includes(release.status))return '已放入仓库';
  if(release.automatic&&['pending_release','ready'].includes(release.status))return '自动发布待继续';
  if(['pending_release','ready'].includes(release.status))return release.live_version?'待发布新版本，旧版本仍可学':'待发布';
  return release.live_version?'准备中，旧版本仍可学':'准备中';
}
const renderActions=(actions,item)=>(actions||[]).filter(action=>allowedActions.has(action.key)).map(action=>`<button type="button"${action.key==='delete_grammar'?' class="danger"':''} data-workflow-action="${esc(action.key)}" data-workflow-action-card="${esc(item.card_id)}">${esc(action.label)}</button>`).join('');
export function renderGrammarWorkflowItem(book,item,returnTo) {
  const links=workflowLinks(book,item,returnTo);
  const versionNotes=[item.release?.live_version?`${['unpublished','suspended'].includes(item.release.status)?'已下架版本':'学习中版本'} ${Number(item.release.live_version)}`:'',item.release?.prepared_version?`本次准备版本 ${Number(item.release.prepared_version)}`:''].filter(Boolean).join(' · ');
  return `<article class="grammar-workflow-card${item.has_problem?' has-problems':''}" data-workflow-card="${esc(item.card_id)}" tabindex="-1"><header><label class="workflow-row-select"><input type="checkbox" data-workflow-select="${esc(item.card_id)}" aria-label="选择语法 ${esc(item.grammar)}"></label><div><h3 lang="ja">${esc(item.grammar)}</h3>${renderWorkflowModes(item)}</div><strong class="workflow-completion">已就绪 ${Number(item.completed_stages)||0}/${Number(item.total_stages)||3}</strong></header>
    <section class="grammar-release-panel" aria-label="整体发布状态"><div><strong class="grammar-release-status">${releaseLabel(item.release)}</strong>${item.release?.message?`<p>${esc(item.release.message)}</p>`:''}${versionNotes?`<small>${versionNotes}</small>`:''}</div><div class="grammar-release-actions">${renderActions(item.actions,item)}</div></section>
    <p class="workflow-action-help">音频随卡片一起发布；含义与接续按资料内容开放。生成、编辑后，发布才会更新学习端。</p>
    ${item.advisories?.length?`<details class="workflow-advisories"><summary>例句读音参考提示（不影响审核）</summary><ul>${item.advisories.map(message=>`<li>${esc(message)}</li>`).join('')}</ul></details>`:''}
    <div class="workflow-stage-tabs" role="tablist" aria-label="语法流程环节">${(item.stages||[]).map((stage,index)=>`<button type="button" role="tab" class="workflow-stage-tab workflow-stage-tab--${esc(Object.hasOwn(labels,stage.status)?stage.status:'pending')}" data-workflow-stage-tab="${esc(stage.key)}" aria-controls="workflow-stage-${esc(item.card_id)}-${esc(stage.key)}" aria-selected="${index===0}"><small>0${index+1}</small><span>${esc(stage.label)}</span><strong>${esc(status(stage.status))}</strong></button>`).join('')}</div>
    <div class="workflow-stages" aria-label="语法生成流程">${(item.stages||[]).map(stage=>{
      const state=Object.hasOwn(labels,stage.status)?stage.status:'pending';
      return `<details class="workflow-stage workflow-stage--${state}" data-workflow-stage="${esc(stage.key)}" id="workflow-stage-${esc(item.card_id)}-${esc(stage.key)}"><summary><span>${esc(stage.label)}</span><strong>${esc(status(stage.status))}</strong></summary><div class="workflow-stage-content">
        ${stage.key==='card'?renderExamInformation(item.exam_frequency):''}
        ${stage.message?`<p>${esc(stage.message)}</p>`:''}${stage.errors?.length?`<ul class="workflow-errors">${stage.errors.map(error=>`<li>${esc(errorText(error))}</li>`).join('')}</ul>`:''}
        ${stage.items?.length?`<ul class="workflow-children">${stage.items.map(child=>`<li><div><strong>${stage.key==='connection'?`用法 ${Number(child.usage_index)+1}`:child.kind==='title'?'语法标题':`例句 ${Number(child.usage_index)+1}`}</strong><span class="workflow-child-status">${esc(status(child.status))}</span></div>${child.message&&stage.key!=='audio'?`<p>${esc(child.message)}</p>`:''}${stage.key==='connection'&&child.exercise_id?`<a href="${esc(exactExercise(links.connection,child.exercise_id))}">查看／编辑接续详情</a>`:''}</li>`).join('')}</ul>`:''}
        ${renderResourceControls(stage,item)}<div class="workflow-stage-actions">${stage.key==='card'?`<a href="${esc(links.card)}">查看详情／编辑知识卡片</a>`:''}${renderActions(stage.actions,item)}</div></div></details>`;
    }).join('')}</div><p class="workflow-item-notice" data-workflow-item-notice role="status"></p></article>`;
}
export function renderWorkflowEntry(item,activeCard='') {
  const active=item.card_id===activeCard;
  return `<div class="workflow-entry${active?' is-active':''}${item.has_problem?' has-problems':''}" data-workflow-entry="${esc(item.card_id)}"><label><input type="checkbox" data-workflow-select="${esc(item.card_id)}" aria-label="选择语法 ${esc(item.grammar)}"></label><button type="button" data-workflow-open="${esc(item.card_id)}" aria-pressed="${active}"><span lang="ja">${esc(item.grammar)}</span><small>${esc(item.source_label||'')}</small><span class="workflow-entry-status">${item.has_problem?'存在问题':releaseLabel(item.release)}<b>${Number(item.completed_stages)||0}/${Number(item.total_stages)||3}</b></span></button></div>`;
}
export function renderGrammarWorkflowPage(book,data,returnTo,activeCard='') {
  const current=data.items?.some(item=>item.card_id===activeCard)?activeCard:data.items?.[0]?.card_id;
  return `${data.material_issues?.length?`<details class="workflow-material-issues" data-workflow-material-history${data.items?.length?'':' open'}><summary>材料解析记录（${data.material_issues.length}）</summary><p>以下为资料解析阶段的记录，不是本次音频或接续操作的结果。</p>${data.material_issues.map(issue=>`<article><strong>${esc(issue.filename)}</strong><span>${esc(status(issue.status))}</span><p>${esc(issue.message)}</p><a href="${esc(typeof issue.link==='string'&&/^#\/processing(?:\?|$)/.test(issue.link)?issue.link:`#/processing?q=${encodeURIComponent(issue.filename||'')}`)}">查看材料处理任务${issue.job_id?` #${esc(issue.job_id)}`:''}</a></article>`).join('')}</details>`:''}
    <div class="workflow-browser"><section class="workflow-index" aria-label="语法目录"><header><h2>语法条目</h2><span>共 ${Number(data.total)||0} 条</span></header><div class="workflow-entries">${(data.items||[]).map(item=>renderWorkflowEntry(item,current)).join('')||'<p class="empty">没有符合条件的语法</p>'}</div><nav class="workflow-pagination" aria-label="语法流程分页"><button type="button" data-workflow-page="${Number(data.page)-1}"${data.page<=1?' disabled':''}>上一页</button><span>${Number(data.page)||1} / ${Number(data.pages)||1}</span><button type="button" data-workflow-page="${Number(data.page)+1}"${data.page>=data.pages?' disabled':''}>下一页</button></nav></section>
    <section class="workflow-detail" aria-label="选中语法的流程"><div class="grammar-workflow-list">${(data.items||[]).map(item=>`<div data-workflow-detail="${esc(item.card_id)}"${item.card_id===current?'':' hidden'}>${renderGrammarWorkflowItem(book,item,returnTo)}</div>`).join('')||'<div class="workflow-detail-empty"><h3>选择语法查看流程</h3><p>可调整上方筛选，查看卡片、接续与音频。</p></div>'}</div></section></div>`;
}
export function renderWorkflowBatchResults(results,{action,total=results.length}={}) {
  const good=results.filter(result=>result.ok).length,failed=results.length-good,unprocessed=Math.max(0,total-results.length);
  const state=failed?(good?'mixed':'failed'):'success';
  const generating=['prepare','retry_audio','retry_connection'].includes(action);
  return `<details open class="workflow-bulk--${state}"><summary>${generating?'批量提交':'批量处理'}：成功 ${good} 条，失败 ${failed} 条${unprocessed?`，未执行 ${unprocessed} 条`:''}</summary>${generating?'<p>以上为任务提交结果；生成进度请查看下方各语法的对应面板。</p>':''}<ul>${results.map(result=>`<li class="${result.ok?'workflow-bulk-success':'workflow-bulk-error'}">${esc(result.grammar)}：${esc(result.message||(result.ok?'操作成功':'操作失败'))}</li>`).join('')}</ul></details>`;
}
export function createWorkflowController({bookId,cardId='',view='issues',api,onData=()=>{},onItem=()=>{},onRemoved=()=>{},confirmAction=(action,item)=>action!=='delete_grammar'||globalThis.confirm(`确定删除「${item.grammar}」吗？关联的接续和音频也会删除，删除前会自动备份。`),onError=()=>{},isActive=()=>true}) {
  let generation=0,readGeneration=0,open=false,disposed=false,queuedPage=null,currentView=validView(view);
  let query='',stageFilter='';
  const pending=new Set();
  const active=token=>!disposed&&open&&isActive()&&token===generation;
  const controller={
    setOpen(value){open=value;generation++;if(!value)queuedPage=null;},
    setCardId(value){cardId=value;},
    setFilters(q,stage){query=q;stageFilter=stage;},
    dispose(){disposed=true;generation++;},
    async load(page=1,view=currentView){
      if(disposed||!open)return null;
      currentView=validView(view);
      if(pending.size){queuedPage={page,view:currentView};return null;}
      queuedPage=null;
      const token=++generation,request=++readGeneration;
      try{const data=await api(`/api/textbooks/${encodeURIComponent(bookId)}/workflow-issues?page=${Number(page)||1}&page_size=10&view=${currentView}${cardId?'&card_id='+encodeURIComponent(cardId):''}${query?'&q='+encodeURIComponent(query):''}${stageFilter?'&stage='+encodeURIComponent(stageFilter):''}`);if(!active(token)||request!==readGeneration)return null;onData(data);return data;}
      catch(error){if(active(token)&&request===readGeneration)onError(error);return null;}
    },
    async action(item,action){
      if(disposed||!open||pending.has(item.card_id)||!allowedActions.has(action))return null;
      if(!confirmAction(action,item))return null;
      pending.add(item.card_id);const token=generation;readGeneration++;
      try{const result=await api(`/api/textbooks/${encodeURIComponent(bookId)}/cards/${encodeURIComponent(item.card_id)}/workflow-action`,{method:'POST',body:JSON.stringify({action,expected_version:item.version_number})});if(!active(token))return null;if(result.deleted_card_id)onRemoved(result.deleted_card_id,result.message);else onItem(result.item,result.message);return result;}
      catch(error){if(active(token))onError(error,item.card_id);return null;}
      finally{pending.delete(item.card_id);if(!pending.size&&queuedPage!==null&&!disposed&&open)void controller.load(queuedPage.page,queuedPage.view);}
    },
  };
  return controller;
}
export async function runWorkflowBatch({bookId,items,action,api,isActive=()=>true,onProgress=()=>{}}) {
  if(!['prepare','publish_grammar','store_grammar','delete_grammar','publish_basic','publish_cards_only','retry_connection','retry_audio'].includes(action))throw new Error('不支持此批量操作');
  const results=[];
  for(const item of new Map(items.map(item=>[item.card_id,item])).values()){
    if(!isActive())break;
    try{
      const result=await api(`/api/textbooks/${encodeURIComponent(bookId)}/cards/${encodeURIComponent(item.card_id)}/workflow-action`,{method:'POST',body:JSON.stringify({action,expected_version:item.version_number})});
      results.push({card_id:item.card_id,grammar:item.grammar,ok:true,message:result.message||'处理完成'});
    }catch(error){results.push({card_id:item.card_id,grammar:item.grammar,ok:false,message:error.message||'操作失败'});}
    if(isActive())onProgress(results.length,items.length);
  }
  return results;
}

export function mountGrammarWorkflow(details,book,api,{isActive=()=>true,returnTo=()=>location.hash,focusCard='',initialPage=1,initialView='issues',initialState=null,onStateChange=()=>{},onMutation=()=>{}}={}) {
  const host=details.querySelector('[data-workflow-content]'),notice=details.querySelector('[data-workflow-notice]');
  let resourceBinding;let data=null,timer,disposed=false,focused=Boolean(initialState),lastOpen=null,searching=Boolean(focusCard)&&!initialState,page=Number(initialPage)||1,view=validView(initialView);
  let activeCard=focusCard;
  const active=()=>!disposed&&details.isConnected&&details.open&&isActive();
  const selected=new Map((initialState?.selected||[]).map(item=>[item.card_id,item]));let batchBusy=false,singleBusy=false,batchEpoch=0;
  let restoring=Boolean(initialState);
  const modeDraftsByCard=new Map((initialState?.modeDrafts||[]).map(value=>[value.id,value]));
  const openStages=new Set(initialState?.openStages||[]);
  function captureModeDrafts(){
    host.querySelectorAll('[data-workflow-modes]').forEach(panel=>{if(panel.dataset.dirty!=='true')modeDraftsByCard.delete(panel.closest('[data-workflow-card]').dataset.workflowCard);});
    for(const draft of resourceBinding?.capture()||[])modeDraftsByCard.set(draft.id,draft);
    return [...modeDraftsByCard.values()];
  }
  const bulkResults=details.querySelector('[data-workflow-bulk-results]');
  function syncSelection(){
    const ids=(data?.items||[]).map(item=>item.card_id);
    host.querySelectorAll('[data-workflow-select]').forEach(input=>{input.checked=selected.has(input.dataset.workflowSelect);input.disabled=batchBusy||singleBusy;});
    const pageSelect=details.querySelector('[data-workflow-select-page]');
    if(pageSelect){const count=ids.filter(id=>selected.has(id)).length;pageSelect.checked=ids.length>0&&count===ids.length;pageSelect.indeterminate=count>0&&count<ids.length;}
    const count=details.querySelector('[data-workflow-selected]');if(count)count.textContent=`已选 ${selected.size} 条（可跨页）`;
    details.querySelectorAll('.workflow-toolbar input,.workflow-toolbar select,.workflow-toolbar button').forEach(control=>control.disabled=batchBusy||singleBusy);
    const run=details.querySelector('[data-workflow-bulk-run]');if(run)run.disabled=batchBusy||singleBusy||!selected.size;
    host.querySelectorAll('[data-workflow-open],[data-workflow-stage-tab]').forEach(button=>button.disabled=batchBusy||singleBusy);
    host.querySelectorAll('[data-workflow-action],[data-workflow-page]').forEach(button=>{if(batchBusy){if(!Object.hasOwn(button.dataset,'bulkDisabled'))button.dataset.bulkDisabled=String(button.disabled);button.disabled=true;}else if(Object.hasOwn(button.dataset,'bulkDisabled')){button.disabled=button.dataset.bulkDisabled==='true';delete button.dataset.bulkDisabled;}});
  }

  const context=()=>{const value=safeWorkflowReturn(returnTo())||'#/textbooks';const query=new URLSearchParams(value.split('?')[1]||'');query.set('workflow_book',book.id);query.set('workflow_page',String(page));query.set('workflow_view',view);if(activeCard)query.set('workflow_card',activeCard);else query.delete('workflow_card');return '#/textbooks?'+query;};
  const syncContext=()=>{history.replaceState(null,'',location.pathname+location.search+context());onStateChange({bookId:book.id,page,view,cardId:activeCard});};
  function syncStageTabs(row){
    const current=row?.querySelector('[data-workflow-stage][open]')?.dataset.workflowStage;
    row?.querySelectorAll('[data-workflow-stage-tab]').forEach(button=>button.setAttribute('aria-selected',String(button.dataset.workflowStageTab===current)));
  }
  function showCard(id,{updateContext=true}={}){
    if(!data?.items.some(item=>item.card_id===id))return;
    activeCard=id;
    host.querySelectorAll('[data-workflow-detail]').forEach(panel=>{
      const visible=panel.dataset.workflowDetail===id;
      if(!visible&&!panel.hidden)panel.querySelectorAll('audio').forEach(audio=>audio.pause());
      panel.hidden=!visible;
    });
    host.querySelectorAll('[data-workflow-open]').forEach(button=>{const chosen=button.dataset.workflowOpen===id;button.setAttribute('aria-pressed',String(chosen));button.closest('[data-workflow-entry]').classList.toggle('is-active',chosen);});
    const card=[...host.querySelectorAll('[data-workflow-card]')].find(row=>row.dataset.workflowCard===id);
    if(card&&!card.querySelector('[data-workflow-stage][open]')){const first=card.querySelector('[data-workflow-stage="card"]');if(first)first.open=true;}
    syncStageTabs(card);
    if(updateContext)syncContext();
  }
  const schedule=()=>{clearTimeout(timer);if(active()&&!batchBusy&&data?.has_running)timer=setTimeout(()=>{if(document.visibilityState==='hidden'){schedule();return;}void load(page);},3000);};
  function captureOpen(){host.querySelectorAll('[data-workflow-card]').forEach(row=>row.querySelectorAll('[data-workflow-stage]').forEach(stage=>{const key=row.dataset.workflowCard+':'+stage.dataset.workflowStage;if(stage.open)openStages.add(key);else openStages.delete(key);}));return new Set(openStages);}
  function restoreOpen(open){host.querySelectorAll('[data-workflow-card]').forEach(row=>row.querySelectorAll('[data-workflow-stage]').forEach(stage=>{stage.open=open.has(row.dataset.workflowCard+':'+stage.dataset.workflowStage);}));}
  function focus(){if(!focused&&focusCard){const row=[...host.querySelectorAll('[data-workflow-card]')].find(row=>row.dataset.workflowCard===focusCard);if(row){focused=true;searching=false;row.classList.add('is-workflow-target');showCard(focusCard,{updateContext:false});row.focus({preventScroll:true});}}}
  const controller=createWorkflowController({bookId:book.id,cardId:focusCard,view,api,isActive:active,onData:updated=>{
    const open=captureOpen(),materialOpen=host.querySelector('[data-workflow-material-history]')?.open,modeDrafts=captureModeDrafts(),scroll=window.scrollY;
    const positions=restoring?initialState.positions:['.workflow-entries','.workflow-detail'].map(selector=>[selector,host.querySelector(selector)?.scrollTop||0]);
    data=updated;for(const item of updated.items)if(selected.has(item.card_id))selected.set(item.card_id,item);page=updated.page;
    if(!focused&&focusCard&&updated.items.some(item=>item.card_id===focusCard))activeCard=focusCard;
    else if(!updated.items.some(item=>item.card_id===activeCard))activeCard=updated.items[0]?.card_id||'';
    host.querySelectorAll('audio').forEach(audio=>audio.pause());
    host.innerHTML=renderGrammarWorkflowPage(book,updated,context(),activeCard);restoreOpen(open);showCard(activeCard,{updateContext:false});
    for(const [selector,top] of positions||[]){const panel=host.querySelector(selector);if(panel)panel.scrollTop=top;}restoring=false;
    const materialHistory=host.querySelector('[data-workflow-material-history]');if(materialHistory&&materialOpen!==undefined)materialHistory.open=materialOpen;resourceBinding?.restore(modeDrafts);syncSelection();notice.textContent='';details.removeAttribute('aria-busy');syncContext();if(focused||!focusCard)window.scrollTo({top:scroll,behavior:'instant'});
    focus();if(searching&&!focused&&page<updated.pages){void load(page+1);return;}searching=false;schedule();
  },onItem:(item,message)=>{
    if(!item)return;void onMutation();details.removeAttribute('aria-busy');const open=captureOpen();const index=data.items.findIndex(row=>row.card_id===item.card_id);if(index<0)return;data.items[index]=item;
    const row=[...host.querySelectorAll('[data-workflow-card]')].find(row=>row.dataset.workflowCard===item.card_id);
    if(row){row.outerHTML=renderGrammarWorkflowItem(book,item,context());restoreOpen(open);showCard(activeCard,{updateContext:false});const updated=[...host.querySelectorAll('[data-workflow-card]')].find(row=>row.dataset.workflowCard===item.card_id);updated.querySelector('[data-workflow-item-notice]').textContent=message||'流程状态已更新。';}
    const entry=[...host.querySelectorAll('[data-workflow-entry]')].find(row=>row.dataset.workflowEntry===item.card_id);if(entry)entry.outerHTML=renderWorkflowEntry(item,activeCard);
    syncSelection();data.has_running=data.items.some(row=>row.stages.some(stage=>stage.status==='processing'||stage.items?.some(child=>child.status==='processing')));schedule();
  },onRemoved:(cardId,message)=>{
    selected.delete(cardId);
    if(focusCard===cardId){focusCard='';controller.setCardId('');}
    if(activeCard===cardId)activeCard='';
    notice.textContent=message||'语法已删除并备份。';
    void onMutation();void load(page);
  },onError:(error,cardId)=>{
    details.removeAttribute('aria-busy');const row=cardId&&[...host.querySelectorAll('[data-workflow-card]')].find(row=>row.dataset.workflowCard===cardId);(row?.querySelector('[data-workflow-item-notice]')||notice).textContent='操作未完成：'+error.message;schedule();
  }});
  async function load(nextPage){clearTimeout(timer);if(!active()||batchBusy)return;details.setAttribute('aria-busy','true');await controller.load(nextPage,view);}
  resourceBinding=bindWorkflowResources(host,{api,book,getItem:id=>data?.items.find(item=>item.card_id===id),onResult:async(message,operation)=>{void onMutation();await load(page);notice.textContent=message;},onError:error=>{notice.textContent=error.message;}});
  if(initialState){const query=details.querySelector('[data-workflow-search]'),stage=details.querySelector('[data-workflow-stage-filter]');if(query)query.value=initialState.query||'';if(stage)stage.value=initialState.stageFilter||'';controller.setFilters(initialState.query||'',initialState.stageFilter||'');}
  function toggled(){if(lastOpen===details.open)return;lastOpen=details.open;batchEpoch++;if(!details.open)selected.clear();clearTimeout(timer);controller.setOpen(details.open);if(details.open){void load(page);}else details.removeAttribute('aria-busy');}
  details.addEventListener('toggle',toggled);
  const viewSelect=details.querySelector('[data-workflow-view]');
  if(viewSelect){viewSelect.value=view;viewSelect.addEventListener('change',()=>{view=validView(viewSelect.value);selected.clear();page=1;focusCard='';activeCard='';searching=false;controller.setCardId('');syncContext();void load(1);});}
  details.querySelector('[data-workflow-refresh]').addEventListener('click',()=>{searching=false;void load(page);});
  host.addEventListener('change',event=>{
    const input=event.target.closest('[data-workflow-select]');if(!input||batchBusy||singleBusy||!data)return;
    const item=data.items.find(item=>item.card_id===input.dataset.workflowSelect);if(!item)return;
    if(input.checked)selected.set(item.card_id,item);else selected.delete(item.card_id);syncSelection();
  });
  details.querySelector('[data-workflow-select-page]')?.addEventListener('change',event=>{
    for(const item of data?.items||[])if(event.target.checked)selected.set(item.card_id,item);else selected.delete(item.card_id);syncSelection();
  });
  details.querySelector('[data-workflow-clear-selection]')?.addEventListener('click',()=>{selected.clear();syncSelection();});
  const applyFilters=()=>{
    selected.clear();focusCard='';activeCard='';searching=false;controller.setCardId('');
    controller.setFilters(details.querySelector('[data-workflow-search]')?.value.trim()||'',details.querySelector('[data-workflow-stage-filter]')?.value||'');
    void load(1);
  };
  details.querySelector('[data-workflow-filter]')?.addEventListener('click',applyFilters);
  details.querySelector('[data-workflow-stage-filter]')?.addEventListener('change',applyFilters);
  details.querySelector('[data-workflow-search]')?.addEventListener('keydown',event=>{if(event.key==='Enter'){event.preventDefault();applyFilters();}});
  details.querySelector('[data-workflow-bulk-run]')?.addEventListener('click',async()=>{
    if(batchBusy||singleBusy||!selected.size)return;
    const items=[...selected.values()],action=details.querySelector('[data-workflow-bulk-action]').value;
    if(action==='delete_grammar'&&!confirm(`确定删除已选择的 ${items.length} 条语法吗？关联接续和音频也会删除，每条删除前会自动备份。`))return;
    const epoch=batchEpoch;batchBusy=true;clearTimeout(timer);syncSelection();
    if(bulkResults)bulkResults.textContent=`正在处理 0 / ${items.length} 条…`;
    try{
      const results=await runWorkflowBatch({bookId:book.id,items,action,api,isActive:()=>active()&&epoch===batchEpoch,onProgress:(done,total)=>{if(bulkResults)bulkResults.textContent=`正在处理 ${done} / ${total} 条…`;}});
      if(!active()||epoch!==batchEpoch)return;
      for(const result of results)if(result.ok)selected.delete(result.card_id);
      if(bulkResults)bulkResults.innerHTML=renderWorkflowBatchResults(results,{action,total:items.length});
      if(action==='delete_grammar'){focusCard='';controller.setCardId('');}
      void onMutation();
    }finally{batchBusy=false;if(active()){syncSelection();void load(page);}}
  });
  host.addEventListener('keydown',event=>{
    const tab=event.target.closest('[data-workflow-stage-tab]');
    if(!tab||batchBusy||singleBusy||!['ArrowLeft','ArrowRight','Home','End'].includes(event.key))return;
    event.preventDefault();const tabs=[...tab.parentElement.querySelectorAll('[data-workflow-stage-tab]')];
    const index=event.key==='Home'?0:event.key==='End'?tabs.length-1:(tabs.indexOf(tab)+(event.key==='ArrowRight'?1:-1)+tabs.length)%tabs.length;
    tabs[index].click();tabs[index].focus();
  });
  host.addEventListener('click',async event=>{
    if(batchBusy||singleBusy)return;
    const entry=event.target.closest('[data-workflow-open]');if(entry){showCard(entry.dataset.workflowOpen);return;}
    const stageTab=event.target.closest('[data-workflow-stage-tab]');if(stageTab){const row=stageTab.closest('[data-workflow-card]');row.querySelectorAll('[data-workflow-stage]').forEach(stage=>{stage.open=stage.dataset.workflowStage===stageTab.dataset.workflowStageTab;});row.querySelectorAll('audio').forEach(audio=>audio.pause());syncStageTabs(row);return;}
    const pageButton=event.target.closest('[data-workflow-page]');if(pageButton&&!pageButton.disabled){searching=false;void load(Number(pageButton.dataset.workflowPage));return;}
    const button=event.target.closest('[data-workflow-action]');if(!button||button.disabled||!data)return;
    const item=data.items.find(row=>row.card_id===button.dataset.workflowActionCard);if(!item)return;
    clearTimeout(timer);singleBusy=true;syncSelection();button.disabled=true;try{await controller.action(item,button.dataset.workflowAction);}finally{singleBusy=false;syncSelection();if(button.isConnected)button.disabled=false;}
  });
  function routeChanged(){if(location.hash.split('?')[0]!=='#/textbooks')dispose();}
  function dispose(){disposed=true;clearTimeout(timer);controller.dispose();details.removeEventListener('toggle',toggled);window.removeEventListener('hashchange',routeChanged);}
  window.addEventListener('hashchange',routeChanged);
  if(details.open)toggled();
  return {dispose,bookId:book.id,capture:()=>active()?{page,view,cardId:activeCard,selected:[...selected.values()],openStages:[...captureOpen()],modeDrafts:captureModeDrafts(),query:details.querySelector('[data-workflow-search]')?.value||'',stageFilter:details.querySelector('[data-workflow-stage-filter]')?.value||'',positions:['.workflow-entries','.workflow-detail'].map(selector=>[selector,host.querySelector(selector)?.scrollTop||0])}:null};
}
