import test from 'node:test';
import assert from 'node:assert/strict';
import { createTextbookApi } from '../data/textbooks.js';
import { renderLearningHome } from '../components/learning-home.js';
import { mountTextbooks, dailyOptions } from '../lib/textbook-preview.js';

const ready = { id: 'public:a', scope_title: '范围A', title: '真实教材 <A>', description: '真实简介', color: '#687e87', levels: ['N2'], total: 3, completed: 1, round: 2, daily_goal: 3, status: 'ready' };
const catalog = (items = [ready], selected_id = ready.id) => ({ items, selected_id });
function harness(api, data = catalog(), initialTab = 'books', replaceNodes = false) {
  const elements = new Map();
  const element = key => {
    if (!elements.has(key)) elements.set(key, { dataset: {}, style: {}, events: {}, scrollTop: 0, scrollLeft: 0, clicks:0, click() {this.clicks++;}, addEventListener(type, fn) { this.events[type] = fn; }, setAttribute() {}, focus() {}, setCustomValidity() {}, reportValidity() {} });
    return elements.get(key);
  };
  let markup='<p>学习首页</p>';
  const root = { get innerHTML(){return markup;}, set innerHTML(value){markup=value;if(replaceNodes)elements.clear();}, querySelector: element, querySelectorAll(selector) {
    const attr = { '[data-tab]': 'tab', '[data-book]': 'book', '[data-material-level]':'material-level', '[data-material-remove]':'material-remove', '[data-append-remove]':'append-remove', '[data-custom-remove]':'custom-remove', '[data-append-file-level]':'append-file-level', '[data-custom-file-level]':'custom-file-level' }[selector];
    if (!attr) return [];
    return [...root.innerHTML.matchAll(new RegExp(`data-${attr}="([^"]+)"`, 'g'))].map(match => {
      const el = element(`[data-${attr}="${match[1]}"]`); el.dataset[attr.replace(/-([a-z])/g,(_,c)=>c.toUpperCase())] = match[1]; return el;
    });
  } };
  let closed = 0, selection;
  const view = mountTextbooks(root, { initialTab, live: { api, catalog: data }, onClose: () => closed++, onSelection: book => { selection = book; } });
  return { root, element, view, click: key => element(key).onclick(), get closed() { return closed; }, get selection() { return selection; }, input(key, value) { element(key).events.input({ target: { value, setCustomValidity() {} } }); } };
}

test('textbook API sends authenticated JSON and browser-owned multipart boundary, retaining idempotency key', async () => {
  const calls = [];
  const api = createTextbookApi({ readCookie: () => 'omedetou_csrf=csrf%20token', fetchImpl: async (url, options) => { calls.push({ url, ...options }); return { ok: true, json: async () => ({ item: ready }) }; } });
  await api.list(); await api.select('private:xyz'); await api.savePlan('private:xyz', 3);
  const file = new Blob(['grammar'], { type: 'application/pdf' });
  await api.upload({ name: '我的书', description: '简介', color: '#687e87', levels: ['N2'], files: [file, file] }, 'stable-retry');
  assert.equal(calls[0].url, '/api/learning/textbooks');
  assert.equal(calls[0].credentials, 'same-origin'); assert.equal(calls[0].cache, 'no-store');
  assert.equal(calls[1].headers['X-CSRF-Token'], 'csrf token');
  assert.deepEqual(JSON.parse(calls[1].body), { textbook_id: 'private:xyz' });
  assert.equal(calls[2].url, '/api/learning/textbooks/private%3Axyz/plan');
  assert.deepEqual(JSON.parse(calls[2].body), { daily_goal: 3 });
  assert.equal(calls[3].headers['Content-Type'], undefined); assert.equal(calls[3].headers['Idempotency-Key'], 'stable-retry');
  assert.equal(calls[3].body.get('levels'), '["N2"]'); assert.equal(calls[3].body.getAll('files').length, 2);
});

