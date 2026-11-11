// Shared by the ordinary, meaning, connection and comprehensive detail cards.
export function createCardFavorites({root,api,onError=()=>false}) {
  let epoch=0;
  const states=new Map(),loads=new Map(),pending=new Set(),errors=new Map();
  const buttons=()=>[...(root.querySelectorAll?.('[data-role="grammar-favorite"][data-favorite-owner="shared"]')||[])];
  function paint(){
    for(const button of buttons()){
      const id=button.dataset.favoriteCard,selected=states.get(id),error=errors.get(id);
      button.disabled=pending.has(id)||(!states.has(id)&&!error);
      button.setAttribute('aria-pressed',String(Boolean(selected)));
      button.setAttribute('aria-busy',String(pending.has(id)||(!states.has(id)&&!error)));
      const label=error||(!states.has(id)?'正在加载收藏状态':`${selected?'取消收藏':'收藏'}此语法`);
      button.setAttribute('aria-label',label);button.title=label;
    }
  }
  async function read(book){
    if(loads.has(book))return loads.get(book);
    const token=epoch;
    const promise=(async()=>{
      try{
        const data=await api.list(book);
        if(token!==epoch)return;
        for(const item of data.items)if(!pending.has(item.card_id))states.set(item.card_id,Boolean(item.favorite));
        for(const button of buttons().filter(button=>button.dataset.favoriteBook===book)){
          const id=button.dataset.favoriteCard;
          if(states.has(id))errors.delete(id);else errors.set(id,'收藏状态暂不可用，点击重试');
        }
      }catch(error){
        if(token!==epoch)return;
        loads.delete(book);if(onError(error)||token!==epoch)return;
        for(const button of buttons().filter(button=>button.dataset.favoriteBook===book))errors.set(button.dataset.favoriteCard,'收藏状态加载失败，点击重试');
      }finally{if(token===epoch)paint();}
    })();
    loads.set(book,promise);return promise;
  }
  async function toggle(button){
    const id=button.dataset.favoriteCard,book=button.dataset.favoriteBook,token=epoch;
    if(button.disabled||pending.has(id))return;
    if(!states.has(id)){loads.delete(book);errors.delete(id);paint();await read(book);return;}
    pending.add(id);errors.delete(id);paint();
    try{
      const result=await api.favorite(id,!states.get(id));
      if(token===epoch)states.set(id,Boolean(result.favorite));
    }catch(error){
      if(token!==epoch)return;
      if(onError(error)||token!==epoch)return;
      errors.set(id,'收藏保存失败，点击重试');
    }finally{if(token===epoch){pending.delete(id);paint();}}
  }
  root.addEventListener?.('click',event=>{
    const button=event.target.closest?.('[data-role="grammar-favorite"][data-favorite-owner="shared"]');
    if(!button||root.contains?.(button)===false)return;
    event.preventDefault();event.stopPropagation();return toggle(button);
  });
  return {
    bind(){paint();return Promise.all([...new Set(buttons().map(button=>button.dataset.favoriteBook))].map(read));},
    reset(){epoch++;states.clear();loads.clear();pending.clear();errors.clear();}
  };
}
