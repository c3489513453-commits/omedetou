export function bindUsageCardTabs(host){
  const tabs=host.querySelector('.usage-card-tabs'),heading=host.querySelector('.usage-tabs-header');
  let active=host.querySelector('[data-usage-tab][aria-selected="true"]')?.dataset.usageTab,position=0;
  const cards=()=>[...host.querySelectorAll('.usage-editor-card')];
  function select(index,{focus=false,scroll=false}={}){
    const panels=cards(),current=panels.find(panel=>panel.dataset.usageIndex===String(index));if(!current)return;
    active=String(index);position=panels.indexOf(current);
    panels.forEach(panel=>panel.hidden=panel!==current);
    tabs.querySelectorAll('[data-usage-tab]').forEach(button=>{const selected=button.dataset.usageTab===active;button.setAttribute('aria-selected',String(selected));button.tabIndex=selected?0:-1;if(selected&&focus)button.focus();});
    if(scroll&&host.getBoundingClientRect().top<0)host.scrollIntoView({block:'start',behavior:'instant'});
  }
  function refresh(){
    const panels=cards();
    tabs.replaceChildren(...panels.map((panel,index)=>{
      const id=panel.dataset.usageIndex,button=document.createElement('button');
      button.type='button';button.setAttribute('role','tab');button.dataset.usageTab=id;button.id=`usage-tab-${id}`;button.setAttribute('aria-controls',`usage-panel-${id}`);button.textContent=String(index+1);
      return button;
    }));
    heading.hidden=panels.length<2;host.querySelector('[data-usage-tab-count]').textContent=`共 ${panels.length} 张`;
    select(panels.some(panel=>panel.dataset.usageIndex===active)?active:panels[Math.min(position,panels.length-1)]?.dataset.usageIndex);
  }
  tabs.addEventListener('click',event=>{const tab=event.target.closest('[data-usage-tab]');if(tab)select(tab.dataset.usageTab,{scroll:true});});
  tabs.addEventListener('keydown',event=>{
    if(!event.target.closest('[data-usage-tab]')||!['ArrowLeft','ArrowRight','Home','End'].includes(event.key))return;
    event.preventDefault();const panels=cards(),index=event.key==='Home'?0:event.key==='End'?panels.length-1:(position+(event.key==='ArrowRight'?1:-1)+panels.length)%panels.length;
    select(panels[index].dataset.usageIndex,{focus:true,scroll:true});
  });
  refresh();return {refresh};
}