test('textbook API preserves account errors and reports network failures', async () => {
  const api = createTextbookApi({ fetchImpl: async () => ({ ok: false, status: 401, json: async () => ({ code: 'session_replaced', detail: '请重新登录' }) }) });
  await assert.rejects(api.list(), error => error.status === 401 && error.code === 'session_replaced');
  const offline = createTextbookApi({ fetchImpl: async () => { throw new Error('offline'); } });
  await assert.rejects(offline.list(), error => error.code === 'network_error');
});

test('material API sends one optional grade per upload and versions each historical change', async () => {
  const calls=[];
  const api=createTextbookApi({fetchImpl:async(url,options)=>{calls.push({url,...options});return{ok:true,json:async()=>({item:ready})};}});
  const file=new Blob(['test']);
  await api.upload({name:'分级',material_level:'N1',files:[file,file]},'initial');
  await api.append('book',[file],'append','N2');
  await api.setMaterialLevel('book','material',null,3);
  await api.removeMaterial('book','material',4);
  assert.equal(calls[0].body.get('material_level'),'N1');
  assert.equal(calls[1].body.get('material_level'),'N2');
  assert.deepEqual(JSON.parse(calls[2].body),{level:null,expected_version:3});
  assert.equal(calls[3].method,'DELETE');assert.deepEqual(JSON.parse(calls[3].body),{expected_version:4});
});

test('append mode starts only after choosing files and each file has its own persistent grade', async t=>{
  let sent;
  const book={...ready,id:'mine',custom:true,materials:[{id:'old',filename:'旧.pdf',level:null,version:1,status:'ready'}]};
  const h=harness({append:async(...args)=>{sent=args;return{item:book};}},catalog([book],book.id));t.after(()=>h.view.dispose());
  assert.match(h.root.innerHTML,/>正在学习<\/button>/);assert.match(h.root.innerHTML,/>无等级<\/option>/);
  h.element('[data-append-open]').events.click();
  assert.match(h.root.innerHTML,/>正在学习<\/button>/);
  assert.doesNotMatch(h.root.innerHTML,/补充学习材料|取消追加/);
  h.element('[data-append-files]').events.change({target:{files:[{name:'A.pdf'},{name:'B.pdf'}]}});
  assert.match(h.root.innerHTML,/>上传并解析<\/button>/);
  h.element('[data-append-file-level="0"]').events.change({target:{value:'N1'}});
  h.element('[data-append-file-level="1"]').events.change({target:{value:'N2'}});
  h.element('[data-append-remove="0"]').events.click();
  await h.click('[data-tp="confirm"]');
  assert.deepEqual(sent[1].map(f=>f.name),['B.pdf']);assert.deepEqual(sent[3],['N2']);
  assert.match(h.root.innerHTML,/>正在学习<\/button>/);
  h.element('[data-append-files]').events.change({target:{files:[{name:'C.pdf'}]}});
  h.element('[data-append-remove="0"]').events.click();
  assert.match(h.root.innerHTML,/>正在学习<\/button>/);
});

test('multipart preserves individual file levels without changing original file objects',async()=>{
  const sent=[];const api=createTextbookApi({fetchImpl:async(url,options)=>{sent.push(options.body);return{ok:true,json:async()=>({})};}});
  const files=[new Blob(['a']),new Blob(['b'])];
  await api.append('book',files,'key',['N1','']);
  await api.upload({name:'教材',files,file_levels:['N2','N3']},'key2');
  assert.equal(sent[0].get('material_levels'),'["N1",""]');assert.equal(sent[1].get('material_levels'),'["N2","N3"]');
  assert.equal(sent[0].getAll('files').length,2);
});

