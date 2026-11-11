export function paginateContentItems(items,page=1,pageSize=20){
  const pages=Math.max(1,Math.ceil(items.length/pageSize));
  const current=Math.max(1,Math.min(pages,Math.floor(Number(page)||1)));
  return {items:items.slice((current-1)*pageSize,current*pageSize),page:current,pages,total:items.length};
}

const selection={
  cards:{rows:'[data-role="select-knowledge-card"]',all:'[data-action="select-all-knowledge"]',bar:'.knowledge-batch-bar',actions:'[data-action="bulk-stage-cards"],[data-action="bulk-publish-cards"],[data-action="bulk-delete-cards"]'},
  connections:{rows:'[data-connection-candidate],[data-select-connection-exercise]',all:'[data-select-all-connections],[data-select-all-exercises]',bar:'.connection-toolbar',actions:'#generate-selected-connections,[data-bulk-pending-connections],[data-bulk-publish-connections],[data-bulk-delete-connections]'},
  audio:{rows:'[data-role="select-audio-card"]',all:'[data-action="select-all-pending"]',bar:'.audio-batch-bar',actions:'[data-action="generate-selected"],[data-action="stage-all-visible"],[data-action="publish-all-visible"],[data-action="delete-selected"]'},
};

export function bindContentSelection(root,kind){
  const config=selection[kind],bar=root.querySelector(config.bar);if(!bar)return;
  if(!root.querySelector(config.rows)&&!bar.querySelector(config.actions))return;
  const count=document.createElement('span');count.className='content-selected-count';count.setAttribute('role','status');bar.insertBefore(count,bar.lastElementChild);
  const blocked=new Map([...bar.querySelectorAll(config.actions)].map(button=>[button,button.disabled]));
  const sync=()=>{
    const rows=[...root.querySelectorAll(config.rows)],selected=rows.filter(input=>input.checked).length;
    count.textContent=`已选 ${selected} 项`;
    root.querySelectorAll(config.all).forEach(input=>{input.checked=rows.length>0&&selected===rows.length;input.indeterminate=selected>0&&selected<rows.length;});
    for(const [button,disabled] of blocked)button.disabled=disabled||selected===0;
  };
  root.querySelectorAll(`${config.rows},${config.all}`).forEach(input=>input.addEventListener('change',sync));sync();
}

export function captureAudioWorkspace(root){
  return {scroll:root.querySelector('.audio-card-list')?.scrollTop||0,
    expanded:[...root.querySelectorAll('.audio-card-assets[open]')].map(panel=>panel.closest('[data-card-id]').dataset.cardId),
    selected:[...root.querySelectorAll('[data-role="select-audio-card"]:checked')].map(input=>input.value),
    voices:[...root.querySelectorAll('[data-role="card-voice"]')].map(input=>[input.dataset.cardId,input.value]),
    drafts:[...root.querySelectorAll('[data-role="audio-override"][data-dirty="true"]')].map(input=>[input.dataset.assetId,input.dataset.version,input.value])};
}
export function restoreAudioWorkspace(root,state){
  state??={scroll:0,expanded:[],selected:[],voices:[],drafts:[]};
  const list=root.querySelector('.audio-card-list');if(list)list.scrollTop=state.scroll;
  root.querySelectorAll('.audio-card-assets').forEach(panel=>panel.open=state.expanded.includes(panel.closest('[data-card-id]').dataset.cardId));
  root.querySelectorAll('[data-role="select-audio-card"]').forEach(input=>input.checked=state.selected.includes(input.value));
  root.querySelectorAll('[data-role="card-voice"]').forEach(input=>{const value=state.voices.find(([id])=>id===input.dataset.cardId)?.[1];if(value&&[...input.options].some(option=>option.value===value))input.value=value;});
  root.querySelectorAll('[data-role="audio-override"]').forEach(input=>{const draft=state.drafts.find(([id,version])=>id===input.dataset.assetId&&version===input.dataset.version);if(draft){input.value=draft[2];input.dataset.dirty='true';}input.addEventListener('input',()=>{input.dataset.dirty='true';});});
}
