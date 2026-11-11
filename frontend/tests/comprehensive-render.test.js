import test from 'node:test';
import assert from 'node:assert/strict';
import { mountComprehensive } from '../lib/comprehensive-app.js';

const cards = Array.from({length:4}, (_,index) => ({ id:`card${index}`, source:{book_title:'教材',level:'N2'}, content:{ grammar:`文法${index}`,reading:`ぶんぽう${index}`,variants:[],usages:[{meaning:`含义${index}`,connection:'接续',collocations:[],notes:null,example:{ja:null,zh:null,reading:null,highlights:[]}}] } }));

test('comprehensive ends with the shared greeting, a single home action, and one completion callback',async()=>{
 let sounds=0;
 const root={innerHTML:'',querySelector:()=>({addEventListener(){}}),querySelectorAll:()=>[]};
 await mountComprehensive({root,deck:{cards},connections:{exercises:[]},bookTitle:'教材',progress:{startComprehensive:async()=>({completed:4,total:4,round:1,finished:true,task:null})},preferences:()=>({}),bindCard(){},onComplete(){sounds++;},onExit(){},onError(error){throw error;}});
 assert.match(root.innerHTML,/練習は終わりました/);assert.match(root.innerHTML,/>返回首页<\/button>/);
 assert.equal((root.innerHTML.match(/<button /g)??[]).length,1);assert.equal(sounds,1);
});

test('entering comprehensive again starts the next round only when the saved round is finished',async()=>{
 const calls=[];const root={innerHTML:'',querySelector:()=>({addEventListener(){}}),querySelectorAll:()=>[]};
 await mountComprehensive({root,deck:{cards},connections:{exercises:[]},bookTitle:'教材',progress:{startComprehensive:async(book,restart)=>{
   calls.push([book,restart]);return restart?{completed:0,total:4,round:2,finished:false,task:{unit:'card0::0',kind:'card'}}:{completed:4,total:4,round:1,finished:true,task:null};
 }},preferences:()=>({}),bindCard(){},onExit(){},onError(error){throw error;}});
 assert.deepEqual(calls,[['教材',false],['教材',true]]);
 assert.match(root.innerHTML,/grammar-card--preview/);
});
for (const kind of ['meaning','card','connection']) {
  test(`comprehensive ${kind} retains textbook progress and shares the icon header`, async () => {
    const presentations = [];
    const root = { innerHTML:'', querySelector:()=>({addEventListener(){}}),querySelectorAll:()=>[] };
    const state = {completed:2,total:8,round:1,task:{unit:'card0::0',kind},connections:{'card0::0':'e1'}};
    await mountComprehensive({root,deck:{cards},connections:{exercises:[{id:'e1',cardId:'card0',grammar:'文法0',sentenceBefore:'文',sentenceAfter:'。',options:[{id:'a',text:'答案'}],correctOptionId:'a'}]},bookTitle:'教材',progress:{startComprehensive:async()=>state},preferences:()=>({}),bindCard(){},onPresent:(card,stage)=>presentations.push([card.id,stage]),onExit(){},onError(error){throw error;}});
    assert.deepEqual(presentations,[['card0',kind]]);
    assert.match(root.innerHTML,/data-role="top-bar"/);
    assert.match(root.innerHTML,/data-icon="layers"/);
    assert.match(root.innerHTML,/aria-valuenow="2" aria-valuemax="8"/);
    assert.doesNotMatch(root.innerHTML,/class="practice-previous"/);
    assert.match(root.innerHTML,/card-neighbor--next/);
    assert.doesNotMatch(root.innerHTML,/card-neighbor--previous/);
    if (kind === 'card') {
      assert.doesNotMatch(root.innerHTML,/data-next|>继续学习<|>继续答题</);
      assert.match(root.innerHTML,/data-role="comprehensive-swipe-card"/);
      assert.match(root.innerHTML,/grammar-card--preview/);
      assert.doesNotMatch(root.innerHTML,/card-neighbor--previous/);
      assert.match(root.innerHTML,/card-neighbor--next/);
      assert.doesNotMatch(root.innerHTML,/data-role="connection"/);
    }
  });
}

