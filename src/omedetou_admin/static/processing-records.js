const esc=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const STATES={input_review:'输入待核对',input_rejected:'输入未通过',processing:'正在处理',queued:'等待处理',parsing:'正在解析',generating:'Dify生成中',validating:'校验中',waiting_configuration:'等待服务配置',waiting_review:'待人工核对',completed:'知识卡已生成',ready:'全部就绪',failed:'处理失败',imported:'已导入',upload_failed:'上传失败',removed:'材料已移除',deleted:'批次已删除',empty:'暂无内容'};
const TYPES={ordinary_pdf:'普通PDF / Word / 图片',scanned_pdf:'扫描PDF',xmind:'XMind',json:'JSON导入',historical:'历史导入',upload:'上传记录'};
const option=(value,label,selected)=>`<option value="${esc(value)}"${value===selected?' selected':''}>${esc(label)}</option>`;
const userOptions=(data,selected)=>option('','全部用户',selected)+(data.users??[]).map(u=>option(u.id,u.email,selected)).join('');
const bookOptions=(data,selected)=>option('','全部教材',selected)+(data.books??[]).map(b=>option(b.id,b.title+(b.owner_email?` · ${b.owner_email}`:''),selected)).join('');

export function renderProcessingFilters(options={},filters={}) {
  const expanded=Boolean(filters.owner_user_id||filters.book_id||filters.document_type||(filters.page_size&&Number(filters.page_size)!==5));
  return `<form class="processing-record-filters" data-record-filters>
    <label>上传来源<select name="origin">${option('','全部来源',filters.origin??'')}${option('local','本地上传',filters.origin)}${option('user','用户上传',filters.origin)}</select></label>
    <label>处理状态<select name="status">${option('','全部状态',filters.status??'')}${Object.entries(STATES).filter(([key])=>!['queued','parsing','generating','validating','deleted'].includes(key)).map(([key,label])=>option(key,label,filters.status)).join('')}</select></label>
    <label class="record-search">搜索<input name="q" maxlength="512" value="${esc(filters.q)}" placeholder="文件、任务、教材或用户"></label>
    <details class="record-filter-more"${expanded?' open':''}><summary>更多筛选${expanded?' · 已设置':''}</summary><div>
    <label>用户<select name="owner_user_id">${userOptions(options,filters.owner_user_id??'')}</select></label>
    <label>教材<select name="book_id">${bookOptions(options,filters.book_id??'')}</select></label>
    <label>资料类型<select name="document_type">${option('','全部类型',filters.document_type??'')}${Object.entries(TYPES).map(([key,label])=>option(key,label,filters.document_type)).join('')}</select></label>
    <label>每页<select name="page_size">${[5,10,20].map(size=>option(String(size),`${size} 条`,String(filters.page_size||5))).join('')}</select></label></div></details>
    <button type="button" data-clear-record-filters>清除筛选</button>
  </form>`;
}