test('live shelf contains only server books and saves selected book plan before returning home', async () => {
  const calls = [];
  const second = { ...ready, id: 'private:xyz', scope_title: 'private:xyz', title: '我的私有教材', custom: true };
  const h = harness({ select: async id => calls.push(['select', id]), savePlan: async (...args) => calls.push(['plan', ...args]) }, catalog([ready, second]));
  assert.match(h.root.innerHTML, /真实教材 &lt;A&gt;/); assert.doesNotMatch(h.root.innerHTML, /新完全掌握|蓝宝书|850/);
  h.click('[data-book="1"]'); await h.click('[data-tp="confirm"]');
  assert.deepEqual(calls, [['select', second.id]]); assert.equal(h.selection.scope_title, second.scope_title);
  assert.match(h.root.innerHTML, /制定计划/); assert.match(h.root.innerHTML, /每日 3 个/);
  await h.click('[data-tp="confirm"]'); assert.deepEqual(calls[1], ['plan', second.id, 3]);
  assert.equal(h.closed, 1); assert.equal(h.root.innerHTML, '<p>学习首页</p>'); h.view.dispose();
});

test('real upload retry preserves draft and key; accepted book stays pending without selecting it', async () => {
  const keys = []; let attempts = 0, selected = 0;
  const h = harness({ upload: async (draft, key) => { keys.push(key); assert.equal(draft.name, '我的 <书>'); if (++attempts === 1) throw new Error('网络中断'); return { item: { ...ready, id: 'private:new', scope_title: 'private:new', title: draft.name, status: 'processing', total: 0, completed: 0 } }; }, select: async () => selected++ });
  h.click('[data-book="0"]'); h.input('[data-custom-name]', '我的 <书>');
  h.element('[data-custom-files]').events.change({ target: { files: [{ name: '材料.pdf', type: 'application/pdf' }] } });
  await h.click('[data-tp="confirm"]'); assert.match(h.root.innerHTML, /网络中断/); assert.match(h.root.innerHTML, /材料.pdf/);
  await h.click('[data-tp="confirm"]'); assert.equal(keys[0], keys[1]);
  assert.match(h.root.innerHTML, /正在解析中，学习其它教材/); assert.match(h.root.innerHTML, /我的 &lt;书&gt;/);
  assert.match(h.root.innerHTML, /data-book="1"[^>]*aria-pressed="true"/); assert.match(h.root.innerHTML, /aria-busy="true"/);
  await h.click('[data-tp="confirm"]'); assert.equal(selected, 0); assert.equal(h.closed, 1); h.view.dispose();
});

test('zero content cannot save a plan and non-ready states cannot be selected', async () => {
  let saves = 0, selections = 0;
  const zero = { ...ready, total: 0, completed: 0, daily_goal: 0 };
  const h = harness({ savePlan: async () => saves++ }, catalog([zero]), 'plan');
  assert.match(h.root.innerHTML, /暂无可学习语法/); assert.doesNotMatch(h.root.innerHTML, /NaN|Infinity/);
  await h.click('[data-tp="confirm"]'); assert.equal(saves, 0); h.view.dispose();
  for (const status of ['failed', 'waiting_configuration', 'waiting_review', 'empty']) {
    const v = harness({ select: async () => selections++ }, catalog([{ ...ready, status }], null));
    v.click('[data-book="1"]'); await v.click('[data-tp="confirm"]'); assert.equal(v.closed, 1); v.view.dispose();
  }
  assert.equal(selections, 0);
});

test('leaving while selection is pending prevents late results from repainting', async () => {
  let finish;
  const h = harness({ select: () => new Promise(resolve => { finish = resolve; }) });
  const pending = h.click('[data-tp="confirm"]'); h.view.dispose(); h.root.innerHTML = '<p>其它页面</p>';
  finish({ selected_id: ready.id }); await pending;
  assert.equal(h.root.innerHTML, '<p>其它页面</p>'); assert.equal(h.selection, undefined);
});
import { createAppController } from '../app.js';