test('comprehensive detail advances only on a rightward swipe and guards duplicate saves', async () => {
  const handlers = new Map(), answers = [];
  let finish;
  const frame = {addEventListener:(name,fn)=>handlers.set(name,fn)};
  const root = {innerHTML:'',querySelector:()=>frame,querySelectorAll:()=>[]};
  const state = {completed:0,total:4,round:1,version:7,task:{unit:'card0::0',kind:'card'},connections:{}};
  await mountComprehensive({root,deck:{cards},connections:{exercises:[]},bookTitle:'教材',progress:{
    startComprehensive:async()=>state,
    answerComprehensive:body=>{answers.push(body); return new Promise(resolve=>{finish=resolve;});}
  },preferences:()=>({}),bindCard(){},onExit(){},onError(error){throw error;}});
  const swipe=(start,end)=>{
    handlers.get('pointerdown')({clientX:start,clientY:200,pointerId:1,target:{closest:()=>null}});
    handlers.get('pointerup')({clientX:end,clientY:200,pointerId:1});
  };
  swipe(300,80); assert.equal(answers.length,0);
  swipe(80,300); swipe(80,300);
  assert.deepEqual(answers,[{book_title:'教材',version:7,unit:'card0::0',kind:'card',correct:false}]);
  finish({...state,completed:4,finished:true,task:null});
  await new Promise(resolve=>setImmediate(resolve));
  assert.match(root.innerHTML,/練習は終わりました/);
});

test('comprehensive knowledge card toggles details without saving or replaying audio and keeps neighbors', async () => {
  const handlers=new Map(); let saves=0, plays=0;
  const frame={addEventListener(){}};
  const card={setAttribute(){},addEventListener:(event,fn)=>handlers.set(event,fn)};
  const root={innerHTML:'',querySelector:selector=>selector.includes('grammar-card')?card:frame,querySelectorAll:()=>[]};
  await mountComprehensive({root,deck:{cards},connections:{exercises:[]},bookTitle:'教材',
    progress:{startComprehensive:async()=>({completed:0,total:4,round:1,task:{unit:'card0::0',kind:'card'}}),answerComprehensive(){saves++;}},
    preferences:()=>({}),bindCard(){},onPresent(){plays++;},onExit(){},onError(error){throw error;}});
  assert.match(root.innerHTML,/grammar-card--preview/);
  const click=excluded=>handlers.get('click')({target:{closest:()=>excluded?{}:null}});
  click(true); assert.match(root.innerHTML,/grammar-card--preview/);
  click(false);
  assert.doesNotMatch(root.innerHTML,/grammar-card--preview/);
  assert.match(root.innerHTML,/data-role="connection"/);
  assert.doesNotMatch(root.innerHTML,/card-neighbor--previous/);
  assert.match(root.innerHTML,/card-neighbor--next/);
  click(false); assert.match(root.innerHTML,/grammar-card--preview/);
  assert.equal(saves,0); assert.equal(plays,1);
});

test('comprehensive swipes back through visited stages and forward to current without resubmitting answers', async () => {
  const gestures=new Map(), answers=[];
  let answer, html='', option;
  const frame={addEventListener:(name,fn)=>gestures.set(name,fn)};
  const root={get innerHTML(){return html;},set innerHTML(value){html=value;option={dataset:{optionId:'card0::0:correct'},classList:{add(){}},addEventListener:(name,fn)=>{if(name==='click')answer=fn;}};},querySelector:()=>frame,
    querySelectorAll:selector=>selector==='[data-option-id]'||selector==='[data-option-id], [data-connection-option-id]'?[option]:[]};
  const state={completed:0,total:4,round:1,version:1,task:{unit:'card0::0',kind:'card'},connections:{'card0::0':'e1'}};
  await mountComprehensive({root,deck:{cards},connections:{exercises:[{id:'e1',cardId:'card0',grammar:'文法0',sentenceBefore:'例文',sentenceAfter:'。',options:[],correctOptionId:'a'}]},bookTitle:'教材',
    progress:{startComprehensive:async()=>state,answerComprehensive:async body=>{answers.push(body);return {...state,version:answers.length+1,task:{unit:'card0::0',kind:answers.length===1?'meaning':'connection'}};}},
    preferences:()=>({}),pause:async()=>{},bindCard(){},onExit(){},onError(error){throw error;}});
  const swipe=async direction=>{
    gestures.get('pointerdown')({clientX:200,clientY:200,pointerId:1,target:{closest:()=>null}});
    gestures.get('pointerup')({clientX:200+direction*120,clientY:200,pointerId:1});
    await new Promise(resolve=>setImmediate(resolve));
  };
  await swipe(1); assert.match(html,/meaning-question-card/); assert.equal(answers.length,1);
  await swipe(-1); assert.match(html,/grammar-card--preview/); assert.equal(answers.length,1);
  await swipe(-1); assert.match(html,/grammar-card--preview/);
  await swipe(1); assert.match(html,/meaning-question-card/); assert.equal(answers.length,1);
  answer(); await new Promise(resolve=>setImmediate(resolve)); assert.match(html,/connection-question-card/);
  await swipe(-1); assert.match(html,/meaning-question-card/); assert.equal(option.disabled,true);
  answer(); await new Promise(resolve=>setImmediate(resolve)); assert.equal(answers.length,2);
  await swipe(1); assert.match(html,/connection-question-card/); assert.equal(answers.length,2);
});

