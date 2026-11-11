import test from 'node:test';
import assert from 'node:assert/strict';
import {createCardFavorites} from '../lib/card-favorites.js';

function harness(api){
 const handlers={},buttons=[];
 const root={addEventListener:(name,fn)=>handlers[name]=fn,querySelectorAll:()=>buttons,contains:button=>buttons.includes(button)};
 const controller=createCardFavorites({root,api});
 const add=(id='parent',book='Book')=>{const attributes={};const button={dataset:{favoriteCard:id,favoriteBook:book},disabled:true,setAttribute:(key,value)=>attributes[key]=value,attributes};buttons.push(button);return button;};
 const click=button=>handlers.click({target:{closest:()=>button},preventDefault(){},stopPropagation(){}});
 return {controller,buttons,add,click};
}

test('all usage details share the parent favorite, load once, and persist without repainting the card',async()=>{
 let reads=0,finish;const writes=[];
 const h=harness({list:async()=>{reads++;return {items:[{card_id:'parent',favorite:false}]};},favorite:(id,favorite)=>new Promise(resolve=>{writes.push({id,favorite});finish=()=>resolve({favorite});})});
 const first=h.add(),second=h.add();await h.controller.bind();await h.controller.bind();assert.equal(reads,1);
 const saving=h.click(first);assert.ok(first.disabled);await h.click(second);assert.equal(writes.length,1);
 finish();await saving;assert.equal(first.attributes['aria-pressed'],'true');assert.equal(second.attributes['aria-pressed'],'true');
 assert.deepEqual(writes,[{id:'parent',favorite:true}]);assert.equal(first.disabled,false);
});

test('a failed favorite keeps the previous value and can be retried without a success toast',async()=>{
 let fail=true;
 const h=harness({list:async()=>({items:[{card_id:'parent',favorite:true}]}),favorite:async()=>{if(fail)throw Error('network');return {favorite:false};}});
 const button=h.add();await h.controller.bind();await h.click(button);
 assert.equal(button.attributes['aria-pressed'],'true');assert.match(button.title,/保存失败/);assert.equal(button.disabled,false);
 fail=false;await h.click(button);assert.equal(button.attributes['aria-pressed'],'false');assert.equal(button.title,'收藏此语法');
});

test('a late read or write from the previous account cannot change a new account favorite',async()=>{
 let release,writeRelease;let mode='old';
 const h=harness({list:()=>mode==='old'?new Promise(resolve=>release=resolve):Promise.resolve({items:[{card_id:'parent',favorite:false}]}),favorite:()=>new Promise(resolve=>writeRelease=resolve)});
 const button=h.add();const old=h.controller.bind();h.controller.reset();mode='new';await h.controller.bind();release({items:[{card_id:'parent',favorite:true}]});await old;
 assert.equal(button.attributes['aria-pressed'],'false');
 const write=h.click(button);h.controller.reset();await h.controller.bind();writeRelease({favorite:true});await write;
 assert.equal(button.attributes['aria-pressed'],'false');assert.equal(button.disabled,false);
});

test('unknown favorite state retries its read before allowing any mutation',async()=>{
 let reads=0,writes=0;
 const h=harness({list:async()=>{if(++reads===1)throw Error('network');return {items:[{card_id:'parent',favorite:false}]};},favorite:async()=>{writes++;return {favorite:true};}});
 const button=h.add();await h.controller.bind();assert.match(button.title,/加载失败/);
 await h.click(button);assert.equal(reads,2);assert.equal(writes,0);assert.equal(button.attributes['aria-pressed'],'false');
 await h.click(button);assert.equal(writes,1);
});
