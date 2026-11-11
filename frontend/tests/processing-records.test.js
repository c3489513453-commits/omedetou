import test from 'node:test';
import assert from 'node:assert/strict';
import {renderProcessingRecords,renderProcessingFilters,createRecordsLoader} from '../../src/omedetou_admin/static/processing-records.js';

test('unified record actions distinguish private material removal and local batch deletion',()=>{
  const html=renderProcessingRecords({items:[{id:'job:1',job_id:1,origin:'user',owner_user_id:'u',owner_email:'<user>',book_id:'a',book_title:'教材A',document_title:'用户.pdf',status:'failed',material:{id:'mat',version:2},batches:[{id:3,card_count:4,issue_count:1}],can_retry:true},{id:'batch:4',origin:'local',document_title:'旧JSON',status:'imported',batches:[{id:4,card_count:1,issue_count:0}]}],total:2,page:1,pages:1});
  assert.match(html,/&lt;user&gt;/);assert.doesNotMatch(html,/<user>/);
  assert.match(html,/data-remove-material="job:1"/);assert.match(html,/data-delete-record-batch="4"/);
  assert.doesNotMatch(html,/data-delete-record-batch="3"/);
  assert.match(html,/#\/cards\?batch=3/);assert.match(html,/查看／修改卡片/);
});
test('filters preserve chosen user, textbook and status and escape labels',()=>{
  const html=renderProcessingFilters({users:[{id:'a',email:'a@test'}],books:[{id:'book',title:'<Book>',owner_email:'a@test'}]}, {origin:'user',owner_user_id:'a',book_id:'book',status:'failed',q:'x"y'});
  for(const key of ['origin','owner_user_id','book_id','status','document_type','q'])assert.match(html,new RegExp(`name="${key}"`));
  assert.match(html,/value="user" selected/);assert.match(html,/value="book" selected/);assert.match(html,/&lt;Book&gt;/);assert.match(html,/x&quot;y/);
});

test('less-used record filters collapse unless a hidden condition is active',()=>{
 assert.match(renderProcessingFilters(),/class="record-filter-more"/);
 assert.doesNotMatch(renderProcessingFilters(),/class="record-filter-more"[^>]* open/);
 assert.match(renderProcessingFilters({}, {book_id:'book'}),/class="record-filter-more"[^>]* open/);
});

test('normal generation progress is distinct from failure messages',()=>{
 const html=renderProcessingRecords({items:[{id:'ok',status:'processing',full_workflow:{message:'正在生成音频',card_count:3,connection_count:2,audio_count:1,audio_total:4}}],page:1,pages:1});
 assert.match(html,/class="record-progress-metrics"/);
 assert.match(html,/class="record-message record-message--info"/);
 assert.doesNotMatch(html,/class="job-error"/);
});
test('late refresh results and errors cannot overwrite newer filters or a mutation',async()=>{
  const pending=[],paint=[],errors=[];
  const loader=createRecordsLoader({api:url=>new Promise((resolve,reject)=>pending.push({url,resolve,reject})),onData:d=>paint.push(d),onError:e=>errors.push(e.message)});
  const a=loader.load({origin:'local'}),b=loader.load({origin:'user',q:'A B'});
  assert.match(pending[1].url,/origin=user/);assert.match(pending[1].url,/q=A\+B/);
  pending[1].resolve({items:['new']});await b;pending[0].resolve({items:['old']});await a;
  assert.deepEqual(paint,[{items:['new']}]);
  const c=loader.load({});loader.invalidate();pending[2].reject(new Error('stale'));await c;
  assert.deepEqual(errors,[]);
});