test('comprehensive connection summary opens details and right swipe returns to unanswered question', async () => {
  const handlers=new Map(); let open, saves=0;
  const frame={addEventListener:(name,fn)=>handlers.set(name,fn)};
  const opener={addEventListener:(_name,fn)=>{open=fn;}};
  const root={innerHTML:'',querySelector:selector=>selector.includes('open-connection-detail')?opener:frame,querySelectorAll:()=>[]};
  await mountComprehensive({root,deck:{cards},connections:{exercises:[{id:'e1',grammar:'文法0',sentenceBefore:'例',sentenceAfter:'。',options:[],correctOptionId:'a'}]},bookTitle:'教材',
    progress:{startComprehensive:async()=>({completed:0,total:4,round:1,task:{unit:'card0::0',kind:'connection'},connections:{'card0::0':'e1'}}),answerComprehensive(){saves++;}},preferences:()=>({}),bindCard(){},onExit(){},onError(error){throw error;}});
  assert.equal(typeof open,'function'); open();
  assert.match(root.innerHTML,/data-role="grammar-card"/); assert.doesNotMatch(root.innerHTML,/connection-question-card/);
  assert.match(root.innerHTML,/card-neighbor--next/); assert.doesNotMatch(root.innerHTML,/card-neighbor--previous/);
  handlers.get('pointerdown')({clientX:80,clientY:200,pointerId:1,target:{closest:()=>null}});
  handlers.get('pointerup')({clientX:300,clientY:200,pointerId:1});
  assert.match(root.innerHTML,/connection-question-card/); assert.equal(saves,0);
});

for (const correct of [true,false]) test(`comprehensive ${correct?'correct':'wrong'} answer provides feedback before saving and only correct advances`, async () => {
  let answer, finishPause, saves=0; const sounds=[], classes=[];
  const option={dataset:{optionId:correct?'card0::0:correct':'other'},classList:{add:(...names)=>classes.push(...names)},addEventListener:(_type,fn)=>{answer=fn;}};
  const root={innerHTML:'',querySelector:()=>({addEventListener(){}}),querySelectorAll:selector=>selector==='[data-option-id]'?[option]:[]};
  await mountComprehensive({root,deck:{cards},connections:{exercises:[]},bookTitle:'教材',
    progress:{startComprehensive:async()=>({completed:0,total:4,round:1,task:{unit:'card0::0',kind:'meaning'}}),answerComprehensive:async()=>{saves++;return {completed:0,total:4,round:1,task:correct?null:{unit:'card0::0',kind:'meaning'}};}},
    preferences:()=>({}),pause:()=>new Promise(resolve=>{finishPause=resolve;}),onAnswerFeedback:value=>sounds.push(value),bindCard(){},onExit(){},onError(error){throw error;}});
  answer(); answer(); assert.deepEqual(sounds,[correct]); assert.equal(saves,0);
  assert.ok(classes.includes(correct?'is-correct':'is-wrong'));
  finishPause(); await new Promise(resolve=>setImmediate(resolve)); assert.equal(saves,1);
  assert.equal(root.innerHTML.includes('meaning-question-card'), !correct);
});


test('a meaning task without enough choices uses the shared ending without changing progress',async()=>{
 const handlers=new Map(),starts=[];let completed=0,answers=0;
 const root={innerHTML:'',querySelector:selector=>({addEventListener:(event,fn)=>handlers.set(selector,fn)}),querySelectorAll:()=>[]};
 await mountComprehensive({root,deck:{cards:[cards[0]]},connections:{exercises:[]},bookTitle:'教材',
  progress:{startComprehensive:async(book,restart)=>{starts.push(restart);return {completed:0,total:1,round:1,finished:false,task:{unit:'card0::0',kind:'meaning'}};},answerComprehensive(){answers++;}},
  preferences:()=>({}),bindCard(){},onExit(){},onComplete(){completed++;},onError(error){throw error;}});
 assert.match(root.innerHTML,/practice-complete--celebration/);
 assert.match(root.innerHTML,/練習は終わりました/);
 assert.match(root.innerHTML,/>返回首页<\/button>/);
 assert.equal((root.innerHTML.match(/<button /g)||[]).length,1);
 assert.doesNotMatch(root.innerHTML,/含义选项不足|本轮已完成|暂时无法|data-reload/);
 assert.deepEqual(starts,[false]);assert.equal(completed,0);assert.equal(answers,0);
});

