import { mountGrammarWorkflow, WORKFLOW_VIEWS } from './grammar-workflow-ui.js?v=20261111-card-three-columns';
const esc = value => String(value ?? '').replace(/[&<>"']/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;', "'": '&#39;' }[c]));
const LEVELS = ['N1', 'N2', 'N3', 'N4', 'N5'];
const statuses = { ready: '生产就绪', processing: '正在处理', waiting_configuration: '等待配置解析服务', waiting_review: '待审核', failed: '处理失败', empty: '待上传内容' };
const option=(value,label,selected)=>`<option value="${esc(value)}"${String(value)===String(selected)?' selected':''}>${esc(label)}</option>`;
const fields = book => `<label>教材简介<textarea name="description" maxlength="1000" rows="3">${esc(book.description)}</textarea></label>${book.custom?'<p class="textbook-level-note">等级由用户上传材料的归档等级汇总。</p>':`<fieldset class="textbook-levels"><legend>语法覆盖范围</legend>${LEVELS.map(level => `<label><input type="checkbox" name="levels" value="${level}" ${(book.levels ?? []).includes(level) ? 'checked' : ''}>${level}</label>`).join('')}</fieldset>`}<label>封面颜色<input name="color" type="color" value="${/^#[0-9a-f]{6}$/i.test(book.color) ? book.color : '#687e87'}"></label>`;
export function filterTextbooks(items,filters={}) {
  const query=String(filters.q||'').trim().toLocaleLowerCase();
  return items.filter(book=>(!filters.kind||(filters.kind==='user'?book.custom:!book.custom))&&(!filters.owner_user_id||book.owner_user_id===filters.owner_user_id)&&(!filters.status||book.status===filters.status)&&(!filters.listing||(!book.custom&&(filters.listing==='listed'?(book.listed!==false):book.listed===false)))&&(!query||[book.title,book.owner_email,book.owner_user_id].join(' ').toLocaleLowerCase().includes(query)));
}
export function paginateTextbooks(items,page=1,pageSize=5) {
  const size=[1,5,10,20].includes(Number(pageSize))?Number(pageSize):5;
  const pages=Math.max(1,Math.ceil(items.length/size));page=Math.max(1,Math.min(pages,Number(page)||1));
  return {items:items.slice((page-1)*size,page*size),page,pages,total:items.length,page_size:size};
}
function informationPanel(book) {
  const info=book.management_summary;
  const count=value=>Number.isInteger(value)&&value>=0?value:'—';
  const metrics=[
    ['语法条目',count(info?.card_total),'条',`已核验 ${count(info?.published_cards)} 张`],
    ['接续练习',count(info?.connection_total),'道',`生产就绪 ${count(info?.published_connections)} 道`],
    ['卡片音频',`${count(info?.audio_published)} / ${count(info?.audio_total)}`,'条',`生产就绪 / 应生成 · 失败 ${count(info?.audio_failed)} 条`],
    ['学习端已发布',count(info?.released_cards),'条语法',`待发布新版本 ${count(info?.pending_release_cards)} 条`],
    ['存在问题',count(info?.problem_cards),'条语法','卡片、接续或音频异常'],
    ['待校验',count(info?.review_cards),'张','含修改后待校验'],
    ['待补接续',count(info?.missing_connections),'道','按已发布语法用法统计'],
  ];
  return `<dl class="textbook-information" aria-label="${esc(book.title)}的教材信息">${metrics.map(([title,value,unit,note])=>`<div${title==='存在问题'&&info?.problem_cards>0?' class="has-problems"':''}><dt>${title}</dt><dd><strong>${value}</strong><span>${unit}</span></dd><small>${note}</small></div>`).join('')}</dl>`;
}
export function renderTextbookManagement(data,state={}) {
  const all=data.items??[],page=paginateTextbooks(filterTextbooks(all,state),state.page,state.page_size);
  const current=page.items.some(book=>book.id===state.workflow_book)?state.workflow_book:page.items[0]?.id;
  const users=[...new Map(all.filter(b=>b.owner_user_id).map(b=>[b.owner_user_id,b.owner_email||b.owner_user_id])).entries()];
  return `<div class="textbook-workspace"><header class="textbook-directory-header"><div><h1>教材管理</h1><p>选择教材与语法，集中管理内容和生成流程。</p></div><details class="textbook-filter-popover"><summary>筛选教材</summary><form class="textbook-directory-filters" data-textbook-filters><label>分类<select name="kind">${option('','全部教材',state.kind)}${option('public','公共教材',state.kind)}${option('user','用户教材',state.kind)}</select></label><label>所属用户<select name="owner_user_id">${option('','全部用户',state.owner_user_id)}${users.map(([id,email])=>option(id,email,state.owner_user_id)).join('')}</select></label><label>教材状态<select name="status">${option('','全部状态',state.status)}${Object.entries(statuses).map(([id,title])=>option(id,title,state.status)).join('')}</select></label><label>上架状态<select name="listing">${option('','全部上架状态',state.listing)}${option('listed','已上架',state.listing)}${option('unlisted','未上架',state.listing)}</select></label><label>搜索<input name="q" value="${esc(state.q)}" placeholder="教材名称或用户" maxlength="512"></label><label>每页<select name="page_size">${[5,10,20].map(size=>option(size,`${size} 本`,state.page_size||5)).join('')}</select></label><button type="submit">筛选</button><button type="button" data-clear-textbooks>清除</button></form></details></header>
  <div class="textbook-tab-strip" role="tablist" aria-label="选择教材">${page.items.map(book=>`<button type="button" role="tab" data-textbook-tab="${esc(book.id)}" aria-selected="${book.id===current}" aria-controls="textbook-panel-${esc(book.id)}"><span>${esc(book.title)}</span><small>${book.custom?'用户教材':'公共教材'} · ${Number(book.total)||0} 条</small></button>`).join('')||'<p class="empty">没有符合条件的教材。</p>'}</div>
  <section class="textbook-directory-list">${page.items.map(book=>`<article class="textbook-directory-row" role="tabpanel" id="textbook-panel-${esc(book.id)}" data-textbook-panel="${esc(book.id)}"${book.id===current?'':' hidden'}><header><div class="textbook-directory-title"><span class="textbook-color" style="background:${/^#[0-9a-f]{6}$/i.test(book.color)?book.color:'#687e87'}" aria-hidden="true"></span><div><h2>${esc(book.title)}</h2><p>${book.custom?`用户教材 · 仅本人可见 · ${esc(book.owner_email||book.owner_user_id||book.owner_id)}`:'公共教材'} · ${esc((book.levels??[]).join(' / ')||'无等级')} · <span data-textbook-count>${Number(book.total)||0} 个语法</span></p></div></div><div class="textbook-publication"><span class="status status-${esc(book.status)}">${esc(statuses[book.status]||book.status||'待上传内容')}</span>${book.custom?'':`<span class="textbook-listing-state">${book.listed===false?'未上架':'已上架'}</span><button type="button" data-textbook-listing="${esc(book.id)}" data-listed="${book.listed===false?'true':'false'}">${book.listed===false?'上架教材':'下架教材'}</button><span data-listing-notice="${esc(book.id)}" role="status"></span>`}</div></header>
  <details class="textbook-overview"><summary>教材概况</summary>${informationPanel(book)}</details>
  <section class="textbook-grammar-workflow" data-grammar-workflow="${esc(book.id)}"><div class="workflow-toolbar" aria-label="语法筛选与批量管理"><h2>语法管理与流程</h2><label>语法范围<select data-workflow-view>${Object.entries(WORKFLOW_VIEWS).map(([key,label])=>option(key,label,state.workflow_book===book.id?state.workflow_view||'issues':'issues')).join('')}</select></label><label>搜索<input data-workflow-search placeholder="语法或材料名称" maxlength="512"></label><label>未就绪环节<select data-workflow-stage-filter><option value="">全部环节</option><option value="card">知识卡片</option><option value="connection">接续练习</option><option value="audio">默认音频</option></select></label><button type="button" data-workflow-filter>筛选</button><div class="workflow-bulk-controls"><label><input type="checkbox" data-workflow-select-page>本页全选</label><span data-workflow-selected>已选 0 条</span><button type="button" data-workflow-clear-selection>清空选择</button><select data-workflow-bulk-action aria-label="批量管理操作"><option value="publish_basic">发布卡片、含义与音频</option><option value="publish_cards_only">发布卡片与音频（不含练习）</option><option value="retry_connection">只生成未完成接续</option><option value="retry_audio">校验卡片并补齐音频</option><option value="prepare">一站式生成（可选）</option><option value="publish_grammar">发布已准备内容</option><option value="store_grammar">放入仓库</option><option value="delete_grammar">删除语法</option></select><button type="button" data-workflow-bulk-run disabled>批量执行</button></div><button type="button" data-workflow-refresh>刷新流程</button></div><p data-workflow-notice role="status"></p><div data-workflow-bulk-results role="status"></div><div data-workflow-content><p class="empty">正在加载语法流程…</p></div></section>
  <details class="textbook-metadata"><summary>编辑信息</summary><form data-textbook-edit="${esc(book.id)}">${fields(book)}<button type="submit">保存教材信息</button><p role="status"></p></form></details></article>`).join('')||'<p class="empty">没有符合条件的教材。</p>'}</section><nav class="record-pagination" aria-label="教材分页"><button type="button" data-textbook-page="${page.page-1}" ${page.page<=1?'disabled':''}>上一页</button><span>共 ${page.total} 本 · 第 ${page.page}/${page.pages} 页</span><button type="button" data-textbook-page="${page.page+1}" ${page.page>=page.pages?'disabled':''}>下一页</button></nav></div>`;
}
let mountGeneration=0;
export async function mountTextbookManagement(root,api) {
  const generation=++mountGeneration;
  const active=()=>generation===mountGeneration&&location.hash.split('?')[0]==='#/textbooks';
  const initial=new URLSearchParams(location.hash.split('?')[1]||'');
  let state=Object.fromEntries(['kind','owner_user_id','status','listing','q','page','page_size','workflow_book','workflow_card','workflow_page','workflow_view'].filter(k=>initial.has(k)).map(k=>[k,initial.get(k)]));
  const data=await api('/api/textbooks');if(!active())return;
  const listingPending=new Set();
  const pending=new Set(),drafts=new Map(),metadataOpen=new Set(),workflowOpen=new Set(),workflowStates=new Map();let workbenches=[];
  if(state.workflow_book){const visible=filterTextbooks(data.items,state),index=visible.findIndex(book=>book.id===state.workflow_book);if(index>=0)state.page=Math.floor(index/(Number(state.page_size)||5))+1;workflowOpen.add(state.workflow_book);}
  function captureDrafts(){root.querySelectorAll('[data-textbook-edit]').forEach(editor=>{const values=new FormData(editor),id=editor.dataset.textbookEdit;if(!pending.has(id))drafts.set(id,{description:values.get('description'),color:values.get('color'),levels:values.getAll('levels')});if(editor.closest('details').open)metadataOpen.add(id);else metadataOpen.delete(id);});root.querySelectorAll('[data-grammar-workflow]').forEach(details=>{if(details.open)workflowOpen.add(details.dataset.grammarWorkflow);else workflowOpen.delete(details.dataset.grammarWorkflow);});}
  function paint(){
    if(!active())return;
    const filterOpen=root.querySelector('.textbook-filter-popover')?.open;
    captureDrafts();workbenches.forEach(view=>{const saved=view.capture();if(saved)workflowStates.set(view.bookId,{...workflowStates.get(view.bookId),...saved});view.dispose();});workbenches=[];
    state.page=paginateTextbooks(filterTextbooks(data.items,state),state.page,state.page_size).page;
    const visible=paginateTextbooks(filterTextbooks(data.items,state),state.page,state.page_size).items;
    if(!state.workflow_view)state.workflow_view='all';
    if(!visible.some(book=>book.id===state.workflow_book)){
      state.workflow_book=visible[0]?.id||'';delete state.workflow_card;delete state.workflow_page;
    }
    workflowOpen.clear();if(state.workflow_book)workflowOpen.add(state.workflow_book);
    const params=new URLSearchParams(Object.entries(state).filter(([,v])=>v));history.replaceState(null,'',location.pathname+location.search+'#/textbooks'+(params.size?'?'+params:''));
    root.innerHTML=renderTextbookManagement(data,state);
    if(filterOpen)root.querySelector('.textbook-filter-popover').open=true;
    root.querySelectorAll('[data-textbook-tab]').forEach(button=>{
      button.onclick=()=>{if(state.workflow_book===button.dataset.textbookTab)return;state.workflow_book=button.dataset.textbookTab;delete state.workflow_card;delete state.workflow_page;paint();};
      button.onkeydown=event=>{if(!['ArrowLeft','ArrowRight','Home','End'].includes(event.key))return;event.preventDefault();const tabs=[...root.querySelectorAll('[data-textbook-tab]')];let index=tabs.indexOf(button);index=event.key==='Home'?0:event.key==='End'?tabs.length-1:(index+(event.key==='ArrowRight'?1:-1)+tabs.length)%tabs.length;tabs[index].click();root.querySelector(`[data-textbook-tab="${CSS.escape(tabs[index].dataset.textbookTab)}"]`)?.focus();};
    });
    root.querySelectorAll('[data-textbook-edit]').forEach(editor=>{const id=editor.dataset.textbookEdit,draft=drafts.get(id);if(draft){editor.elements.description.value=draft.description;editor.elements.color.value=draft.color;editor.querySelectorAll('[name="levels"]').forEach(input=>input.checked=draft.levels.includes(input.value));}editor.closest('details').open=metadataOpen.has(id);});
    root.querySelectorAll('[data-grammar-workflow]').forEach(details=>{const id=details.dataset.grammarWorkflow,book=data.items.find(book=>book.id===id),saved=workflowStates.get(id);details.open=workflowOpen.has(id);workbenches.push(mountGrammarWorkflow(details,book,api,{isActive:active,returnTo:()=>location.hash,focusCard:saved?.cardId??(state.workflow_book===id?state.workflow_card:''),initialPage:saved?.page??(state.workflow_book===id?state.workflow_page:1),initialView:saved?.view??(state.workflow_book===id?state.workflow_view:'issues'),initialState:saved?.openStages?saved:null,onMutation:async()=>{try{const latest=await api('/api/textbooks');if(!active())return;const updated=latest.items.find(item=>item.id===id);if(!updated)return;Object.assign(book,updated);const row=details.closest('.textbook-directory-row');row.querySelector('.textbook-information').outerHTML=informationPanel(updated);row.querySelector('[data-textbook-count]').textContent=`${Number(updated.total)||0} 个语法`;}catch{}},onStateChange:value=>{workflowStates.set(id,value);state.workflow_book=id;state.workflow_page=value.page;state.workflow_view=value.view;if(value.cardId)state.workflow_card=value.cardId;else delete state.workflow_card;}}));});
    root.querySelectorAll('[data-textbook-edit]').forEach(editor=>{if(pending.has(editor.dataset.textbookEdit)){editor.querySelectorAll('input,textarea,button').forEach(control=>control.disabled=true);editor.querySelector('[role="status"]').textContent='正在保存…';}});
    root.querySelectorAll('[data-textbook-listing]').forEach(button=>{
      const id=button.dataset.textbookListing;
      button.disabled=listingPending.has(id);
      button.onclick=async()=>{
        if(listingPending.has(id))return;
        listingPending.add(id);button.disabled=true;
        const notice=button.closest('.textbook-publication').querySelector('[data-listing-notice]');
        notice.textContent='正在更新…';
        try{
          const result=await api(`/api/textbooks/${encodeURIComponent(id)}/listing`,{method:'PUT',body:JSON.stringify({listed:button.dataset.listed==='true'})});
          Object.assign(data.items.find(book=>book.id===id),result.item);
          if(active())paint();
        }catch(error){if(button.isConnected)notice.textContent=error.message;}
        finally{listingPending.delete(id);if(active())root.querySelectorAll('[data-textbook-listing]').forEach(current=>current.disabled=listingPending.has(current.dataset.textbookListing));}
      };
    });
    const form=root.querySelector('[data-textbook-filters]');
    const change=()=>{state={...state,...Object.fromEntries(new FormData(form)),page:1};paint();};
    form.onsubmit=event=>{event.preventDefault();form.closest('details').open=false;change();};
    form.querySelectorAll('select').forEach(input=>input.onchange=change);
    root.querySelector('[data-clear-textbooks]').onclick=()=>{form.closest('details').open=false;state={};paint();};
    root.querySelectorAll('[data-textbook-page]').forEach(button=>button.onclick=()=>{state.page=Number(button.dataset.textbookPage);paint();});
    root.querySelectorAll('[data-textbook-edit]').forEach(editor=>editor.onsubmit=async event=>{
      event.preventDefault();const values=new FormData(editor),id=editor.dataset.textbookEdit,book=data.items.find(b=>b.id===id);
      if(pending.has(id))return;drafts.set(id,{description:values.get('description'),color:values.get('color'),levels:values.getAll('levels')});pending.add(id);
      const payload={description:values.get('description'),color:values.get('color')};if(!book.custom)payload.levels=values.getAll('levels');
      const controls=[...editor.querySelectorAll('input,textarea,button')];controls.forEach(control=>control.disabled=true);
      const message=editor.querySelector('[role="status"]');message.textContent='正在保存…';
      try{const result=await api(`/api/textbooks/${encodeURIComponent(id)}`,{method:'PATCH',body:JSON.stringify(payload)});if(!active())return;Object.assign(book,result.item);drafts.delete(id);if(!editor.isConnected){const current=root.querySelector(`[data-textbook-edit="${CSS.escape(id)}"]`);if(current){current.elements.description.value=book.description||'';current.elements.color.value=book.color;current.querySelectorAll('[name="levels"]').forEach(input=>input.checked=(book.levels||[]).includes(input.value));}return;}if(editor.isConnected){message.textContent='教材信息已保存。';controls.forEach(control=>control.disabled=false);}}
      catch(error){if(editor.isConnected){message.textContent=error.message;controls.forEach(control=>control.disabled=false);}}
      finally{pending.delete(id);if(active()){const current=root.querySelector(`[data-textbook-edit="${CSS.escape(id)}"]`);if(current&&current!==editor){current.querySelectorAll('input,textarea,button').forEach(control=>control.disabled=false);current.querySelector('[role="status"]').textContent='';}}}
    });
  }
  paint();
}
