const esc=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const labels={ready:'已就绪',failed:'失败',waiting_review:'待审核',pending:'未开始',processing:'生成中',blocked:'已阻塞'};
export const WORKFLOW_VIEWS={all:'全部语法',issues:'有问题',pending_release:'待整体发布',published:'已发布'};
const validView=value=>Object.hasOwn(WORKFLOW_VIEWS,value)?value:'issues';
const allowedActions=new Set(['prepare','publish_grammar','unpublish_grammar','publish_card','retry_connection','publish_connection','retry_audio','resume']);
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
  if(!release?.managed)return '尚未整体管理';
  if(release.status==='published')return '已发布';
  if(['unpublished','suspended'].includes(release.status))return '已下架';
  if(['pending_release','ready'].includes(release.status))return release.live_version?'待整体发布，旧版本仍可学':'待整体发布';
  return release.live_version?'准备中，旧版本仍可学':'准备中';
}
const renderActions=(actions,item)=>(actions||[]).filter(action=>allowedActions.has(action.key)).map(action=>`<button type="button" data-workflow-action="${esc(action.key)}" data-workflow-action-card="${esc(item.card_id)}">${esc(action.label)}</button>`).join('');
export function renderGrammarWorkflowItem(book,item,returnTo) {
  const links=workflowLinks(book,item,returnTo);
  const versionNotes=[item.release?.live_version?`${['unpublished','suspended'].includes(item.release.status)?'已下架版本':'学习中版本'} ${Number(item.release.live_version)}`:'',item.release?.prepared_version?`本次准备版本 ${Number(item.release.prepared_version)}`:''].filter(Boolean).join(' · ');
  return `<article class="grammar-workflow-card${item.has_problem?' has-problems':''}" data-workflow-card="${esc(item.card_id)}" tabindex="-1"><header><div><h3 lang="ja">${esc(item.grammar)}</h3><p>${esc(item.source_label)}</p></div><strong class="workflow-completion">已就绪 ${Number(item.completed_stages)||0}/3</strong></header>
    <section class="grammar-release-panel" aria-label="整体发布状态"><div><strong class="grammar-release-status">${releaseLabel(item.release)}</strong>${item.release?.message?`<p>${esc(item.release.message)}</p>`:''}${versionNotes?`<small>${versionNotes}</small>`:''}</div><div class="grammar-release-actions">${renderActions(item.actions,item)}</div></section>
    <div class="workflow-stages" aria-label="语法生成流程">${(item.stages||[]).map(stage=>{
      const state=Object.hasOwn(labels,stage.status)?stage.status:'pending';
      return `<details class="workflow-stage workflow-stage--${state}" data-workflow-stage="${esc(stage.key)}"><summary><span>${esc(stage.label)}</span><strong>${esc(status(stage.status))}</strong></summary><div class="workflow-stage-content">
        ${stage.message?`<p>${esc(stage.message)}</p>`:''}${stage.errors?.length?`<ul class="workflow-errors">${stage.errors.map(error=>`<li>${esc(errorText(error))}</li>`).join('')}</ul>`:''}
        ${stage.items?.length?`<ul class="workflow-children">${stage.items.map(child=>`<li><div><strong>${stage.key==='connection'?`用法 ${Number(child.usage_index)+1}`:child.kind==='title'?'语法标题':`例句 ${Number(child.usage_index)+1}`}</strong><span class="workflow-child-status">${esc(status(child.status))}</span></div>${child.message?`<p>${esc(child.message)}</p>`:''}${stage.key==='connection'&&child.exercise_id?`<a href="${esc(exactExercise(links.connection,child.exercise_id))}">编辑本条接续练习</a>`:''}${stage.key==='audio'?`<a href="${esc(links.audio)}">查看／编辑本语法音频</a>`:''}</li>`).join('')}</ul>`:''}
        <div class="workflow-stage-actions">${stage.key==='card'?`<a href="${esc(links.card)}">编辑知识卡片</a>`:''}${stage.key==='audio'&&!stage.items?.length?`<a href="${esc(links.audio)}">查看／编辑本语法音频</a>`:''}${renderActions(stage.actions,item)}</div></div></details>`;
    }).join('')}</div><p class="workflow-item-notice" data-workflow-item-notice role="status"></p></article>`;
}
export function renderGrammarWorkflowPage(book,data,returnTo) {
  return `${data.material_issues?.length?`<section class="workflow-material-issues"><h3>尚未生成语法的材料问题</h3>${data.material_issues.map(issue=>`<article><strong>${esc(issue.filename)}</strong><span>${esc(status(issue.status))}</span><p>${esc(issue.message)}</p><a href="${esc(typeof issue.link==='string'&&/^#\/processing(?:\?|$)/.test(issue.link)?issue.link:`#/processing?q=${encodeURIComponent(issue.filename||'')}`)}">查看材料处理任务${issue.job_id?` #${esc(issue.job_id)}`:''}</a></article>`).join('')}</section>`:''}
    <div class="grammar-workflow-list">${(data.items||[]).map(item=>renderGrammarWorkflowItem(book,item,returnTo)).join('')||'<p class="empty">当前页没有语法记录。</p>'}</div>
    <nav class="workflow-pagination" aria-label="语法流程分页"><button type="button" data-workflow-page="${Number(data.page)-1}"${data.page<=1?' disabled':''}>上一页</button><span>共 ${Number(data.total)||0} 条语法 · 第 ${Number(data.page)||1}/${Number(data.pages)||1} 页</span><button type="button" data-workflow-page="${Number(data.page)+1}"${data.page>=data.pages?' disabled':''}>下一页</button></nav>`;
}
export function createWorkflowController({bookId,cardId='',view='issues',api,onData=()=>{},onItem=()=>{},onError=()=>{},isActive=()=>true}) {
  let generation=0,readGeneration=0,open=false,disposed=false,queuedPage=null,currentView=validView(view);
  const pending=new Set();
  const active=token=>!disposed&&open&&isActive()&&token===generation;
  const controller={
    setOpen(value){open=value;generation++;if(!value)queuedPage=null;},
    setCardId(value){cardId=value;},
    dispose(){disposed=true;generation++;},
    async load(page=1,view=currentView){
      if(disposed||!open)return null;
      currentView=validView(view);
      if(pending.size){queuedPage={page,view:currentView};return null;}
      queuedPage=null;
      const token=++generation,request=++readGeneration;
      try{const data=await api(`/api/textbooks/${encodeURIComponent(bookId)}/workflow-issues?page=${Number(page)||1}&page_size=10&view=${currentView}${cardId?'&card_id='+encodeURIComponent(cardId):''}`);if(!active(token)||request!==readGeneration)return null;onData(data);return data;}
      catch(error){if(active(token)&&request===readGeneration)onError(error);return null;}
    },
    async action(item,action){
      if(disposed||!open||pending.has(item.card_id)||!allowedActions.has(action))return null;
      pending.add(item.card_id);const token=generation;readGeneration++;
      try{const result=await api(`/api/textbooks/${encodeURIComponent(bookId)}/cards/${encodeURIComponent(item.card_id)}/workflow-action`,{method:'POST',body:JSON.stringify({action,expected_version:item.version_number})});if(!active(token))return null;onItem(result.item,result.message);return result;}
      catch(error){if(active(token))onError(error,item.card_id);return null;}
      finally{pending.delete(item.card_id);if(!pending.size&&queuedPage!==null&&!disposed&&open)void controller.load(queuedPage.page,queuedPage.view);}
    },
  };
  return controller;
}
export function mountGrammarWorkflow(details,book,api,{isActive=()=>true,returnTo=()=>location.hash,focusCard='',initialPage=1,initialView='issues',onStateChange=()=>{}}={}) {
  const host=details.querySelector('[data-workflow-content]'),notice=details.querySelector('[data-workflow-notice]');
  let data=null,timer,disposed=false,focused=false,lastOpen=null,searching=Boolean(focusCard),page=Number(initialPage)||1,view=validView(initialView);
  const active=()=>!disposed&&details.isConnected&&details.open&&isActive();
  const context=()=>{const value=safeWorkflowReturn(returnTo())||'#/textbooks';const query=new URLSearchParams(value.split('?')[1]||'');query.set('workflow_book',book.id);query.set('workflow_page',String(page));query.set('workflow_view',view);if(focusCard)query.set('workflow_card',focusCard);else query.delete('workflow_card');return '#/textbooks?'+query;};
  const syncContext=()=>{history.replaceState(null,'',location.pathname+location.search+context());onStateChange({bookId:book.id,page,view,cardId:focusCard});};
  const schedule=()=>{clearTimeout(timer);if(active()&&data?.has_running)timer=setTimeout(()=>{if(document.visibilityState==='hidden'){schedule();return;}void load(page);},3000);};
  function captureOpen(){return new Set([...host.querySelectorAll('[data-workflow-card]')].flatMap(row=>[...row.querySelectorAll('[data-workflow-stage][open]')].map(stage=>row.dataset.workflowCard+':'+stage.dataset.workflowStage)));}
  function restoreOpen(open){host.querySelectorAll('[data-workflow-card]').forEach(row=>row.querySelectorAll('[data-workflow-stage]').forEach(stage=>{stage.open=open.has(row.dataset.workflowCard+':'+stage.dataset.workflowStage);}));}
  function focus(){if(!focused&&focusCard){const row=[...host.querySelectorAll('[data-workflow-card]')].find(row=>row.dataset.workflowCard===focusCard);if(row){focused=true;searching=false;row.classList.add('is-workflow-target');row.querySelectorAll('[data-workflow-stage]').forEach(stage=>{stage.open=true;});row.scrollIntoView({block:'center',behavior:'smooth'});row.focus({preventScroll:true});}}}
  const controller=createWorkflowController({bookId:book.id,cardId:focusCard,view,api,isActive:active,onData:updated=>{
    const open=captureOpen(),scroll=window.scrollY;data=updated;page=updated.page;host.innerHTML=renderGrammarWorkflowPage(book,updated,context());restoreOpen(open);notice.textContent='';details.removeAttribute('aria-busy');syncContext();if(focused||!focusCard)window.scrollTo({top:scroll,behavior:'instant'});
    focus();if(searching&&!focused&&page<updated.pages){void load(page+1);return;}searching=false;schedule();
  },onItem:(item,message)=>{
    if(!item)return;details.removeAttribute('aria-busy');const open=captureOpen();const index=data.items.findIndex(row=>row.card_id===item.card_id);if(index<0)return;data.items[index]=item;
    const row=[...host.querySelectorAll('[data-workflow-card]')].find(row=>row.dataset.workflowCard===item.card_id);
    if(row){row.outerHTML=renderGrammarWorkflowItem(book,item,context());restoreOpen(open);const updated=[...host.querySelectorAll('[data-workflow-card]')].find(row=>row.dataset.workflowCard===item.card_id);updated.querySelector('[data-workflow-item-notice]').textContent=message||'流程状态已更新。';}
    data.has_running=data.items.some(row=>row.stages.some(stage=>stage.status==='processing'||stage.items?.some(child=>child.status==='processing')));schedule();
  },onError:(error,cardId)=>{
    details.removeAttribute('aria-busy');const row=cardId&&[...host.querySelectorAll('[data-workflow-card]')].find(row=>row.dataset.workflowCard===cardId);(row?.querySelector('[data-workflow-item-notice]')||notice).textContent='操作未完成：'+error.message;schedule();
  }});
  async function load(nextPage){clearTimeout(timer);if(!active())return;details.setAttribute('aria-busy','true');await controller.load(nextPage,view);}
  function toggled(){if(lastOpen===details.open)return;lastOpen=details.open;clearTimeout(timer);controller.setOpen(details.open);if(details.open){void load(page);}else details.removeAttribute('aria-busy');}
  details.addEventListener('toggle',toggled);
  const viewSelect=details.querySelector('[data-workflow-view]');
  if(viewSelect){viewSelect.value=view;viewSelect.addEventListener('change',()=>{view=validView(viewSelect.value);page=1;focusCard='';searching=false;controller.setCardId('');syncContext();void load(1);});}
  details.querySelector('[data-workflow-refresh]').addEventListener('click',()=>{searching=false;void load(page);});
  host.addEventListener('click',async event=>{
    const pageButton=event.target.closest('[data-workflow-page]');if(pageButton&&!pageButton.disabled){searching=false;void load(Number(pageButton.dataset.workflowPage));return;}
    const button=event.target.closest('[data-workflow-action]');if(!button||button.disabled||!data)return;
    const item=data.items.find(row=>row.card_id===button.dataset.workflowActionCard);if(!item)return;
    clearTimeout(timer);button.disabled=true;await controller.action(item,button.dataset.workflowAction);if(button.isConnected)button.disabled=false;
  });
  function routeChanged(){if(location.hash.split('?')[0]!=='#/textbooks')dispose();}
  function dispose(){disposed=true;clearTimeout(timer);controller.dispose();details.removeEventListener('toggle',toggled);window.removeEventListener('hashchange',routeChanged);}
  window.addEventListener('hashchange',routeChanged);
  if(details.open)toggled();
  return {dispose};
}