const tick = () => new Promise(resolve => setImmediate(resolve));
function appHarness(hash) {
  const listeners = new Map();
  return {
    root: { innerHTML: '', querySelector: () => null, querySelectorAll: () => [], addEventListener() {} },
    windowLike: { location: { hash }, addEventListener(type, fn) { listeners.set(type, fn); } },
    storage: { getItem: () => null, setItem() {} }, listeners,
    accountApi: {
      me: async () => ({ user: { id: 'owner', status: 'active', email_verified_at: '2026-10-10' } }),
      preferences: async () => ({ preferences: { volume: 0, sound_enabled: false, show_reading: true, autoplay_title_audio: false, autoplay_example_audio: false, theme: 'system' } })
    },
    audioPlayer: { stop() {}, autoplay() {}, dispose() {} }
  };
}
const privateBook = { ...ready, id: 'private:ownerbook', scope_title: 'private:ownerbook', title: '同名教材', custom: true };

test('home renders the selected custom cover color and title', () => {
  const html = renderLearningHome({book:{...privateBook,color:'#89977e',title:'我的 <教材>'}});
  assert.match(html,/tp-cover--small/);
  assert.match(html,/--book-color:#89977e/);
  assert.match(html,/<strong>我的 &lt;教材&gt;<\/strong>/);
});

test('append API targets the existing book and preserves multipart csrf/retry key', async () => {
  let sent;
  const api=createTextbookApi({readCookie:()=> 'omedetou_csrf=csrf',fetchImpl:async(url,options)=>{sent={url,...options};return {ok:true,json:async()=>({})};}});
  await api.append('private:existing',[new Blob(['pdf'])],'append-retry');
  assert.equal(sent.url,'/api/learning/textbooks/private%3Aexisting/materials');
  assert.equal(sent.body.getAll('files').length,1);
  assert.equal(sent.headers['X-CSRF-Token'],'csrf');
  assert.equal(sent.headers['Idempotency-Key'],'append-retry');
});

test('private book append keeps files/key after error and never selects another textbook', async () => {
  let count=0;const keys=[];
  const h=harness({append:async(id,files,key)=>{assert.equal(id,privateBook.id);assert.equal(files.length,2);keys.push(key);if(++count===1)throw new Error('上传失败');return {item:{...privateBook,updating:true},message:'已追加2份材料'};}},catalog([ready,privateBook]));
  h.click('[data-book="1"]');assert.match(h.root.innerHTML,/<button[^>]*class="[^"]*tp-cover[^>]*data-append-open[^>]*>[\s\S]*?继续上传材料[\s\S]*?<\/button>/);
  h.element('[data-append-open]').events.click();
  assert.equal(h.element('[data-append-files]').clicks,1);
  h.element('[data-append-files]').events.change({target:{files:[{name:'新增.pdf'}]}});
  h.element('[data-append-files]').events.change({target:{files:[{name:'补充.docx'}]}});
  await h.click('[data-tp="confirm"]');assert.match(h.root.innerHTML,/上传失败/);
  await h.click('[data-tp="confirm"]');assert.equal(keys[0],keys[1]);
  assert.match(h.root.innerHTML,/已追加2份材料/);assert.equal(h.closed,0);h.view.dispose();
});
const realDeck = { cards: [
  { id: 'public-card', source: { book_title: ready.scope_title, level: 'N2' }, content: { grammar: '公开语法', usages: [] } },
  { id: 'private-card', source: { book_title: privateBook.scope_title, level: 'N2' }, content: { grammar: '私有语法', usages: [] } }
] };

test('home uses server selected private title and comprehensive counts without starting rounds', async () => {
  const h = appHarness('#/learning'); let starts = 0;
  const controller = createAppController({ ...h, loadCards: async () => realDeck, textbookApi: { list: async () => catalog([ready, privateBook], privateBook.id) }, practiceProgress: { startComprehensive: async () => starts++ } });
  controller.start(); await tick();
  assert.match(h.root.innerHTML, /<h2 title="同名教材">同名教材/); assert.match(h.root.innerHTML, /1 \/ 3 张/);
  assert.doesNotMatch(h.root.innerHTML, />private:ownerbook</); assert.equal(starts, 0);
});