export function renderProcessingRecords(data) {
  return `<div class="processing-record-list">${(data.items??[]).map(row=>{
    const inactive=['removed','deleted'].includes(row.status),batches=row.batches??[];
    return `<article class="processing-record" data-record-id="${esc(row.id)}">
      <header><div><span class="record-origin">${row.origin==='user'?'用户上传':'本地上传'}</span><small>${esc(TYPES[row.document_type]??row.document_type)}${row.auto_complete?' · 一键完整流程':''}</small><h3>${esc(row.document_title)}</h3></div><span class="job-status status-${esc(row.status)}">${esc(STATES[row.status]??row.status)}</span></header>
      <p class="record-meta">${row.owner_user_id?`<span>用户：${esc(row.owner_email||row.owner_user_id)}</span>`:''}${row.book_title?`<span>教材：${esc(row.book_title)}</span>`:''}<time>${esc(String(row.created_at??'').replace('T',' ').slice(0,19))}</time>${row.source_id?`<span>文件 #${Number(row.source_id)}</span>`:''}${row.pdf_start?`<span>第 ${Number(row.pdf_start)}–${Number(row.pdf_end)} 页</span>`:''}${row.lesson?`<span>${esc(row.lesson)}</span>`:''}</p>
      ${row.filename&&row.filename!==row.document_title?`<p class="record-filename">${esc(row.filename)}</p>`:''}
      ${row.full_workflow?`<div class="record-progress-metrics"><span>知识卡 <strong>${Number(row.full_workflow.card_count)||0}</strong></span><span>接续 <strong>${Number(row.full_workflow.connection_count)||0}</strong></span><span>音频 <strong>${Number(row.full_workflow.audio_count)||0}/${Number(row.full_workflow.audio_total)||0}</strong></span></div>`:''}
      ${!inactive&&(row.error_summary||row.full_workflow?.message)?`<p class="record-message record-message--${row.error_summary||['failed','input_rejected','upload_failed'].includes(row.status)?'error':'info'}">${esc(row.error_summary||row.full_workflow.message)}</p>`:''}
      ${row.can_review_input?`<div class="record-input-review"><strong>请先核对材料内容</strong><a href="/api/processing-jobs/${Number(row.job_id)}/artifacts/intermediate" target="_blank" rel="noopener">查看识别原文</a><small>确认原文与日语语法相关后继续，将复用已识别文字。</small><div><button type="button" data-input-review="allow" data-job-id="${Number(row.job_id)}">确认是语法材料，继续</button><button type="button" class="danger" data-input-review="reject" data-job-id="${Number(row.job_id)}">拒绝材料</button></div></div>`:''}
      ${batches.map(batch=>`<div class="record-batch"><span>批次 #${Number(batch.id)} · ${Number(batch.card_count)||0} 张卡 · ${Number(batch.issue_count)||0} 项问题${batch.deleted?' · 已删除':''}</span><div>${!batch.deleted?`<a href="#/cards?batch=${Number(batch.id)}${row.book_scope?'&book='+encodeURIComponent(row.book_scope):''}">查看／修改卡片</a>${row.origin==='local'&&!inactive?`<button type="button" class="danger" data-delete-record-batch="${Number(batch.id)}"${row.busy?' disabled':''}>删除本批</button>`:''}`:''}</div></div>`).join('')}
      <div class="record-actions">${!inactive&&row.can_retry?`<button type="button" data-record-retry="${Number(row.job_id)}">从失败步骤重试</button>`:''}${!inactive&&row.can_resume?`<button type="button" data-record-resume="${esc(row.book_id)}">恢复完整流程</button><small>仅补做未完成阶段，保留成功内容</small>`:''}${!inactive&&row.origin==='user'&&row.material?`<button type="button" class="danger" data-remove-material="${esc(row.id)}"${row.busy?' disabled':''}>移除材料</button>`:''}</div>
    </article>`;
  }).join('')||'<p class="empty">没有符合筛选条件的记录。</p>'}</div><nav class="record-pagination" aria-label="任务记录分页"><button type="button" data-record-page="${data.page-1}"${data.page<=1?' disabled':''}>上一页</button><span>共 ${Number(data.total)||0} 条 · 第 ${Number(data.page)||1}/${Number(data.pages)||1} 页</span><button type="button" data-record-page="${data.page+1}"${data.page>=data.pages?' disabled':''}>下一页</button></nav>`;
}

export function createRecordsLoader({api,onData,onError,isActive=()=>true}) {
  let generation=0;
  return {invalidate(){generation++;},async load(filters={}){
    const current=++generation,query=new URLSearchParams();
    for(const [key,value] of Object.entries(filters))if(value!==''&&value!=null)query.set(key,String(value));
    try {const data=await api('/api/processing-records?'+query);if(current!==generation||!isActive())return null;onData(data);return data;}
    catch(error){if(current===generation&&isActive())onError(error);return null;}
  }};
}

