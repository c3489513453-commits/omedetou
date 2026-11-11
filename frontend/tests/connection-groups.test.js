import test from 'node:test';
import assert from 'node:assert/strict';
import {buildConnectionGroups} from '../../src/omedetou_admin/static/connection-groups.js';

test('connection counts ignore obsolete failures and match the same filters as their rows',()=>{
 const candidates=[{id:1,card_id:'a',usage_index:0,status:'published',exercise_id:'e1',grammar:'文法a',source:{level:'N2',document_type:'xmind'}},{id:2,card_id:'b',usage_index:0,status:'generation_failed',grammar:'文法b',source:{level:'N3',document_type:'ordinary_pdf'}}];
 const exercises=[{id:'e1',status:'published'}];
 const jobs=[{id:1,candidate_id:1,status:'generation_failed'},{id:2,candidate_id:1,status:'persisted'},{id:3,candidate_id:2,status:'generation_failed'},{id:4,candidate_id:2,status:'generation_failed'},{id:5,candidate_id:999,status:'generation_failed'}];
 const all=buildConnectionGroups(candidates,exercises,jobs);
 assert.equal(all.failed.length,1);assert.equal(all.failed[0].id,4);assert.equal(all.published.length,1);
 const filtered=buildConnectionGroups(candidates,exercises,jobs,{level:'N2',source:'xmind',q:'文法a'});
 assert.equal(filtered.failed.length,0);assert.equal(filtered.published.length,1);
 assert.equal(Object.values(all).reduce((sum,items)=>sum+items.length,0),2);
});