test('direct card deep link resolves authoritative private scope before filtering', async () => {
  const h = appHarness('#/learning/cards');
  const controller = createAppController({ ...h, loadCards: async () => realDeck, textbookApi: { list: async () => catalog([ready, privateBook], privateBook.id) } });
  controller.start(); await tick(); await tick();
  assert.match(h.root.innerHTML, /私有语法/); assert.doesNotMatch(h.root.innerHTML, /公开语法/);
});

test('pending polling becomes selectable only after server reports ready and stops after disposal', async t => {
  const callbacks = [];
  t.mock.method(globalThis, 'setTimeout', fn => { callbacks.push(fn); return callbacks.length; });
  t.mock.method(globalThis, 'clearTimeout', () => {});
  const pending = { ...privateBook, status: 'processing', total: 0, completed: 0 };
  let lists = 0, selections = 0;
  const h = harness({ list: async () => { lists++; return catalog([ready, privateBook]); }, select: async id => { selections++; assert.equal(id, privateBook.id); } }, catalog([ready, pending]));
  h.click('[data-book="1"]'); assert.match(h.root.innerHTML, /正在解析中/);
  await callbacks[0](); assert.equal(lists, 1); assert.doesNotMatch(h.root.innerHTML, /正在解析中/);
  await h.click('[data-tp="confirm"]'); assert.equal(selections, 1); assert.match(h.root.innerHTML, /制定计划/);
  h.view.dispose(); await callbacks[0](); assert.equal(lists, 1);
});

test('existing arbitrary daily plans remain selectable alongside the standard book amounts', () => {
  assert.deepEqual(dailyOptions(125, 10), [10, 50, 100, 125]);
  assert.deepEqual(dailyOptions(0, 10), []);
});

test('upload picker and validation accept only formats supported by the server', async () => {
  let uploaded;
  const h = harness({ upload: async draft => { uploaded = draft.files.map(file => file.name); return { item: { ...ready, id: 'new-book' } }; } });
  h.click('[data-book="0"]'); h.input('[data-custom-name]', '教材');
  assert.match(h.root.innerHTML, /accept="\.pdf,\.png,\.jpg,\.jpeg,\.webp,\.bmp,\.docx,\.xmind"/);
  assert.doesNotMatch(h.root.innerHTML, /image\/\*/);
  for (const name of ['动画.gif', '手机.heic', '手机.heif', '扫描.tif', '扫描.tiff', '旧版.doc', '假图片.txt']) {
    h.element('[data-custom-files]').events.change({ target: { files: [{ name, type: 'image/png' }] } });
    assert.match(h.element('[role="status"]').textContent, /PNG\/JPG\/WebP\/BMP/);
    await h.click('[data-tp="confirm"]'); assert.equal(uploaded, undefined);
  }
  const supported = ['材料.pdf', '图.png', '图.jpg', '图.jpeg', '图.webp', '图.bmp', '文档.docx', '思维导图.xmind'];
  h.element('[data-custom-files]').events.change({ target: { files: supported.map(name => ({ name, type: '' })) } });
  await h.click('[data-tp="confirm"]'); assert.deepEqual(uploaded, supported); h.view.dispose();
});

test('waiting configuration has a pending cover and polls until the real service makes it ready', async t => {
  const callbacks = [];
  t.mock.method(globalThis, 'setTimeout', fn => { callbacks.push(fn); return callbacks.length; });
  t.mock.method(globalThis, 'clearTimeout', () => {});
  const waiting = { ...privateBook, status: 'waiting_configuration', total: 0, completed: 0 };
  let lists = 0;
  const h = harness({ list: async () => { lists++; return catalog([ready, lists === 1 ? waiting : privateBook]); } }, catalog([ready, waiting]));
  h.click('[data-book="1"]');
  assert.match(h.root.innerHTML, /等待解析服务，学习其它教材/);
  assert.match(h.root.innerHTML, /aria-busy="true" aria-label="教材等待解析服务"/);
  assert.doesNotMatch(h.root.innerHTML, /正在解析中，学习其它教材/);
  await callbacks[0](); assert.equal(lists, 1); assert.equal(callbacks.length, 2);
  await callbacks[1](); assert.equal(lists, 2); assert.doesNotMatch(h.root.innerHTML, /aria-busy="true"/);
  assert.match(h.root.innerHTML, /选择这本教材/); assert.equal(callbacks.length, 2); h.view.dispose();
});

