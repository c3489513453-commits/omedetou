const esc=value=>String(value??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const modes=[['cards','卡片学习'],['meaning','含义练习'],['connection','接续练习']];
export function renderWorkflowModes(item){
 const selected=new Set(item.learning_modes||modes.map(([key])=>key));
 return `<div class="workflow-learning-modes" data-workflow-modes role="group" aria-label="开放学习类型"><div class="workflow-mode-options">${modes.map(([key,label])=>`<label><input type="checkbox" data-workflow-mode="${key}"${selected.has(key)?' checked':''}>${label}</label>`).join('')}<button type="button" data-resource-operation="modes" data-resource-card="${esc(item.card_id)}">保存设置</button></div></div>`;
}
export function renderResourceControls(stage,item){
 if(stage.key==='card')return `<div class="workflow-card-preview">${(item.card_preview?.usages||[]).map((usage,index)=>`<section><strong>用法 ${index+1}</strong><p>${esc(usage.meaning)}</p><p>接续：${esc(usage.connection||'原文未提供')}</p>${usage.example?.ja?`<p lang="ja">${esc(usage.example.ja)}</p><p>${esc(usage.example.zh)}</p>`:''}</section>`).join('')}</div><p>含义练习由卡片含义组合选项，不需要单独调用 Dify。</p><button type="button" data-resource-operation="card" data-resource-card="${esc(item.card_id)}">重新校验卡片</button><button type="button" data-resource-operation="both" data-resource-card="${esc(item.card_id)}">重新生成接续和音频</button>`;
 if(stage.key==='connection')return `${(stage.items||[]).filter(child=>child.preview).map(child=>{const q=child.preview.question||{};return `<section class="workflow-exercise-preview"><strong>用法 ${Number(child.usage_index)+1}</strong><p>${esc(q.sentence_before||'')}［${esc(q.answer_surface||'')}］${esc(q.sentence_after||'')}</p><p>${esc(q.translation_zh||q.question_translation_zh||child.preview.question_translation_zh||'')}</p><p>${(q.options||child.preview.options||[]).map(value=>esc(typeof value==='string'?value:value.text||value.surface||'')).join(' ／ ')}</p></section>`;}).join('')}<button type="button" data-resource-operation="connection" data-resource-card="${esc(item.card_id)}">重新生成接续</button>`;
 return `<div class="workflow-voice-controls"><label>生成声音<select data-resource-voice="${esc(item.card_id)}"><option value="">展开后加载可用声音</option></select></label><button type="button" data-resource-operation="audio" data-resource-card="${esc(item.card_id)}">重新生成</button></div>${(stage.items||[]).map(child=>`<section class="workflow-audio-preview"><p>${esc(child.text||'')}</p>${child.preview_url?`<audio aria-label="试听音频" controls preload="none" src="${esc(child.preview_url)}"></audio>`:'<small>暂无可试听文件</small>'}</section>`).join('')}`;
}

export function bindWorkflowResources(host,{api,book,getItem,onResult,onError}){
 let voicesPromise=null;const busy=new Set(),voiceChoices=new Map();
 async function voices(row){
  const select=row.querySelector('[data-resource-voice]');if(!select||select.dataset.loaded)return;
  try{
   const data=await (voicesPromise??=api('/api/audio/voices'));
   if(!select.isConnected)return;
   const item=getItem(row.dataset.workflowCard);const current=voiceChoices.get(row.dataset.workflowCard)??item?.stages?.find(stage=>stage.key==='audio')?.items?.find(asset=>asset.style_id!=null)?.style_id;
   select.innerHTML=data.items.map(voice=>`<option value="${Number(voice.style_id)}"${voice.style_id===current?' selected':''}>${esc(voice.voice_name||voice.speaker_name||voice.name||'声音')} ${esc(voice.style_name||'')}</option>`).join('');
   select.dataset.loaded='true';
  }catch(error){voicesPromise=null;select.innerHTML='<option value="">声音加载失败，收起后重试</option>';onError(error);}
 }
 host.addEventListener('change',event=>{if(event.target.matches('[data-workflow-mode]')){
   const panel=event.target.closest('[data-workflow-modes]'),row=panel.closest('[data-workflow-card]'),item=getItem(row.dataset.workflowCard);
   panel.dataset.dirty='true';
  }if(event.target.matches('[data-resource-voice]'))voiceChoices.set(event.target.dataset.resourceVoice,Number(event.target.value));});
 host.addEventListener('toggle',event=>{if(event.target.matches('[data-workflow-stage="audio"]')&&event.target.open)void voices(event.target.closest('[data-workflow-card]'));},true);
 host.addEventListener('click',async event=>{
  const button=event.target.closest('[data-resource-operation]');if(!button)return;
  event.preventDefault();event.stopPropagation();const id=button.dataset.resourceCard;if(busy.has(id))return;
  const item=getItem(id);if(!item)return;
  const operation=button.dataset.resourceOperation,row=button.closest('[data-workflow-card]');
  if(operation==='audio'||operation==='both')await voices(row);
  if(busy.has(id)||!row.isConnected)return;
  const style=row.querySelector('[data-resource-voice]')?.value;
  if((operation==='audio'||operation==='both')&&!style){onError(new Error('请先展开音频面板并选择可用声音'));return;}
  busy.add(id);row.querySelectorAll('[data-resource-operation]').forEach(control=>control.disabled=true);
  try{
   let result;
   if(operation==='modes')result=await api(`/api/textbooks/${encodeURIComponent(book.id)}/cards/${encodeURIComponent(id)}/learning-modes`,{method:'PUT',body:JSON.stringify({expected_version:item.version_number,learning_modes:[...row.querySelectorAll('[data-workflow-mode]:checked')].map(input=>input.dataset.workflowMode)})});
   else if(operation==='card')result=await api(`/api/cards/${encodeURIComponent(id)}/review-only`,{method:'POST',body:JSON.stringify({expected_version:item.version_number})});
   else result=await api(`/api/textbooks/${encodeURIComponent(book.id)}/cards/${encodeURIComponent(id)}/regenerate`,{method:'POST',body:JSON.stringify({expected_version:item.version_number,parts:operation==='both'?['connection','audio']:[operation],...(style?{style_id:Number(style)}:{})})});
   if(operation==='modes')delete row.querySelector('[data-workflow-modes]').dataset.dirty;
   await onResult(result.message||'卡片校验完成，未生成其它内容',operation);
  }catch(error){onError(error);}finally{busy.delete(id);row.querySelectorAll('[data-resource-operation]').forEach(control=>control.disabled=false);}
 });
 return {
  capture:()=>[...host.querySelectorAll('[data-workflow-modes]')].filter(panel=>panel.dataset.dirty==='true').map(panel=>({id:panel.closest('[data-workflow-card]').dataset.workflowCard,selected:[...panel.querySelectorAll('[data-workflow-mode]:checked')].map(input=>input.dataset.workflowMode)})),
  restore:values=>{for(const value of values||[]){const row=[...host.querySelectorAll('[data-workflow-card]')].find(row=>row.dataset.workflowCard===value.id);const panel=row?.querySelector('[data-workflow-modes]');if(panel){panel.dataset.dirty='true';panel.querySelectorAll('[data-workflow-mode]').forEach(input=>input.checked=value.selected.includes(input.dataset.workflowMode));}}}

 };
}