test('an unfinished round without a task shares the ending without recording completion',async()=>{
 let completed=0;
 const root={innerHTML:'',querySelector:()=>({addEventListener(){}}),querySelectorAll:()=>[]};
 await mountComprehensive({root,deck:{cards},connections:{exercises:[]},bookTitle:'教材',
  progress:{startComprehensive:async()=>({completed:2,total:4,round:1,finished:false,missing:2,task:null})},
  preferences:()=>({}),bindCard(){},onExit(){},onComplete(){completed++;},onError(error){throw error;}});
 assert.match(root.innerHTML,/practice-complete--celebration/);
 assert.doesNotMatch(root.innerHTML,/data-reload|尚未就绪/);
 assert.equal(completed,0);
});


test('a loading failure can still reload textbook content',async()=>{
 let retry,refreshes=0,starts=0;
 const root={innerHTML:'',querySelector:()=>({addEventListener:(event,fn)=>retry=fn}),querySelectorAll:()=>[]};
 await mountComprehensive({root,deck:{cards:[cards[0]]},connections:{exercises:[]},bookTitle:'教材',
  progress:{startComprehensive:async()=>{starts++;throw new Error('offline');}},
  preferences:()=>({}),bindCard(){},onExit(){},onReload(){refreshes++;},onError(){return false;}});
 await retry();assert.equal(refreshes,1);assert.equal(starts,1);
});


test('resuming a later usage still renders the same grouped meaning question',async()=>{
 const another={...cards[0],id:'card0__usage_2',parent_id:'card0',usage_index:1,content:{...cards[0].content,usages:[{...cards[0].content.usages[0],meaning:'追加含义'}]}};
 const root={innerHTML:'',querySelector:()=>({addEventListener(){}}),querySelectorAll:()=>[]};
 await mountComprehensive({root,deck:{cards:[...cards,another]},connections:{exercises:[]},bookTitle:'教材',
 progress:{startComprehensive:async()=>({completed:0,total:5,finished:false,task:{unit:'card0::1',kind:'meaning'}})},preferences:()=>({}),bindCard(){},onExit(){},onError(error){throw error;}});
 assert.match(root.innerHTML,/meaning-question-card/);
 assert.match(root.innerHTML,/含义0；追加含义/);
 assert.doesNotMatch(root.innerHTML,/練習は終わりました/);
});

// A completed daily batch uses the shared ending without restarting its round.
test('completed planned batch shares ending and never restarts an unfinished round', async () => {
 const calls=[]; let sounds=0;
 const root={innerHTML:'',querySelector:()=>({addEventListener(){}}),querySelectorAll:()=>[]};
 await mountComprehensive({root,deck:{cards},connections:{exercises:[]},bookTitle:'教材',progress:{startComprehensive:async(...args)=>{calls.push(args);return {completed:3,total:8,round:4,finished:false,batch_finished:true,task:null};}},preferences:()=>({}),bindCard(){},onComplete(){sounds++;},onExit(){},onError(error){throw error;}});
 assert.match(root.innerHTML,/練習は終わりました/);
 assert.equal(sounds,1); assert.equal(calls.length,1); assert.equal(calls[0][1],false);
 assert.deepEqual(calls[0][2],{newBatch:true});
});

test('a recovery mount resumes a finished batch without adding work or restarting', async () => {
 const calls=[]; const root={innerHTML:'',querySelector:()=>({addEventListener(){}}),querySelectorAll:()=>[]};
 await mountComprehensive({root,deck:{cards},connections:{exercises:[]},bookTitle:'教材',startNewBatch:false,progress:{startComprehensive:async(...args)=>{calls.push(args);return {completed:4,total:4,round:4,finished:true,batch_finished:true,task:null};}},preferences:()=>({}),bindCard(){},onExit(){},onError(error){throw error;}});
 assert.deepEqual(calls,[['教材',false,{newBatch:false}]]);
 assert.match(root.innerHTML,/練習は終わりました/);
});