test('an older catalog response cannot overwrite a saved material grade or version', async t => {
  const callbacks=[];
  t.mock.method(globalThis,'setTimeout',fn=>{callbacks.push(fn);return callbacks.length;});
  t.mock.method(globalThis,'clearTimeout',()=>{});
  const before={...ready,id:'mine',custom:true,updating:true,materials:[{id:'material',filename:'旧材料.pdf',level:'N1',version:1,busy:false}]};
  const after={...before,materials:[{...before.materials[0],level:'N2',version:2}]};
  let finish;
  const h=harness({list:()=>new Promise(resolve=>{finish=resolve;}),setMaterialLevel:async()=>({item:after})},catalog([before],before.id));
  const polling=callbacks[0]();
  h.element('[data-material-level="material"]').events.change({target:{value:'N2'}});
  await new Promise(resolve=>setImmediate(resolve));
  assert.match(h.root.innerHTML,/<option value="N2" selected>N2/);
  finish(catalog([before],before.id));await polling;
  assert.match(h.root.innerHTML,/<option value="N2" selected>N2/);
  h.view.dispose();
});

test('an account with no ready books can still open the bookshelf and upload materials', async t => {
  const h = appHarness('#/learning');
  const waiting = { ...privateBook, status: 'waiting_configuration', total: 0, completed: 0 };
  createAppController({ ...h, loadCards: async () => ({ cards: [] }), textbookApi: { list: async () => catalog([waiting], null) } }).start();
  await tick();
  assert.match(h.root.innerHTML, /<button type="button" data-action="switch-book">查看书架与定制教材<\/button>/);
  assert.doesNotMatch(h.root.innerHTML, /data-action="switch-book"[^>]*disabled/);
  t.mock.method(globalThis, 'setTimeout', () => 1); t.mock.method(globalThis, 'clearTimeout', () => {});
  const view = harness({}, catalog([waiting], null), 'plan');
  assert.match(view.root.innerHTML, /tp-page--books/); assert.match(view.root.innerHTML, /data-custom-upload/);
  assert.match(view.root.innerHTML, /data-tp="confirm">定制教材/); view.view.dispose();
});

test('newest private textbook stays first after upload, catalog polling, and reopening', async t => {
  const callbacks = [];
  t.mock.method(globalThis, 'setTimeout', fn => { callbacks.push(fn); return callbacks.length; });
  t.mock.method(globalThis, 'clearTimeout', () => {});
  const older = { ...privateBook, id: 'private:old', title: '较早定制教材', status: 'processing' };
  const newest = { ...privateBook, id: 'private:newest', title: '最新定制教材', status: 'processing' };
  const publicOther = { ...ready, id: 'public:other', title: '其它公开教材' };
  const initial = catalog([publicOther, ready, older]);
  const returned = catalog([publicOther, ready, older, newest]); // API returns oldest first.
  const api = { list: async () => returned, upload: async () => ({ item: newest }) };
  const h = harness(api, initial);
  h.click('[data-book="0"]'); h.input('[data-custom-name]', newest.title);
  h.element('[data-custom-files]').events.change({ target: { files: [{ name: '材料.pdf' }] } });
  await h.click('[data-tp="confirm"]');
  const assertFirst = html => {
    assert.match(html, /data-book="1" aria-label="查看最新定制教材"/);
    assert.match(html, /data-book="2" aria-label="查看较早定制教材"/);
    assert.match(html, /data-book="3" aria-label="查看真实教材 &lt;A&gt;"/);
  };
  assertFirst(h.root.innerHTML);
  await callbacks.at(-1)(); assertFirst(h.root.innerHTML);
  assert.match(h.root.innerHTML, /data-book="1"[^>]*aria-pressed="true"/);
  h.view.dispose();
  const reopened = harness(api, returned); assertFirst(reopened.root.innerHTML); reopened.view.dispose();
});