export function mountProcessingRecords(host,api) {
  let disposed=false,pollTimer,searchTimer,mutating=false,data=null,optionsKey='',paintedKey='';
  const allowed=['origin','owner_user_id','book_id','status','document_type','q','page','page_size'];
  const initial=new URLSearchParams(location.hash.split('?')[1]??'');
  let filters={page_size:5,...Object.fromEntries(allowed.filter(k=>initial.has(k)).map(k=>[k,initial.get(k)]))};
  const active=()=>!disposed&&host.isConnected;
  host.innerHTML=`<div class="record-heading"><h2>任务与导入记录</h2><button type="button" data-refresh-records>刷新状态</button></div><div data-record-filter-host></div><p data-record-notice role="status"></p><div data-record-list-host><p>正在加载记录…</p></div>`;
  const filterHost=host.querySelector('[data-record-filter-host]'),list=host.querySelector('[data-record-list-host]'),notice=host.querySelector('[data-record-notice]');
  const url=()=>{const query=new URLSearchParams();if(initial.get('target_book_id'))query.set('target_book_id',initial.get('target_book_id'));for(const [key,value]of Object.entries(filters))if(value)query.set(key,value);history.replaceState(null,'',location.pathname+location.search+'#/processing'+(query.size?'?'+query:''));};
  const schedule=()=>{clearTimeout(pollTimer);if(active()&&data?.has_running)pollTimer=setTimeout(()=>{if(document.visibilityState==='hidden'){schedule();return;}void refresh();},3000);};
  const loader=createRecordsLoader({api,isActive:active,onError:error=>{host.removeAttribute('aria-busy');notice.textContent='记录加载失败：'+error.message; schedule();},onData:updated=>{
    data=updated;host.removeAttribute('aria-busy');filters.page=updated.page;
    if(!filterHost.firstElementChild){filterHost.innerHTML=renderProcessingFilters(updated.options,filters);bindFilters();}
    else if(optionsKey!==JSON.stringify(updated.options)){
      for(const [name,render] of [['owner_user_id',userOptions],['book_id',bookOptions]]){const select=filterHost.querySelector(`[name="${name}"]`);const value=select.value;select.innerHTML=render(updated.options,value);}
    }
    optionsKey=JSON.stringify(updated.options);const key=JSON.stringify(filters),scroll=key===paintedKey?(list.querySelector('.processing-record-list')?.scrollTop||0):0;list.innerHTML=renderProcessingRecords(updated);list.querySelector('.processing-record-list').scrollTop=scroll;paintedKey=key;url();schedule();
  }});
  async function refresh(){clearTimeout(pollTimer);if(!active()||mutating)return;host.setAttribute('aria-busy','true');await loader.load({...filters});}
  function changed(){filters={...Object.fromEntries(new FormData(filterHost.querySelector('form'))),page:1};const extra=filterHost.querySelector('.record-filter-more>summary');if(extra)extra.textContent='更多筛选'+(filters.owner_user_id||filters.book_id||filters.document_type||Number(filters.page_size)!==5?' · 已设置':'');url();void refresh();}
  function bindFilters(){
    const form=filterHost.querySelector('form');form.addEventListener('submit',e=>{e.preventDefault();clearTimeout(searchTimer);changed();});
    form.addEventListener('change',event=>{clearTimeout(searchTimer);if(['origin','owner_user_id'].includes(event.target.name)){if(event.target.name==='origin')form.elements.owner_user_id.value='';form.elements.book_id.value='';}changed();});
    form.elements.q.addEventListener('input',()=>{clearTimeout(searchTimer);searchTimer=setTimeout(changed,250);});
    form.querySelector('[data-clear-record-filters]').onclick=()=>{form.reset();for(const input of form.querySelectorAll('input,select'))input.value=input.name==='page_size'?'5':'';changed();};
  }
  host.querySelector('[data-refresh-records]').onclick=()=>{clearTimeout(searchTimer);if(filterHost.firstElementChild){const values=Object.fromEntries(new FormData(filterHost.querySelector('form')));if(Object.entries(values).some(([key,value])=>String(filters[key]??'')!==String(value)))filters={...values,page:1};url();}void refresh();};
  list.addEventListener('click',async event=>{
    const button=event.target.closest('button');if(!button||button.disabled||mutating)return;
    if(button.dataset.recordPage){filters.page=Number(button.dataset.recordPage);url();void refresh();return;}
    let path,options={method:'POST'},success='已提交恢复任务。';
    if(button.dataset.inputReview){
      const row=data.items.find(r=>r.job_id===Number(button.dataset.jobId));if(!row?.can_review_input)return;
      path=`/api/processing-jobs/${row.job_id}/input-review`;
      options={method:'POST',body:JSON.stringify({decision:button.dataset.inputReview,source_sha256:row.input_check.source_sha256})};
      success=button.dataset.inputReview==='allow'?'输入核对已通过，将复用识别文字继续生成。':'材料已拒绝，后续生成已停止。';
    }else if(button.dataset.recordRetry)path=`/api/processing-jobs/${encodeURIComponent(button.dataset.recordRetry)}/retry`;
    else if(button.dataset.recordResume)path=`/api/textbooks/${encodeURIComponent(button.dataset.recordResume)}/retry`;
    else if(button.dataset.deleteRecordBatch){
      if(!confirm('确定删除本批生成的卡片、接续和音频记录吗？删除前会备份，原始资料和其它批次保留。'))return;
      path=`/api/import-batches/${encodeURIComponent(button.dataset.deleteRecordBatch)}`;options={method:'DELETE'};success='批次内容已删除并备份，原始资料保留。';
    }else if(button.dataset.removeMaterial){
      const row=data.items.find(r=>r.id===button.dataset.removeMaterial);if(!row?.material)return;
      if(!confirm(`移除用户 ${row.owner_email||row.owner_user_id} 的材料“${row.filename}”及其学习入口？会先备份，已有学习历史和原始资料保留。`))return;
      path=`/api/textbooks/${encodeURIComponent(row.book_id)}/materials/${encodeURIComponent(row.material.id)}`;
      options={method:'DELETE',body:JSON.stringify({expected_version:row.material.version})};success='用户材料已移除并备份，学习历史保留。';
    }else return;
    mutating=true;loader.invalidate();clearTimeout(pollTimer);button.disabled=true;notice.textContent='正在处理…';
    try{await api(path,options);if(active())notice.textContent=success;}
    catch(error){if(active())notice.textContent='操作失败：'+error.message;}
    finally{mutating=false;if(active())await refresh();}
  });
  void refresh();
  return {dispose(){disposed=true;clearTimeout(pollTimer);clearTimeout(searchTimer);loader.invalidate();}};
}
