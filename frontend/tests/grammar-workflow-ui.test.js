import test from 'node:test';
import assert from 'node:assert/strict';
import { readFileSync } from 'node:fs';
import { runInNewContext } from 'node:vm';
import { safeWorkflowReturn, workflowLinks, renderGrammarWorkflowItem, renderGrammarWorkflowPage, createWorkflowController, prepareGrammarCard, operateGrammarCard } from '../../src/omedetou_admin/static/grammar-workflow-ui.js';
import { renderTextbookManagement } from '../../src/omedetou_admin/static/textbook-ui.js';

const book={id:'book-a',title:'教材',scope_title:'private:book-a'};
const item={card_id:'card_a12345678901',grammar:'～<例>',version_number:4,source_label:'第2课',completed_stages:1,total_stages:3,stages:[
  {key:'card',label:'知识卡片',status:'ready',message:'本地检查通过',errors:[],actions:[],items:[]},
  {key:'connection',label:'接续练习',status:'failed',message:'生成失败',errors:['<错误>'],actions:[{key:'retry_connection',label:'重试接续'}],items:[{usage_index:0,exercise_id:'exercise_a12345678901',status:'failed',message:'重试当前用法'}]},
  {key:'audio',label:'默认音频',status:'blocked',message:'等待发布',errors:[],actions:[],items:[{asset_id:3,kind:'example',usage_index:0,status:'pending',message:'例句待生成'}]},
]};
test('workflow uses precise grammar stages, errors and editor links with a safe return context',()=>{
  const html=renderGrammarWorkflowItem(book,item,'#/textbooks?page=2');
  assert.match(html,/已就绪 1\/3/);assert.match(html,/～&lt;例&gt;/);assert.match(html,/&lt;错误&gt;/);
  assert.match(html,/workflow-stage--ready/);assert.match(html,/workflow-stage--failed/);assert.match(html,/workflow-stage--blocked/);
  assert.match(html,/data-workflow-action="retry_connection"/);assert.match(html,/exercise_a12345678901/);
  const links=workflowLinks(book,item,'#/textbooks?page=2');
  for(const url of Object.values(links)){
    const params=new URLSearchParams(url.split('?')[1]);
    assert.match(params.get('return_to'),/^#\/textbooks\?/);
    const target=new URLSearchParams(params.get('return_to').split('?')[1]);
    assert.equal(target.get('page'),'2');assert.equal(target.get('workflow_book'),book.id);assert.equal(target.get('workflow_card'),item.card_id);
  }
  assert.equal(new URLSearchParams(links.audio.split('?')[1]).get('card_id'),item.card_id);
  assert.equal(new URLSearchParams(links.audio.split('?')[1]).get('book'),book.scope_title);
});
test('return contexts cannot point outside the textbook route',()=>{
  for(const value of ['https://evil.test','#/textbooks-evil','#/textbooks#https://evil.test','javascript:alert(1)','#/textbooks\n?x=1','#/cards']) assert.equal(safeWorkflowReturn(value),'');
  assert.equal(safeWorkflowReturn('#/textbooks?page=2'),'#/textbooks?page=2');
});
test('material failures remain separate from real grammar and directory stays lazy',()=>{
  const html=renderGrammarWorkflowPage(book,{items:[],total:0,page:1,pages:1,material_issues:[{job_id:9,filename:'原文件.pdf',status:'failed',message:'未能解析',link:'#/processing?q=原文件'}]},'#/textbooks');
  assert.match(html,/原文件.pdf/);assert.match(html,/未能解析/);assert.doesNotMatch(html,/data-workflow-card=/);
  const directory=renderTextbookManagement({items:[book]});
  assert.ok(directory.indexOf('textbook-information')<directory.indexOf('语法管理与流程'));
  assert.ok(directory.indexOf('语法管理与流程')<directory.indexOf('编辑信息'));
  assert.match(directory,/data-grammar-workflow="book-a"/);assert.doesNotMatch(directory,/data-workflow-action/);
});
test('unified release state and only the provided overall actions are displayed',()=>{
  const releaseItem={...item,release:{managed:true,status:'preparing',message:'新的修订正在准备',live_version:2,prepared_version:4,can_publish:false},actions:[{key:'prepare',label:'审核并生成'},{key:'unpublish_grammar',label:'整条下架'}]};
  const html=renderGrammarWorkflowItem(book,releaseItem,'#/textbooks?workflow_view=all');
  assert.match(html,/准备中，旧版本仍可学/);assert.match(html,/新的修订正在准备/);
  assert.match(html,/data-workflow-action="prepare"/);assert.match(html,/data-workflow-action="unpublish_grammar"/);assert.doesNotMatch(html,/data-workflow-action="publish_grammar"/);
  const pending=renderGrammarWorkflowItem(book,{...releaseItem,release:{managed:true,status:'pending_release',can_publish:true},actions:[{key:'publish_grammar',label:'核对并整条发布'}]},'#/textbooks');
  assert.match(pending,/待整体发布/);assert.match(pending,/data-workflow-action="publish_grammar"/);
  const removed=renderGrammarWorkflowItem(book,{...releaseItem,release:{managed:true,status:'unpublished',live_version:2}},'#/textbooks');assert.match(removed,/已下架版本 2/);assert.doesNotMatch(removed,/学习中版本/);
});
test('directory offers all four views and unstarted stages do not imply a queued job',()=>{
  const html=renderTextbookManagement({items:[book]});
  for(const view of ['issues','all','pending_release','published'])assert.match(html,new RegExp(`value="${view}"`));
  assert.match(html,/data-workflow-view/);assert.match(html,/语法管理与流程/);
  assert.match(renderGrammarWorkflowItem(book,{...item,stages:[{key:'audio',label:'音频',status:'pending',items:[{kind:'title',status:'queued'}]}]}),/未开始/);
  assert.match(renderGrammarWorkflowItem(book,{...item,stages:[{key:'audio',label:'音频',status:'pending',items:[{kind:'title',status:'queued'}]}]}),/已排队/);
});
test('workflow reads and return links preserve release view and page',async()=>{
  const calls=[];const controller=createWorkflowController({bookId:book.id,view:'pending_release',api:async url=>{calls.push(url);return {items:[]};}});
  controller.setOpen(true);await controller.load(2);await controller.load(1,'published');
  assert.equal(new URL(calls[0],'http://local').searchParams.get('view'),'pending_release');assert.equal(new URL(calls[1],'http://local').searchParams.get('view'),'published');
  const links=workflowLinks(book,item,'#/textbooks?workflow_view=published&workflow_page=2');const back=new URLSearchParams(links.card.split('?')[1]).get('return_to');
  assert.match(back,/workflow_view=published/);assert.match(back,/workflow_page=2/);
});
test('approval resolves the source textbook and sends prepare, never standalone publish',async()=>{
  const calls=[];const card={id:item.card_id,version_number:4,draft_payload:{source:{book_title:'教材scope'}}};
  const api=async(url,options)=>{calls.push({url,options});return options?{item}: {items:[{id:'wrong',scope_title:'other'},{id:book.id,scope_title:'教材scope'}]};};
  await prepareGrammarCard(api,card);
  assert.match(calls[0].url,/\/api\/textbook-options\?scope=/);assert.match(calls[1].url,/book-a\/cards\/card_a12345678901\/workflow-action$/);
  assert.deepEqual(JSON.parse(calls[1].options.body),{action:'prepare',expected_version:4});
  await assert.rejects(()=>prepareGrammarCard(async()=>({items:[]}),card),/无归属/);
});
test('overall withdrawal resolves the textbook and never falls back to card archival',async()=>{
  const card={id:item.card_id,version_number:4,draft_payload:{source:{book_title:'教材scope'}}},calls=[];
  const api=async(url,options)=>{calls.push({url,options});return options?{item}:{items:[{id:book.id,scope_title:'教材scope'}]};};
  await operateGrammarCard(api,card,'unpublish_grammar');
  assert.equal(calls.length,2);assert.match(calls[1].url,/book-a\/cards\/card_a12345678901\/workflow-action$/);
  assert.deepEqual(JSON.parse(calls[1].options.body),{action:'unpublish_grammar',expected_version:4});assert.ok(calls.every(call=>!call.url.includes('/archive')));
  const failed=[];await assert.rejects(()=>operateGrammarCard(async url=>{failed.push(url);return {items:[]};},card,'unpublish_grammar'),/无归属/);assert.equal(failed.length,1);assert.match(failed[0],/textbook-options/);
});
test('bulk published-card withdrawal uses unified release and keeps the source card unarchived',async()=>{
  const app=readFileSync(new URL('../../src/omedetou_admin/static/app.js',import.meta.url),'utf8');
  const source=app.slice(app.indexOf('async function cards()'),app.indexOf('async function cardDetail('));
  const handlers=new Map(),calls=[];const card={id:item.card_id,version_number:4,draft_payload:{source:{book_title:'教材scope'}}};
  const root={innerHTML:'',querySelectorAll:selector=>selector==='[data-role="select-knowledge-card"]:checked'?[{value:card.id}]:[],querySelector:selector=>({addEventListener:(type,callback)=>handlers.set(selector+':'+type,callback)})};
  const api=async(url,options)=>{calls.push({url,options});if(url==='/api/textbooks')return {items:[]};if(url.startsWith('/api/cards?'))return {items:[{id:card.id,document_type:'ordinary_pdf',grammar:'测试',issues:[],workflow_status:'published'}],total:1,page:1,pages:1};if(url==='/api/cards/'+card.id)return card;if(url.startsWith('/api/textbook-options'))return {items:[{id:book.id,scope_title:'教材scope'}]};return {item};};
  await runInNewContext(source+'\ncards()',{root,api,URLSearchParams,safeWorkflowReturn,prepareGrammarCard,operateGrammarCard,location:{hash:'#/cards?status=published'},sessionStorage:{getItem:()=>'',removeItem(){},setItem(){}},LIST_FILTERS:{statuses:[{value:'published',label:'已发布'}],sources:[]},escapeHtml:value=>value,sourceLabel:value=>value,statusBadge:()=>'',issuePreview:()=>'',bindTextbookFilter(){}});
  assert.match(root.innerHTML,/批量整条下架/);await handlers.get('[data-action="bulk-stage-cards"]:click')();
  const mutation=calls.filter(call=>call.options?.method==='POST');assert.equal(mutation.length,1);assert.deepEqual(JSON.parse(mutation[0].options.body),{action:'unpublish_grammar',expected_version:4});assert.doesNotMatch(mutation[0].url,/archive/);
});
test('overall workflow operations use the same versioned local action endpoint',async()=>{
  const calls=[];const controller=createWorkflowController({bookId:book.id,api:async(url,options)=>{calls.push(JSON.parse(options.body));return {item};}});controller.setOpen(true);
  for(const action of ['prepare','publish_grammar','unpublish_grammar'])await controller.action(item,action);
  assert.deepEqual(calls.map(call=>call.action),['prepare','publish_grammar','unpublish_grammar']);
});
test('switching release view during a repair queues the chosen view and invalidates older reads',async()=>{
  const waiting=[],paint=[];const controller=createWorkflowController({bookId:book.id,api:(url,options)=>new Promise(resolve=>waiting.push({url,options,resolve})),onData:data=>paint.push(data)});
  controller.setOpen(true);const old=controller.load(1,'issues');const action=controller.action(item,'prepare');await controller.load(1,'published');
  waiting[0].resolve({view:'issues'});await old;assert.deepEqual(paint,[]);
  waiting[1].resolve({item});await action;assert.equal(new URL(waiting[2].url,'http://local').searchParams.get('view'),'published');
  waiting[2].resolve({view:'published'});await Promise.resolve();assert.deepEqual(paint,[{view:'published'}]);
});
test('closed, paged or disposed workbenches ignore late replies',async()=>{
  const waiting=[],paint=[];
  const controller=createWorkflowController({bookId:book.id,api:(url,options)=>new Promise(resolve=>waiting.push({url,options,resolve})),onData:d=>paint.push(d)});
  assert.equal(waiting.length,0);
  controller.setOpen(true);const first=controller.load(1);const second=controller.load(2);
  waiting[1].resolve({page:2});await second;waiting[0].resolve({page:1});await first;
  assert.deepEqual(paint,[{page:2}]);
  const third=controller.load(3);controller.setOpen(false);waiting[2].resolve({page:3});await third;
  controller.setOpen(true);const fourth=controller.load(4);controller.dispose();waiting[3].resolve({page:4});await fourth;
  assert.deepEqual(paint,[{page:2}]);
});
test('stage actions send the current version and replace only one grammar projection',async()=>{
  const calls=[],updates=[];
  const controller=createWorkflowController({bookId:book.id,api:async(url,options)=>{calls.push({url,options});return {message:'接续已排队',item:{...item,version_number:5}};},onItem:(next,message)=>updates.push({next,message})});
  controller.setOpen(true);await controller.action(item,'retry_connection');
  assert.equal(calls.length,1);assert.match(calls[0].url,/book-a\/cards\/card_a12345678901\/workflow-action$/);
  assert.deepEqual(JSON.parse(calls[0].options.body),{action:'retry_connection',expected_version:4});
  assert.equal(updates[0].next.version_number,5);assert.equal(updates[0].message,'接续已排队');
});
test('a returned completed grammar is explicitly included and action responses cannot be replaced by older reads',async()=>{
  const waiting=[],paint=[],updates=[];
  const controller=createWorkflowController({bookId:book.id,cardId:item.card_id,api:(url,options)=>new Promise(resolve=>waiting.push({url,options,resolve})),onData:data=>paint.push(data),onItem:next=>updates.push(next)});
  controller.setOpen(true);const read=controller.load(1);assert.match(waiting[0].url,/card_id=card_a12345678901/);
  const action=controller.action(item,'retry_audio');waiting[1].resolve({item:{...item,completed_stages:3}});await action;
  waiting[0].resolve({items:[item]});await read;
  assert.equal(updates[0].completed_stages,3);assert.equal(paint.length,0);
});
test('an older refresh failure cannot overwrite a completed stage action',async()=>{
  const waiting=[],errors=[];
  const controller=createWorkflowController({bookId:book.id,api:()=>new Promise((resolve,reject)=>waiting.push({resolve,reject})),onError:error=>errors.push(error.message)});
  controller.setOpen(true);const read=controller.load();const action=controller.action(item,'retry_audio');
  waiting[1].resolve({item});await action;waiting[0].reject(new Error('过期刷新失败'));await read;assert.deepEqual(errors,[]);
});
test('refresh during a repair waits for its result instead of replacing the action generation',async()=>{
  const waiting=[],updates=[],paint=[];
  const controller=createWorkflowController({bookId:book.id,api:()=>new Promise(resolve=>waiting.push(resolve)),onItem:next=>updates.push(next),onData:data=>paint.push(data)});
  controller.setOpen(true);const action=controller.action(item,'retry_audio');
  assert.equal(await controller.load(2),null);assert.equal(waiting.length,1);
  waiting[0]({item:{...item,completed_stages:3}});await action;
  assert.equal(updates[0].completed_stages,3);
  assert.equal(waiting.length,2);waiting[1]({page:2});await Promise.resolve();assert.equal(paint[0].page,2);
});
test('reopening during a repair refreshes after the pending action settles',async()=>{
  const waiting=[],paint=[];
  const controller=createWorkflowController({bookId:book.id,api:()=>new Promise(resolve=>waiting.push(resolve)),onData:data=>paint.push(data)});
  controller.setOpen(true);const action=controller.action(item,'retry_audio');controller.setOpen(false);controller.setOpen(true);
  await controller.load(1);assert.equal(waiting.length,1);waiting[0]({item});await action;
  assert.equal(waiting.length,2);waiting[1]({items:[item]});await Promise.resolve();assert.equal(paint.length,1);
});
test('audio and exact editors preserve safe textbook return navigation',()=>{
  const app=readFileSync(new URL('../../src/omedetou_admin/static/app.js',import.meta.url),'utf8');
  assert.match(app,/safeWorkflowReturn\(params.get\('return_to'\)\)/);
  assert.match(app,/query.set\('card_id',params.get\('card_id'\)\)/);
  assert.match(app,/data-return-workflow/);
});
test('audio management requests only the target card and renders only an internal return link',async()=>{
  const app=readFileSync(new URL('../../src/omedetou_admin/static/app.js',import.meta.url),'utf8');
  const source=app.slice(app.indexOf('async function audioManagement()'),app.indexOf('async function route()'));
  for(const target of ['#/textbooks?workflow_book=book-a','https://outside.example/']){
    const requests=[],root={innerHTML:'',querySelectorAll:()=>[],querySelector:()=>null};
    await runInNewContext(source+'\naudioManagement()',{
      root,URLSearchParams,safeWorkflowReturn,location:{hash:'#/audio?'+new URLSearchParams({card_id:item.card_id,book:book.scope_title,return_to:target})},
      api:async url=>{requests.push(url);if(url.includes('/api/audio/assets'))return {items:[]};return {items:[]};},
      audioActiveJobId:null,renderAudioManagement:()=>'<section>目标语法音频</section>',bindTextbookFilter(){},escapeHtml:value=>value,document:{visibilityState:'visible'},
    });
    const query=new URLSearchParams(requests.find(url=>url.includes('/api/audio/assets')).split('?')[1]);
    assert.equal(query.get('card_id'),item.card_id);assert.equal(query.get('book_title'),book.scope_title);
    assert.equal(root.innerHTML.includes('data-return-workflow'),target.startsWith('#/textbooks'));
    assert.doesNotMatch(root.innerHTML,/outside\.example/);
  }
});
