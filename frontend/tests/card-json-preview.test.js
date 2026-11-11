import test from 'node:test';
import assert from 'node:assert/strict';
import { renderCardJsonPreview, bindCardJsonPreview } from '../../src/omedetou_admin/static/card-json-preview.js';

const payload = {schema_version:'1.2',source:{exam_frequency:{count:4,sources:['N5-2017.7真题']}},content:{grammar:'～とする',usages:[{meaning:'看成'},{meaning:'假如'},{meaning:'决定'}]},extra:{preserve:true}};

test('complete saved JSON is visible, escaped and separate from editable form data',()=>{
 const html=renderCardJsonPreview({...payload,unsafe:'</textarea><script>bad()</script>'});
 assert.match(html,/<details[^>]*class="card-json-panel"[^>]*open/);
 assert.match(html,/卡片 JSON/);assert.match(html,/已保存的草稿/);
 assert.match(html,/<textarea[^>]*readonly/);assert.doesNotMatch(html,/<textarea[^>]*name=/);
 assert.match(html,/N5-2017.7真题/);assert.match(html,/&lt;\/textarea&gt;&lt;script&gt;/);
 assert.doesNotMatch(html,/<script>/);
 assert.match(html,/&quot;preserve&quot;: true/);
});

function fixture(copy){
 const viewer={value:'',focus(){this.focused=true},select(){this.selected=true}};
 const button={disabled:false,addEventListener(event,fn){this[event]=fn}};
 const status={textContent:''};
 const root={querySelector(selector){return ({'[data-card-json]':viewer,'[data-copy-card-json]':button,'[data-card-json-message]':status})[selector]}};
 return {viewer,button,status,preview:bindCardJsonPreview(root,payload,{copy})};
}

test('copy keeps all usages, exam evidence and unknown fields; successful saves can refresh it',async()=>{
 const copied=[];const f=fixture(async text=>copied.push(JSON.parse(text)));
 await f.button.click();assert.deepEqual(copied,[payload]);assert.equal(f.status.textContent,'已复制 JSON');
 const next={...payload,content:{...payload.content,grammar:'修改后的语法'}};
 f.preview.update(next);assert.deepEqual(JSON.parse(f.viewer.value),next);
 await f.button.click();assert.deepEqual(copied[1],next);assert.equal(f.button.disabled,false);
});

test('clipboard failure leaves full JSON selected for manual copying',async()=>{
 const f=fixture(async()=>{throw Error('denied')});
 await f.button.click();assert.equal(f.viewer.focused,true);assert.equal(f.viewer.selected,true);
 assert.deepEqual(JSON.parse(f.viewer.value),payload);assert.match(f.status.textContent,/手动复制/);
 assert.equal(f.button.disabled,false);
});
