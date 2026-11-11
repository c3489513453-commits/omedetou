import test from 'node:test';
import assert from 'node:assert/strict';
import {paginateContentItems} from '../../src/omedetou_admin/static/content-workspace.js';
import {renderAudioManagement} from '../../src/omedetou_admin/static/audio-ui.js';

test('content pagination limits the visible rows without changing the full review queue',()=>{
 const items=Array.from({length:43},(_,id)=>({id}));
 assert.deepEqual(paginateContentItems(items,2).items.map(row=>row.id),Array.from({length:20},(_,i)=>20+i));
 assert.equal(paginateContentItems(items,99).page,3);
 assert.equal(items.length,43);
 assert.deepEqual(paginateContentItems([],1),{items:[],page:1,pages:1,total:0});
});

test('audio assets have a separate expandable listening area and a stable page footer',()=>{
 const html=renderAudioManagement({items:[{id:1,card_id:'a',kind:'title',status:'published',source_text:'テスト',effective_text:'テスト'}],page:1,pages:1,card_total:1}, {}, {available:true});
 assert.match(html,/class="audio-card-assets"/);
 assert.match(html,/试听与合成文本/);
 assert.match(html,/aria-label="音频分页"/);
 assert.match(html,/第 1\/1 页/);
 assert.ok(html.includes('/api/audio/assets/1/preview'));
});