test('failed and waiting details safely display real server diagnostics without executing markup', () => {
  for (const status of ['failed', 'waiting_configuration']) {
    const item = { ...privateBook, custom:false, status, message: '服务 <不可用>', error_summary: '接口 & 连接失败', jobs: [{ error_summary: '<img src=x onerror=alert(1)>' }, { error_summary: '服务 <不可用>' }] };
    const h = harness({}, catalog([ready, item])); h.click('[data-book="2"]');
    assert.match(h.root.innerHTML, /服务 &lt;不可用&gt;/);
    assert.match(h.root.innerHTML, /接口 &amp; 连接失败/);
    assert.match(h.root.innerHTML, /&lt;img src=x onerror=alert\(1\)&gt;/);
    assert.doesNotMatch(h.root.innerHTML, /<img src=x/);
    assert.equal((h.root.innerHTML.match(/服务 &lt;不可用&gt;/g) ?? []).length, 1);
    h.view.dispose();
  }
});

test('private material feedback stays on its own row and upload overlay retains the actual cover', t => {
  const book={...privateBook, title:'我的封面', color:'#89977e', updating:true, material_status:'failed',
    materials:[{id:'bad',filename:'异常.pdf',status:'failed'},{id:'working',filename:'解析.pdf',status:'processing',busy:true},{id:'good',filename:'完成.pdf',status:'ready'}]};
  const h=harness({},catalog([book],book.id));
  t.after(()=>h.view.dispose());
  assert.doesNotMatch(h.root.innerHTML,/部分新增材料未能完成|新材料正在处理|<small>处理中/);
  assert.match(h.root.innerHTML,/data-material-state="failed"[^>]*aria-label="材料处理有问题"/);
  assert.match(h.root.innerHTML,/data-material-state="processing"[^>]*aria-label="材料正在解析"/);
  assert.equal((h.root.innerHTML.match(/data-material-state=/g)??[]).length,2);
  assert.match(h.root.innerHTML, /tp-append-cover-art[\s\S]*?--book-color:#89977e[\s\S]*?<strong>我的封面<\/strong>/);
  assert.match(h.root.innerHTML,/tp-append-cover-action/);
  h.view.dispose();
});


test('polling replaces nodes without losing the same textbook reading position or expanded material list', async t=>{
 const callbacks=[];
 t.mock.method(globalThis,'setTimeout',fn=>{callbacks.push(fn);return callbacks.length;});
 t.mock.method(globalThis,'clearTimeout',()=>{});
 const material={id:'scroll-material',filename:'第一课.pdf',status:'processing',busy:true};
 const before={...ready,id:'scroll-book',custom:true,updating:true,materials:[material]};
 const after={...before,materials:[{...material,status:'ready',busy:false}]};
 const h=harness({list:async()=>catalog([after],after.id)},catalog([before],before.id),'books',true);
 t.after(()=>h.view.dispose());
 h.element('.tp-detail').scrollTop=154;
 h.element('.tp-shelf').scrollLeft=17;
 h.element('.tp-material-history').open=true;
 h.element('.tp-material-history .tp-custom-files').scrollTop=83;
 const old=h.element('.tp-detail');
 await callbacks[0]();
 assert.notEqual(h.element('.tp-detail'),old);
 assert.equal(h.element('.tp-detail').scrollTop,154);
 assert.equal(h.element('.tp-shelf').scrollLeft,17);
 assert.equal(h.element('.tp-material-history').open,true);
 assert.equal(h.element('.tp-material-history .tp-custom-files').scrollTop,83);
 assert.doesNotMatch(h.root.innerHTML,/data-material-state="processing"/);
});
