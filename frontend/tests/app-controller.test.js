import test from "node:test";
import assert from "node:assert/strict";
import { bindAudioEvents, bindStudyPanelEvents, createAppController, filterDeckByLevel, positionForDeck } from "../app.js";
import { createAuthSession } from '../lib/auth-session.js';
import { createMeaningPracticeController } from '../meaning-practice-app.js';

const cards = [
  { id: "n3-a", source: { level: "N3" } },
  { id: "n2-a", source: { level: "N2" } },
  { id: "n3-b", source: { level: "N3" } },
  { id: "missing", source: { level: null } }
];
const preferences = { sound_enabled: true, volume: 70, show_reading: true, autoplay_title_audio: false, autoplay_example_audio: false, theme: 'system' };
const preferenceCard = { id: 'pref-card', source: { level: 'N2' }, audio: { title: { url: '/title.mp3' } }, content: { grammar: '語法', reading: 'ごほう', usages: [{ meaning: '语法', example: { ja: '例文', zh: '例句', audio: { url: '/example.mp3' } } }] } };

test('puzzle click selects the daily grammar count and outside click or repeated click restores the month summary',async()=>{
 const h=appHarness('#/rewards'),events=new Map();
 const piece={dataset:{puzzleDate:'2026-11-05'},addEventListener:(_type,fn)=>events.set('piece',fn)};
 h.root.querySelectorAll=selector=>selector==='[data-puzzle-date]'?[piece]:[];
 h.root.querySelector=selector=>selector==='[data-puzzle-clear]'?{addEventListener:(_type,fn)=>events.set('clear',fn)}:null;
 const data={status:'available',year_month:'2026-11',learning_days_total:2,month_grammar_completed:4,calendar:[{date:'2026-11-05',day:5,mark:'solid',grammar_completed:3}],pieces:[],months:[]};
 createAppController({...h,loadPuzzles:async()=>data}).start();await new Promise(r=>setImmediate(r));
 assert.match(h.root.innerHTML,/本月共学习2天，学习语法4个/);
 events.get('piece')({stopPropagation(){}});assert.match(h.root.innerHTML,/学习语法3个/);assert.doesNotMatch(h.root.innerHTML,/本月共学习/);
 events.get('clear')({target:{closest:()=>null}});assert.match(h.root.innerHTML,/本月共学习2天，学习语法4个/);
 events.get('piece')({stopPropagation(){}});events.get('piece')({stopPropagation(){}});
 assert.match(h.root.innerHTML,/本月共学习2天，学习语法4个/);
});

test('knowledge cards end after advancing beyond the last card and return home with one completion sound',async()=>{
  const harness=appHarness('#/learning/cards');let sounds=0,exit;
  harness.root.querySelector=selector=>selector==="[data-action='exit']"?{addEventListener:(_type,fn)=>{exit=fn;}}:null;
  const controller=createAppController({...harness,loadCards:async()=>({cards:[preferenceCard]}),audioPlayer:{stop(){},dispose(){},autoplay(){},completion(){sounds++;}}});
  controller.start();await new Promise(r=>setImmediate(r));
  harness.listeners.get('keydown')({key:'ArrowRight'});
  assert.match(harness.root.innerHTML,/練習は終わりました/);assert.match(harness.root.innerHTML,/>返回首页<\/button>/);
  harness.listeners.get('keydown')({key:'ArrowRight'});assert.equal(sounds,1);
  exit();assert.equal(harness.windowLike.location.hash,'#/learning');
});

test('card browser previews reveal on tap but not audio clicks or swipe-generated clicks, and every next card previews with title-only autoplay',async()=>{
  const harness=appHarness('#/learning/cards');const events=new Map(),plays=[];
  const el={scrollTop:0,addEventListener:(type,fn)=>events.set(type,fn),scrollTo(){},setAttribute(){},focus(){}};
  harness.root.querySelector=s=>s==="[data-role='grammar-card']"?el:null;
  const controller=createAppController({...harness,loadCards:async()=>({cards:[preferenceCard,{...preferenceCard,id:'next'}]}),
    audioPlayer:{stop(){},dispose(){},autoplay:(clips,prefs)=>plays.push({clips,prefs})}});
  controller.start();await new Promise(r=>setImmediate(r));
  assert.match(harness.root.innerHTML,/grammar-card--preview/);
  assert.equal(plays[0].clips.length,1);assert.equal(plays[0].clips[0].kind,'title');
  assert.equal(plays[0].prefs.autoplay_title_audio,true);
  events.get('click')({target:{closest:()=>({})}});
  assert.match(harness.root.innerHTML,/grammar-card--preview/);
  events.get('click')({target:{closest:()=>null}});
  assert.doesNotMatch(harness.root.innerHTML,/grammar-card--preview/);
  assert.equal(plays.length,1,'revealing details must not replay the title');
  events.get('click')({target:{closest:()=>null}});
  assert.match(harness.root.innerHTML,/grammar-card--preview/);
  assert.equal(plays.length,1,'switching back must not replay the title');
  events.get('keydown')({target:el,key:'Enter',preventDefault(){}});
  assert.doesNotMatch(harness.root.innerHTML,/grammar-card--preview/);
  events.get('keydown')({target:el,key:' ',preventDefault(){}});
  assert.match(harness.root.innerHTML,/grammar-card--preview/);
  events.get('pointerdown')({clientX:200,clientY:100,pointerId:1});
  events.get('pointerup')({clientX:350,clientY:100,pointerId:1});
  assert.match(harness.root.innerHTML,/data-card-id="next"/);
  assert.match(harness.root.innerHTML,/grammar-card--preview/);
  events.get('click')({target:{closest:()=>null}});
  assert.match(harness.root.innerHTML,/grammar-card--preview/);
  assert.equal(plays.length,2);
});

test('the real App settings route follows a disposed save after leaving and reopening', async () => {
  const harness = appHarness('#/me/settings'); let submit, finishSettings;
  harness.accountApi.updatePreferences = () => new Promise(resolve => { finishSettings = () => resolve({ preferences: { ...preferences, volume: 55, show_reading: false } }); });
  const form = { dataset: { personalForm: 'preferences' }, elements: { namedItem: name => name in preferences ? { value: String(preferences[name]), checked: preferences[name] } : null }, addEventListener(_type, handler) { submit = handler; } };
  harness.root.querySelectorAll = selector => selector === '[data-personal-form]' ? [form] : [];
  const controller = createAppController(harness);
  controller.start(); await new Promise(resolve => setImmediate(resolve)); submit({ preventDefault() {} });
  harness.windowLike.location.hash = '#/me/about'; controller.renderRoute();
  harness.windowLike.location.hash = '#/me/settings'; controller.renderRoute(); await new Promise(resolve => setImmediate(resolve));
  assert.match(harness.root.innerHTML, /name="volume"[^>]*value="70"/);
  finishSettings(); await new Promise(resolve => setImmediate(resolve));
  assert.match(harness.root.innerHTML, /name="volume"[^>]*value="55"/);
  assert.doesNotMatch(harness.root.innerHTML, /name="show_reading" checked/);
});

for (const moment of ['wrong-answer', 'pending-completion']) test(`a delayed settings save preserves the real meaning controller at ${moment}`, async () => {
  const harness = appHarness('#/me/settings'); let submit, finishSettings, finishQuestion;
  const instances = [], completions = []; let starts = 0;
  harness.accountApi.updatePreferences = () => new Promise(resolve => { finishSettings = () => resolve({ preferences: { ...preferences, show_reading: false } }); });
  const form = { dataset: { personalForm: 'preferences' }, elements: { namedItem: name => name in preferences ? { value: String(preferences[name]), checked: preferences[name] } : null }, addEventListener(_type, handler) { submit = handler; } };
  harness.root.querySelectorAll = selector => selector === '[data-personal-form]' ? [form] : [];
  const deck = [0, 1, 2, 3].map(index => ({ ...preferenceCard, id: `card-${index}`, content: { ...preferenceCard.content, grammar:`語法${index}`, usages: [{ ...preferenceCard.content.usages[0], meaning: `含义 ${index}` }] } }));
  const progress = {
    async recordWrong() {},
    async start(type, level, ids) { assert.equal(type, 'meaning'); assert.equal(level, 'N2'); starts++; return { id: 'round', items: ids.map((id, position) => ({ question_id: id, position, status: 'pending' })) }; },
    completeQuestion(...args) { completions.push(args); return moment === 'pending-completion' ? new Promise(resolve => { finishQuestion = resolve; }) : Promise.resolve({}); },
    async completeSession() { return { reward: null }; }
  };
  const controller = createAppController({ ...harness, practiceProgress: progress, loadCards: async () => ({ cards: deck }), createPractice: options => { const practice = createMeaningPracticeController({ ...options, random: () => 0.4 }); instances.push(practice); return practice; } });
  controller.start(); await new Promise(resolve => setImmediate(resolve)); submit({ preventDefault() {} });
  harness.windowLike.location.hash = '#/learning/meaning-practice'; controller.renderRoute(); await new Promise(resolve => setImmediate(resolve));
  let practice = instances.at(-1); const question = practice.view.session.questions[0];
  practice.answer(moment === 'wrong-answer' ? question.options.find(option => option.id !== question.correctOptionId).id : question.correctOptionId);
  const before = practice.view;
  finishSettings(); await new Promise(resolve => setImmediate(resolve));
  assert.equal(starts, 1, 'preference confirmation must not start another backend round');
  assert.equal(instances.length, 1); assert.equal(instances[0].view, before, 'the exact current view/session remains owned by the original controller');
  assert.doesNotMatch(harness.root.innerHTML, /class="practice-reading"/);
  practice = instances.at(-1);
  if (moment === 'wrong-answer') {
    assert.equal(practice.view.session.attemptCount, 1); assert.equal(practice.view.session.hadWrongAnswer, true);
    practice.answer(question.correctOptionId); assert.equal(practice.view.kind, 'review');
    practice.resume(); practice.answer(question.correctOptionId); await new Promise(resolve => setImmediate(resolve));
    assert.deepEqual(completions, [['round', 'card-0::0', false]], 'completion retains first wrong attribution after review/resume');
  } else {
    practice.answer(question.correctOptionId); assert.equal(completions.length, 1, 'pending persistence continues to guard duplicate answering');
    finishQuestion({}); await new Promise(resolve => setImmediate(resolve)); assert.equal(practice.view.session.currentIndex, 1);
    assert.deepEqual(completions, [['round', 'card-0::0', true]]);
  }
});

test('a late settings confirmation preserves current card position panel and scroll without replay', async () => {
  const harness = appHarness('#/me/settings'); let submit, finishSettings, html = '', loads = 0, autoplay = 0;
  const track = { style: {} }, panel = { dataset: { activePanel: '0' }, addEventListener() {} }, cardElement = { scrollTop: 0, addEventListener() {}, scrollTo({ top }) { this.scrollTop = top; } };
  const dots = [0, 1].map(index => ({ dataset: { panelIndex: String(index) }, classList: { toggle() {} }, addEventListener() {} }));
  panel.querySelectorAll = selector => selector === '[data-panel-kind]' ? [{}, {}] : dots;
  panel.querySelector = selector => selector === "[data-role='panel-track']" ? track : { setAttribute() {} };
  Object.defineProperty(harness.root, 'innerHTML', { get: () => html, set: value => { html = value; panel.dataset.activePanel = '0'; cardElement.scrollTop = 0; track.style.transform = ''; } });
  harness.accountApi.updatePreferences = () => new Promise(resolve => { finishSettings = () => resolve({ preferences: { ...preferences, show_reading: false } }); });
  const form = { dataset: { personalForm: 'preferences' }, elements: { namedItem: name => name in preferences ? { value: String(preferences[name]), checked: preferences[name] } : null }, addEventListener(_type, handler) { submit = handler; } };
  harness.root.querySelectorAll = selector => selector === '[data-personal-form]' ? [form] : selector === "[data-role='study-panel']" ? [panel] : [];
  harness.root.querySelector = selector => selector === "[data-role='grammar-card']" ? cardElement : null;
  const controller = createAppController({ ...harness, audioPlayer: { stop() {}, dispose() {}, autoplay() { autoplay++; } }, loadCards: async () => { loads++; return { cards: [preferenceCard, { ...preferenceCard, id: 'next' }] }; } });
  controller.start(); await new Promise(resolve => setImmediate(resolve)); submit({ preventDefault() {} });
  harness.windowLike.location.hash = '#/learning/cards'; controller.renderRoute(); await new Promise(resolve => setImmediate(resolve));
  harness.listeners.get('keydown')({ key: 'ArrowRight' }); panel.dataset.activePanel = '1'; cardElement.scrollTop = 147;
  finishSettings(); await new Promise(resolve => setImmediate(resolve));
  assert.match(html, /data-card-id="next"/); assert.doesNotMatch(html, /data-role="grammar-reading"/);
  assert.equal(loads, 1); assert.equal(panel.dataset.activePanel, '1'); assert.equal(track.style.transform, 'translateX(-100%)'); assert.equal(cardElement.scrollTop, 147); assert.equal(autoplay, 2);
});

for (const theme of ['system', 'light']) test(`${theme} renders light appearance while keeping the server theme preference`, async () => {
  const harness = appHarness('#/learning/cards'); harness.root.style = {};
  harness.accountApi.preferences = async () => ({ preferences: { ...preferences, theme } });
  const controller = createAppController({ ...harness, loadCards: async () => ({ cards: [preferenceCard] }) });
  controller.start(); await new Promise(resolve => setImmediate(resolve));
  assert.equal(harness.root.style.colorScheme, 'light'); assert.equal(controller.authSession.getState().preferences.theme, theme);
});

test('focus during initial preference load restarts the superseded read even for the same account', async () => {
  const harness = appHarness('#/learning/cards'); const reads = [];
  harness.accountApi.preferences = () => new Promise(resolve => reads.push(resolve));
  const controller = createAppController({ ...harness, loadCards: async () => ({ cards: [preferenceCard] }) });
  controller.start(); await new Promise(resolve => setImmediate(resolve));
  // A forced authoritative identity refresh invalidates the earlier request.
  await controller.authSession.refresh({ force: true });
  harness.listeners.get('focus')(); await new Promise(resolve => setImmediate(resolve));
  assert.equal(reads.length, 2);
  reads[1]({ preferences }); await new Promise(resolve => setImmediate(resolve));
  reads[0]({ preferences: { ...preferences, show_reading: false } }); await new Promise(resolve => setImmediate(resolve));
  assert.match(harness.root.innerHTML, /data-role="grammar-reading"/);
});

test('real card browsing autoplays only the grammar title, even when example autoplay is enabled', async () => {
  const harness = appHarness('#/learning/cards'); const audios = [];
  harness.accountApi.preferences = async () => ({ preferences: { ...preferences, autoplay_title_audio: true, autoplay_example_audio: true } });
  harness.windowLike.Audio = class {
    constructor(url) { this.url = url; this.events = {}; this.currentTime = 0; audios.push(this); }
    addEventListener(type, handler) { this.events[type] = handler; }
    pause() {} play() { return Promise.resolve(); }
  };
  const controller = createAppController({ ...harness, loadCards: async () => ({ cards: [preferenceCard, { ...preferenceCard, id: 'next' }] }) });
  controller.start(); await new Promise(resolve => setImmediate(resolve));
  assert.deepEqual(audios.map(audio => audio.url), ['/title.mp3']);
  audios[0].events.ended(); await new Promise(resolve => setImmediate(resolve));
  assert.deepEqual(audios.map(audio => audio.url), ['/title.mp3']);
  harness.listeners.get('keydown')({ key: 'ArrowRight' }); assert.equal(audios.length, 2);
  harness.windowLike.location.hash = '#/learning'; controller.renderRoute();
  audios[1].events.ended(); await new Promise(resolve => setImmediate(resolve)); assert.equal(audios.length, 2);
});

test('embedded practice receives the immutable preferences and does not autoplay again on feedback repaint', async () => {
  const harness = appHarness(); let changed, received, starts = 0;
  harness.accountApi.preferences = async () => ({ preferences: { ...preferences, autoplay_title_audio: true } });
  const controller = createAppController({ ...harness, audioPlayer: { stop() {}, dispose() {}, autoplay() { starts++; } }, createPractice: options => { changed = options.onChange; return { start() {} }; }, renderPractice: (_view, options) => { received = options.preferences; return 'practice'; } });
  controller.start(); await new Promise(resolve => setImmediate(resolve));
  const view = { kind: 'question', session: { currentIndex: 0, questions: [{ id: 'q', card: preferenceCard }] } };
  changed(view); changed(view);
  assert.equal(Object.isFrozen(received), true); assert.equal(received.volume, 70); assert.equal(starts, 1);
});

test('meaning enters every new grammar with title autoplay even when autoplay preference is off', async () => {
  const harness = appHarness(); let changed; const plays=[];
  const controller = createAppController({...harness,
    audioPlayer:{stop(){},dispose(){},autoplay:(clips,prefs)=>plays.push({clips,prefs})},
    createPractice:options=>{changed=options.onChange; return {start(){}};},renderPractice:()=>''});
  controller.start(); await new Promise(resolve=>setImmediate(resolve));
  const show=id=>changed({kind:'question',session:{currentIndex:0,questions:[{id,card:{...preferenceCard,id}}]}});
  show('first'); show('first'); show('second');
  assert.equal(plays.length,2);
  for (const play of plays) {
    assert.equal(play.prefs.autoplay_title_audio,true);
    assert.equal(play.prefs.sound_enabled,true);
    assert.deepEqual(play.clips.map(clip=>clip.kind),['title']);
  }
});

test('meaning answer sounds fire once per feedback and never during history review', async () => {
  const harness=appHarness(); let changed; const sounds=[];
  const controller=createAppController({...harness,audioPlayer:{stop(){},dispose(){},autoplay(){},feedback:correct=>sounds.push(correct)},
    createPractice:options=>{changed=options.onChange;return {start(){}};},renderPractice:()=>''});
  controller.start();await new Promise(resolve=>setImmediate(resolve));
  const session={currentIndex:0,questions:[{id:'q',card:preferenceCard}],selectedOptionId:'wrong',feedback:'wrong'};
  changed({kind:'question',session});changed({kind:'question',session});
  changed({kind:'question',session:{...session,selectedOptionId:'right',feedback:'correct'}});
  changed({kind:'history-review',session});
  assert.deepEqual(sounds,[false,true]);
});

test('meaning completion chime plays only on entry, not on repaint, and home exits to learning', async () => {
  const harness=appHarness(); let changed, sounds=0, exit; const buttons=[];
  harness.root.querySelectorAll=selector=>selector==='button'?buttons:[];
  const controller=createAppController({...harness,audioPlayer:{stop(){},dispose(){},autoplay(){},completion:prefs=>{assert.equal(prefs.volume,70);sounds++;}},
    createPractice:options=>{changed=options.onChange;return {start(){},chooseLevel(){options.onChange({kind:'exit'});}};}});
  controller.start();await new Promise(resolve=>setImmediate(resolve));
  buttons.push({dataset:{action:'choose-level'},addEventListener:(_type,fn)=>{exit=fn;}});
  const view={kind:'complete',session:{questions:[],completedQuestionIds:[]}};
  changed(view);changed(view);assert.equal(sounds,1);
  assert.match(harness.root.innerHTML,/>返回首页<\/button>/);
  exit({currentTarget:buttons[0]});assert.equal(harness.windowLike.location.hash,'#/learning');
});

test('meaning remedial detail autoplays its title and taps return to the question without hijacking audio controls', async () => {
  const harness = appHarness(); let changed, returns = 0; const plays = [], handlers = new Map();
  const detail = { setAttribute() {}, addEventListener: (type, handler) => handlers.set(type, handler) };
  harness.root.querySelector = selector => selector === '[data-role="grammar-card"]' ? detail : null;
  const controller = createAppController({ ...harness,
    audioPlayer: { stop() {}, dispose() {}, autoplay: (clips, prefs) => plays.push({ clips, prefs }) },
    createPractice: options => { changed = options.onChange; return { start() {}, returnToQuestion() { returns++; } }; }, renderPractice: () => '' });
  controller.start(); await new Promise(resolve => setImmediate(resolve));
  const session = { currentIndex: 0, questions: [{ id: 'q', card: preferenceCard }] };
  changed({ kind: 'question', session }); changed({ kind: 'review', session });
  assert.equal(plays.length, 2);
  assert.equal(plays[1].prefs.autoplay_title_audio, true);
  assert.deepEqual(plays[1].clips.map(clip => clip.kind), ['title']);
  handlers.get('click')({ target: { closest: () => ({}) } }); assert.equal(returns, 0);
  handlers.get('click')({ target: { closest: () => null } }); assert.equal(returns, 1);
  handlers.get('keydown')({ target: detail, key: 'Enter', preventDefault() {} }); assert.equal(returns, 2);
});

test('an accepted late settings save immediately mutes current audio and cancels its queued example', async () => {
  const harness = appHarness('#/me/settings'); let save, finish; const audios = [];
  const settings = { ...preferences, autoplay_title_audio: true, autoplay_example_audio: true };
  harness.accountApi.preferences = async () => ({ preferences: settings });
  harness.accountApi.updatePreferences = () => new Promise(resolve => { finish = () => resolve({ preferences: { ...settings, sound_enabled: false } }); });
  const form = { dataset: { personalForm: 'preferences' }, elements: { namedItem: name => name in settings ? { value: String(settings[name]), checked: name === 'sound_enabled' ? false : settings[name] } : null }, addEventListener(_type, handler) { save = handler; } };
  harness.root.querySelectorAll = selector => selector === '[data-personal-form]' ? [form] : [];
  harness.windowLike.Audio = class {
    constructor(url) { this.url = url; this.events = {}; this.currentTime = 0; this.paused = false; audios.push(this); }
    addEventListener(type, handler) { this.events[type] = handler; }
    pause() { this.paused = true; } play() { return Promise.resolve(); }
  };
  const controller = createAppController({ ...harness, loadCards: async () => ({ cards: [preferenceCard] }) });
  controller.start(); await new Promise(resolve => setImmediate(resolve));
  save({ preventDefault() {} }); harness.windowLike.location.hash = '#/learning/cards'; controller.renderRoute(); await new Promise(resolve => setImmediate(resolve));
  assert.equal(audios.length, 1);
  finish(); await new Promise(resolve => setImmediate(resolve));
  assert.equal(audios[0].paused, true); assert.match(harness.root.innerHTML, /声音已关闭/);
  audios[0].events.ended(); await new Promise(resolve => setImmediate(resolve)); assert.equal(audios.length, 1);
});

test('rebinding repainted audio controls restores the current accessible playback state', () => {
  const attributes = {};
  const button = { dataset: { audioKey: 'pref-card:title', audioUrl: '/title.mp3' }, addEventListener() {}, classList: { toggle(name, value) { attributes[name] = value; } }, setAttribute(name, value) { attributes[name] = value; } };
  const root = { querySelectorAll: () => [button] };
  bindAudioEvents(root, { state: () => ({ key: 'pref-card:title', status: 'playing' }) }, preferences);
  assert.equal(attributes['aria-pressed'], 'true'); assert.equal(attributes['is-playing'], true);
});

test('visible example panel entry plays only its example and repeated panel selection does not restart it', async () => {
  const harness = appHarness('#/learning/cards'); const callbacks = [], starts = [];
  const dots = [0, 1].map(index => ({ dataset: { panelIndex: String(index) }, classList: { toggle() {} }, addEventListener(_type, handler) { callbacks[index] = handler; } }));
  const button = { dataset: { audioKey: 'pref-card:example:0', audioUrl: '/example.mp3' }, disabled: false };
  const slides = [{ querySelector: () => button }, { querySelector: () => null }];
  const panel = { dataset: { activePanel: '0' }, addEventListener() {}, querySelector: selector => selector === "[data-role='panel-track']" ? { style: {} } : { setAttribute() {} }, querySelectorAll: selector => selector === '[data-panel-kind]' ? slides : dots };
  harness.root.querySelectorAll = selector => selector === "[data-role='study-panel']" ? [panel] : [];
  const controller = createAppController({ ...harness, audioPlayer: { stop() {}, dispose() {}, autoplay(clips) { starts.push(clips); } }, loadCards: async () => ({ cards: [preferenceCard] }) });
  controller.start(); await new Promise(resolve => setImmediate(resolve));
  callbacks[1]({ stopPropagation() {} }); callbacks[0]({ stopPropagation() {} });
  assert.deepEqual(starts.at(-1), [{ kind: 'example', key: 'pref-card:example:0', url: '/example.mp3' }]);
  assert.equal(starts.length, 2); callbacks[0]({ stopPropagation() {} }); assert.equal(starts.length, 2);
});

test('card rendering waits for immutable server preferences and passes them to audio consumers', async () => {
  const harness = appHarness('#/learning/cards'); let release, click, injected;
  const source = { ...preferences, show_reading: false };
  harness.accountApi.preferences = () => new Promise(resolve => { release = resolve; });
  harness.root.querySelectorAll = selector => selector === '[data-audio-url]' ? [{ dataset: { audioKey: 'pref-card:title', audioUrl: '/title.mp3' }, addEventListener(_type, handler) { click = handler; } }] : [];
  const player = { stop() {}, toggle(_key, _url, settings) { injected = settings; }, dispose() {} };
  const controller = createAppController({ ...harness, audioPlayer: player, loadCards: async () => ({ cards: [preferenceCard] }) });
  controller.start(); await new Promise(resolve => setImmediate(resolve));
  assert.match(harness.root.innerHTML, /正在加载个人设置/); assert.doesNotMatch(harness.root.innerHTML, /data-role="grammar-reading"/);
  release({ preferences: source }); await new Promise(resolve => setImmediate(resolve));
  assert.doesNotMatch(harness.root.innerHTML, /data-role="grammar-reading"/); assert.match(harness.root.innerHTML, /語法/);
  source.volume = 99; click({ stopPropagation() {} });
  assert.equal(injected.volume, 70); assert.equal(Object.isFrozen(injected), true);
});

test('preference load failure exposes account retry before rendering any learning controls', async () => {
  const harness = appHarness('#/learning/cards'); let fail = true, retry, loads = 0;
  harness.accountApi.preferences = async () => { if (fail) throw { code: 'network_error' }; return { preferences }; };
  harness.root.querySelector = selector => selector === "[data-action='retry-preferences']" ? { addEventListener(_type, handler) { retry = handler; } } : null;
  const controller = createAppController({ ...harness, loadCards: async () => { loads++; return { cards: [preferenceCard] }; } });
  controller.start(); await new Promise(resolve => setImmediate(resolve));
  assert.match(harness.root.innerHTML, /role="alert"/); assert.match(harness.root.innerHTML, /个人设置加载失败/); assert.equal(loads, 0);
  fail = false; retry(); await new Promise(resolve => setImmediate(resolve)); assert.match(harness.root.innerHTML, /語法/); assert.equal(loads, 1);
});

test('keyboard navigation cannot bypass the preference gate with a cached card deck', async () => {
  const harness = appHarness('#/learning/cards'); let release;
  const controller = createAppController({ ...harness, loadCards: async () => ({ cards: [preferenceCard] }) });
  controller.start(); await new Promise(resolve => setImmediate(resolve));
  harness.accountApi.preferences = () => new Promise(resolve => { release = resolve; });
  await controller.authSession.refresh({ force: true }); controller.renderRoute();
  const loading = harness.root.innerHTML;
  harness.listeners.get('keydown')({ key: 'ArrowRight' }); assert.equal(harness.root.innerHTML, loading);
  release({ preferences }); await new Promise(resolve => setImmediate(resolve)); assert.match(harness.root.innerHTML, /語法/);
});

test('late preference loads cannot repaint a newer account or restore its old controls', async () => {
  const harness = appHarness('#/learning/cards'); const reads = []; let userId = 'a';
  harness.accountApi.me = async () => ({ user: { id: userId, status: 'active', email_verified_at: '2026-10-10' } });
  harness.accountApi.preferences = () => new Promise(resolve => reads.push(resolve));
  const controller = createAppController({ ...harness, loadCards: async () => ({ cards: [preferenceCard] }) });
  controller.start(); await new Promise(resolve => setImmediate(resolve));
  userId = 'b'; harness.listeners.get('focus')(); await new Promise(resolve => setImmediate(resolve));
  assert.equal(reads.length, 2);
  reads[1]({ preferences: { ...preferences, show_reading: false } }); await new Promise(resolve => setImmediate(resolve));
  reads[0]({ preferences }); await new Promise(resolve => setImmediate(resolve));
  assert.doesNotMatch(harness.root.innerHTML, /data-role="grammar-reading"/); assert.equal(controller.authSession.getState().preferences.show_reading, false);
});

test("filters display cards by the shared level without mutating the deck", () => {
  const deck = { schema_version: "1.2", cards };
  const result = filterDeckByLevel(deck, "N3");
  assert.deepEqual(result.cards.map(card => card.id), ["n3-a", "n3-b"]);
  assert.equal(deck.cards.length, 4);
});

test("learning home reads published source.book_title without losing page display", async () => {
  const harness = appHarness("#/learning");
  let release;
  const controller = createAppController({ ...harness, loadCards: () => new Promise(resolve => { release = resolve; }) });
  controller.start();
  await new Promise(resolve => setImmediate(resolve));
  assert.match(harness.root.innerHTML, /正在加载教材/);
  release({ cards: [{ id: "book-a", source: { display: "第80页语法", book_title: "蓝宝书", level: "N2" } }] });
  await new Promise(resolve => setImmediate(resolve));
  assert.match(harness.root.innerHTML, /蓝宝书/);
  assert.doesNotMatch(harness.root.innerHTML, /第80页语法|level-sheep/);
});

test('returning focus to learning home refreshes published totals and the matching card deck without starting a round',async()=>{
  const h=appHarness('#/learning');let total=12,catalogReads=0,deckReads=0,roundStarts=0;
  const textbookApi={list:async()=>{catalogReads++;return {selected_id:'book',items:[{id:'book',title:'教材',scope_title:'教材',status:'ready',levels:[],total,completed:2,grammar_total:total,grammar_completed:2,grammar_remaining:total-2,round:3,daily_goal:1}]};}};
  const app=createAppController({...h,textbookApi,loadCards:async()=>{deckReads++;return {cards:[{...preferenceCard,id:'first',source:{book_title:'教材'}},...(total>12?[{...preferenceCard,id:'new',source:{book_title:'教材'}}]:[])]};},practiceProgress:{startComprehensive(){roundStarts++;}}});
  app.start();await new Promise(resolve=>setImmediate(resolve));
  assert.match(h.root.innerHTML,/2 \/ 12 条/);assert.equal(catalogReads,1);assert.equal(deckReads,1);
  total=13;h.listeners.get('focus')();await new Promise(resolve=>setImmediate(resolve));
  assert.match(h.root.innerHTML,/2 \/ 13 条/);assert.match(h.root.innerHTML,/剩余 11 条/);assert.match(h.root.innerHTML,/Round 3/);
  assert.equal(catalogReads,2);assert.equal(deckReads,2);assert.equal(roundStarts,0);
  h.windowLike.location.hash='#/learning/cards';app.renderRoute();await new Promise(resolve=>setImmediate(resolve));
  h.listeners.get('keydown')({key:'ArrowRight'});
  assert.match(h.root.innerHTML,/data-card-id="new"/);
});

test('entering home again invalidates an old published deck as well as its catalogue',async()=>{
  const h=appHarness('#/learning');let total=1,reads=0;
  const textbookApi={list:async()=>({selected_id:'book',items:[{id:'book',title:'教材',scope_title:'教材',status:'ready',levels:[],total,completed:0,round:1,daily_goal:1}]})};
  const app=createAppController({...h,textbookApi,loadCards:async()=>{reads++;return {cards:[{...preferenceCard,source:{book_title:'教材'}}]};}});
  app.start();await new Promise(resolve=>setImmediate(resolve));
  total=2;app.renderRoute();await new Promise(resolve=>setImmediate(resolve));
  assert.equal(reads,2);assert.match(h.root.innerHTML,/0 \/ 2 张/);
});

test('selected textbook restores its own progress after a late previous request', async () => {
  const harness = appHarness('#/learning');
  const deck = { cards: [
    { id: 'a', source: { book_title: 'A', level: 'N1' } },
    { id: 'b', source: { book_title: 'B', level: 'N2' } }
  ] };
  let finishA;
  const calls = [];
  const progress = { startComprehensive(book) {
    calls.push(book);
    return book === 'A' && calls.length === 1
      ? new Promise(resolve => { finishA = resolve; })
      : Promise.resolve({ total: 2, completed: book === 'B' ? 1 : 0, round: book === 'B' ? 3 : 1 });
  } };
  const controller = createAppController({ ...harness, loadCards: async () => deck, practiceProgress: progress });
  controller.start();
  await new Promise(resolve => setImmediate(resolve));
  controller.scope.setCurrentBook('a', 'B');
  controller.renderRoute();
  await new Promise(resolve => setImmediate(resolve));
  assert.match(harness.root.innerHTML, /<h2 title="B">B<\/h2>/);
  assert.match(harness.root.innerHTML, /Round 3/);
  finishA({ total: 9, completed: 8, round: 5 });
  await new Promise(resolve => setImmediate(resolve));
  assert.match(harness.root.innerHTML, /<h2 title="B">B<\/h2>/);
  assert.match(harness.root.innerHTML, /1 \/ 2 张/);
  assert.deepEqual(calls, ['A', 'B']);
});

test("restores only positions that exist in the filtered deck", () => {
  assert.equal(positionForDeck(1, 2), 1);
  assert.equal(positionForDeck(9, 2), 0);
  assert.equal(positionForDeck(0, 0), 0);
});

function appHarness(hash = "#/learning/meaning-practice", savedLevel = "N2") {
  const listeners = new Map();
  const root = {
    innerHTML: "",
    addEventListener() {},
    contains: () => true,
    querySelector: () => null,
    querySelectorAll: () => []
  };
  const windowLike = {
    location: { hash },
    addEventListener(type, listener) { listeners.set(type, listener); },
    setTimeout(commit) { commit(); }
  };
  const storage = {
    getItem: () => savedLevel,
    setItem() {}
  };
  return { root, windowLike, storage, listeners, accountApi: { preferences: async () => ({ preferences }), me: async () => ({ user: { id: 'a', status: 'active', email_verified_at: '2026-10-10' } }) } };
}

test("mounts embedded meaning practice with the current shared level and exits home", async () => {
  const harness = appHarness();
  let options;
  const createPractice = received => {
    options = received;
    return {
      start() { options.onChange({ kind: "question" }); },
      chooseLevel() { options.onChange({ kind: "exit" }); }
    };
  };
  const controller = createAppController({
    ...harness,
    createPractice,
    renderPractice: view => `<p>${view.kind}</p>`
  });
  controller.start();
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(options.initialLevel, "N2");
  assert.match(harness.root.innerHTML, /question/);
  options.onChange({ kind: "exit" });
  assert.equal(harness.windowLike.location.hash, "#/learning");
});

test("ignores stale practice updates and creates a fresh controller after re-entry", async () => {
  const harness = appHarness();
  const changes = [];
  const createPractice = options => {
    changes.push(options.onChange);
    return { start() {} };
  };
  const controller = createAppController({ ...harness, createPractice, renderPractice: view => `<p>${view.kind}</p>` });
  controller.start();
  await new Promise(resolve => setImmediate(resolve));
  harness.windowLike.location.hash = "#/learning";
  controller.renderRoute();
  const learningMarkup = harness.root.innerHTML;
  changes[0]({ kind: "question" });
  assert.equal(harness.root.innerHTML, learningMarkup);

  harness.windowLike.location.hash = "#/learning/meaning-practice";
  controller.renderRoute();
  assert.equal(changes.length, 2);
});

test("empty card states let the learner return to the learning home", async () => {
  const harness = appHarness("#/learning/cards", "N4");
  let exit;
  const exitButton = { addEventListener(type, listener) { if (type === "click") exit = listener; } };
  harness.root.querySelector = selector => selector === "[data-action='exit']" ? exitButton : null;
  const controller = createAppController({
    ...harness,
    loadCards: async () => ({ schema_version: "1.2", cards: [] })
  });
  controller.start();
  await new Promise(resolve => setImmediate(resolve));
  assert.match(harness.root.innerHTML, /data-action="exit"/);
  assert.equal(typeof exit, "function");
  exit();
  assert.equal(harness.windowLike.location.hash, "#/learning");
});

test("practice detail panels respond to horizontal pointer swipes", () => {
  const listeners = new Map();
  let pointerCaptures = 0;
  const track = { style: {} };
  const dots = [0, 1].map(() => ({ classList: { toggle() {} }, addEventListener() {} }));
  const panel = {
    dataset: { activePanel: "0" },
    addEventListener(type, listener) { listeners.set(type, listener); },
    querySelector(selector) {
      if (selector === "[data-role='panel-track']") return track;
      if (selector === "[data-role='panel-dots']") return { setAttribute() {} };
      return null;
    },
    querySelectorAll(selector) {
      if (selector === "[data-panel-kind]") return [{}, {}];
      if (selector === "[data-role='panel-dot']") return dots;
      return [];
    },
    setPointerCapture() { pointerCaptures += 1; }
  };
  const root = { querySelectorAll: selector => selector === "[data-role='study-panel']" ? [panel] : [] };
  bindStudyPanelEvents(root);
  const event = (x, id = 1) => ({ clientX: x, clientY: 0, pointerId: id, stopPropagation() {}, preventDefault() {} });
  listeners.get("pointerdown")(event(100));
  listeners.get("pointerup")(event(20));
  assert.equal(panel.dataset.activePanel, "1");
  assert.equal(track.style.transform, "translateX(-100%)");
  assert.equal(pointerCaptures, 0);
});

test("connection practice replaces the placeholder and uses the shared level", async () => {
  const harness = appHarness("#/learning/connection-practice", "N2");
  const controller = createAppController({
    ...harness,
    loadCards: async () => ({
      schema_version: "1.2",
      cards: [{ id: "card-a__usage_1", parent_id: "card-a", source: { level: "N2" } }]
    }),
    loadConnections: async () => ({
      schema_version: "1.0",
      exercises: [{
        id: "exercise-a",
        cardId: "card-a",
        grammar: "～ようになる",
        sentenceBefore: "話せる",
        sentenceAfter: "なった。",
        translation: "变得会说了。",
        options: [
          { id: "option_1", text: "ように" },
          { id: "option_2", text: "ために" },
          { id: "option_3", text: "そうに" },
          { id: "option_4", text: "ことに" }
        ],
        correctOptionId: "option_1",
        explanation: "能力发生变化时使用ようになる。"
      }]
    })
  });
  controller.start();
  await new Promise(resolve => setImmediate(resolve));
  assert.match(harness.root.innerHTML, /話せる/);
  assert.match(harness.root.innerHTML, /learning-progress__value[^>]*>0\/1</);
  assert.doesNotMatch(harness.root.innerHTML, /正在准备中/);
});

test("published audio buttons use the shared player and route changes stop playback", async () => {
  const listeners = new Map();
  const audioButton = {
    dataset: { audioKey: "card-a:title", audioUrl: "/api/audio/public/1" },
    addEventListener(type, listener) { listeners.set(type, listener); },
    classList: { toggle() {} },
    setAttribute() {}
  };
  const harness = appHarness("#/learning/cards", "N2");
  harness.root.querySelectorAll = selector => selector === "[data-audio-url]" ? [audioButton] : [];
  const calls = [];
  const audioPlayer = { toggle(key, url) { calls.push(["toggle", key, url]); }, stop() { calls.push(["stop"]); }, dispose() {} };
  const controller = createAppController({
    ...harness,
    audioPlayer,
    loadCards: async () => ({ schema_version: "1.2", cards: [{
      id: "card-a",
      audio: { title: { url: "/api/audio/public/1" } },
      content: { grammar: "～ようになる", reading: "ようになる", variants: [], usages: [{ meaning: "变化", connection: null, collocations: [], example: { ja: null, reading: null, zh: null, highlights: [], audio: null }, notes: null }] },
      source: { level: "N2", display: "测试" },
      review: { status: "ready", issues: [] }
    }] })
  });
  controller.start();
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(typeof listeners.get("click"), "function");
  listeners.get("click")({ stopPropagation() {} });
  assert.deepEqual(calls.at(-1), ["toggle", "card-a:title", "/api/audio/public/1"]);
  harness.windowLike.location.hash = "#/learning";
  controller.renderRoute();
  assert.deepEqual(calls.at(-1), ["stop"]);
});

test('app checks identity before protected content and renders login without navigation', async () => {
  const harness = appHarness('#/rewards'); let loads = 0;
  const controller = createAppController({ ...harness, accountApi: { me: async () => { throw Object.assign(new Error(), { status: 401, code: 'session_expired' }); } }, loadPuzzles: async () => { loads++; } });
  controller.start(); await new Promise(resolve => setImmediate(resolve));
  assert.equal(harness.windowLike.location.hash, '#/login');
  controller.renderRoute();
  assert.match(harness.root.innerHTML, /name="email"/); assert.doesNotMatch(harness.root.innerHTML, /bottom-nav/); assert.equal(loads, 0);
});

test('a replaced learning session sends the learner to login and stale loads cannot repaint it', async t => {
  t.mock.method(console, 'error', () => {});
  const harness = appHarness('#/learning/cards');
  const accountApi = { ...harness.accountApi, me: async () => ({ user: { id: 'a', status: 'active', email_verified_at: '2026-10-10' } }) };
  const authSession = createAuthSession({ accountApi }); await authSession.refresh();
  const controller = createAppController({ ...harness, authSession, accountApi, loadCards: async () => { throw Object.assign(new Error(), { status: 401, code: 'session_replaced' }); } });
  controller.start(); await new Promise(resolve => setImmediate(resolve));
  assert.equal(harness.windowLike.location.hash, '#/login'); controller.renderRoute();
  assert.match(harness.root.innerHTML, /另一台设备/); assert.doesNotMatch(harness.root.innerHTML, /bottom-nav/);
});

test('late card loads cannot restore a previous account deck for keyboard navigation', async () => {
  const harness = appHarness('#/learning/cards'); const releases = []; let expired = false;
  const accountApi = { ...harness.accountApi, me: async () => { if (expired) throw Object.assign(new Error(), { status: 401, code: 'session_replaced' }); return { user: { id: 'a', status: 'active', email_verified_at: '2026-10-10' } }; } };
  const card = id => ({ id, content: { grammar: id, usages: [] }, source: { level: 'N2' } });
  const controller = createAppController({ ...harness, accountApi, loadCards: () => new Promise(resolve => releases.push(resolve)) });
  controller.start(); await new Promise(resolve => setImmediate(resolve));
  expired = true; harness.listeners.get('focus')(); await new Promise(resolve => setImmediate(resolve));
  expired = false;
  await controller.authSession.refresh();
  harness.windowLike.location.hash = '#/learning/cards'; controller.renderRoute();
  await new Promise(resolve => setImmediate(resolve));
  // First restore the current deck; a previous-account load then resolves late.
  releases.at(-1)({ cards: [card('current-account'),card('current-account-next')] }); await new Promise(resolve => setImmediate(resolve));
  releases[0]({ cards: [card('old-account')] }); await new Promise(resolve => setImmediate(resolve));
  harness.listeners.get('keydown')({ key: 'ArrowRight' });
  assert.match(harness.root.innerHTML, /current-account/); assert.doesNotMatch(harness.root.innerHTML, /old-account/);
});

test('returning to the app refreshes identity and discards another accounts cached deck', async () => {
  const harness = appHarness('#/learning/cards'); let userId = 'a', loads = 0;
  const accountApi = { ...harness.accountApi, me: async () => ({ user: { id: userId, status: 'active', email_verified_at: '2026-10-10' } }) };
  const controller = createAppController({ ...harness, accountApi, loadCards: async () => { loads++; return { cards: [] }; } });
  controller.start(); await new Promise(resolve => setImmediate(resolve)); assert.equal(loads, 1);
  userId = 'b'; harness.listeners.get('focus')(); await new Promise(resolve => setImmediate(resolve));
  assert.equal(loads, 2);
});

for (const [hash, code, target] of [
  ['#/learning/meaning-practice', 'session_replaced', '#/login'],
  ['#/rewards', 'account_disabled', '#/me/account-status'],
  ['#/rewards', 'account_pending_deletion', '#/me/account-status']
]) test(`the app handles ${code} returned while opening ${hash}`, async () => {
  const harness = appHarness(hash);
  const reject = async () => { throw Object.assign(new Error(), { status: code === 'session_replaced' ? 401 : 403, code }); };
  const controller = createAppController({ ...harness, loadCards: reject, loadPuzzles: reject });
  controller.start(); await new Promise(resolve => setImmediate(resolve));
  assert.equal(harness.windowLike.location.hash, target); assert.doesNotMatch(harness.root.innerHTML, /bottom-nav/);
  assert.match(harness.root.innerHTML, /另一台设备|停用|等待/);
});

test('a failed identity refresh offers retry without flashing protected content', async () => {
  const harness = appHarness('#/learning'); let fail = true, retry;
  harness.root.querySelector = selector => selector === "[data-action='retry-auth']" ? { addEventListener(_type, handler) { retry = handler; } } : null;
  const accountApi = { me: async () => { if (fail) throw Object.assign(new Error(), { code: 'network_error' }); return { user: { id: 'a', status: 'active', email_verified_at: '2026-10-10' } }; } };
  const controller = createAppController({ ...harness, accountApi });
  controller.start(); await new Promise(resolve => setImmediate(resolve));
  assert.match(harness.root.innerHTML, /无法确认登录状态/); assert.doesNotMatch(harness.root.innerHTML, /知识卡片|bottom-nav/);
  fail = false; retry(); await new Promise(resolve => setImmediate(resolve)); assert.match(harness.root.innerHTML, /教材加载失败|暂无已发布教材/);
});

test('overlapping focus and cancellation refreshes restore the intended route even when both responses finish together', async () => {
  const harness = appHarness('#/rewards'); const actions = new Map(), reads = []; let cancels = 0;
  const active = { id: 'a', status: 'active', email_verified_at: '2026-10-10' };
  const pending = { ...active, status: 'pending_deletion' };
  harness.root.querySelectorAll = selector => selector === '[data-auth-action]'
    ? ['cancel-deletion', 'logout'].map(action => ({ dataset: { authAction: action }, addEventListener(_type, handler) { actions.set(action, handler); } })) : [];
  const accountApi = { me: () => { if (!reads.length) { reads.push(null); return Promise.resolve({ user: pending }); } return new Promise(resolve => reads.push(resolve)); }, cancelDeletion: async () => { cancels++; return { status: 'active' }; } };
  const controller = createAppController({ ...harness, accountApi, loadPuzzles: async () => ({ status: 'unavailable', year_month: '2026-10', calendar: [], months: [] }) });
  controller.start(); await new Promise(resolve => setImmediate(resolve));
  assert.equal(harness.windowLike.location.hash, '#/me/account-status');
  harness.listeners.get('focus')(); actions.get('cancel-deletion')(); await new Promise(resolve => setImmediate(resolve));
  assert.equal(reads.length, 3);
  reads[1]({ user: pending }); reads[2]({ user: active }); await new Promise(resolve => setImmediate(resolve));
  assert.equal(harness.windowLike.location.hash, '#/rewards'); assert.equal(cancels, 1);
  assert.match(harness.root.innerHTML, /本月拼图尚未开放/);
});

test('personal center loads authoritative profile and summary inside the existing navigation', async () => {
  const harness = appHarness('#/me'); let release;
  const accountApi = { me: async () => ({ user: { id: 'a', nickname: '太郎', masked_email: 't***@example.com', avatar_key: 'avatar_01', status: 'active', email_verified_at: '2026-10-10' } }), summary: () => new Promise(resolve => { release = resolve; }) };
  const controller = createAppController({ ...harness, accountApi }); controller.start(); await new Promise(resolve => setImmediate(resolve));
  assert.match(harness.root.innerHTML, /正在加载/); assert.doesNotMatch(harness.root.innerHTML, />0</);
  release({ cumulative_learning_days: 12, puzzle_reward_count: 4 }); await new Promise(resolve => setImmediate(resolve));
  assert.match(harness.root.innerHTML, /太郎/); assert.match(harness.root.innerHTML, /学习天数/); assert.match(harness.root.innerHTML, /bottom-nav/); assert.doesNotMatch(harness.root.innerHTML, /正在准备中/);
});

test('direct personal subpage has parent navigation and account guard retains its exact intended route', async () => {
  const harness = appHarness('#/me/settings'); let signedIn = false;
  const accountApi = { me: async () => { if (!signedIn) throw { status: 401, code: 'session_expired' }; return { user: { id: 'a', status: 'active', email_verified_at: '2026-10-10' } }; }, login: async () => { signedIn = true; return { user: { id: 'a', status: 'active', email_verified_at: '2026-10-10' } }; }, preferences: async () => ({ preferences: { sound_enabled: true, volume: 70, show_reading: true, autoplay_title_audio: false, autoplay_example_audio: false, theme: 'system' } }) };
  const controller = createAppController({ ...harness, accountApi }); controller.start(); await new Promise(resolve => setImmediate(resolve));
  assert.equal(harness.windowLike.location.hash, '#/login'); assert.equal(await controller.authSession.login({}), '#/me/settings');
  harness.windowLike.location.hash = '#/me/settings'; controller.renderRoute(); await new Promise(resolve => setImmediate(resolve));
  assert.match(harness.root.innerHTML, /声音总开关/); assert.match(harness.root.innerHTML, /class="icon-button personal-back"[^>]*data-route="me"[^>]*aria-label="返回我的"/); assert.match(harness.root.innerHTML, /data-route="me" aria-current="page"/);
});

test('replaced personal-center request clears identity and renders the login explanation', async () => {
  const harness = appHarness('#/me');
  const accountApi = { ...harness.accountApi, summary: async () => { throw { code: 'session_replaced', status: 401 }; } };
  const controller = createAppController({ ...harness, accountApi }); controller.start(); await new Promise(resolve => setImmediate(resolve));
  assert.equal(harness.windowLike.location.hash, '#/login'); assert.match(harness.root.innerHTML, /另一台设备/); assert.doesNotMatch(harness.root.innerHTML, /bottom-nav/);
});

test('leaving personal center prevents a late private response from repainting the new page', async () => {
  const harness = appHarness('#/me'); let release;
  const controller = createAppController({ ...harness, loadCards: async () => ({ cards: [] }), accountApi: { ...harness.accountApi, summary: () => new Promise(resolve => { release = resolve; }) } }); controller.start(); await new Promise(resolve => setImmediate(resolve));
  harness.windowLike.location.hash = '#/learning'; controller.renderRoute(); await new Promise(resolve => setImmediate(resolve)); const html = harness.root.innerHTML;
  release({ cumulative_learning_days: 999, puzzle_reward_count: 999 }); await new Promise(resolve => setImmediate(resolve)); assert.equal(harness.root.innerHTML, html);
});

test('email-change confirmation uses the bound action and removes only its accepted link token', async () => {
  const harness = appHarness('#/confirm-email-change?token=abc_123'); let confirm, sent, replaced;
  harness.windowLike.history = { replaceState(_state, _title, hash) { replaced = hash; } };
  harness.root.querySelectorAll = selector => selector === '[data-personal-action]' ? [{ dataset: { personalAction: 'confirm-email' }, addEventListener(_type, handler) { confirm = handler; } }] : [];
  const accountApi = { ...harness.accountApi, confirmEmailChange: async payload => { sent = payload; return { user: { masked_email: 'n***@example.com' } }; } };
  const controller = createAppController({ ...harness, accountApi }); controller.start(); await new Promise(resolve => setImmediate(resolve));
  assert.match(harness.root.innerHTML, /确认新邮箱/); assert.match(harness.root.innerHTML, /bottom-nav/);
  confirm(); await new Promise(resolve => setImmediate(resolve));
  assert.deepEqual(sent, { token: 'abc_123' }); assert.equal(replaced, '#/confirm-email-change'); assert.match(harness.root.innerHTML, /新邮箱验证已完成/);
});

test('personal deletion transitions to restricted status and cancellation restores the account', async () => {
  const harness = appHarness('#/me/delete-account'); let pending = false, submit, cancel, requests = 0;
  const active = { id: 'a', status: 'active', email_verified_at: '2026-10-10' };
  const form = { dataset: { personalForm: 'delete' }, elements: { namedItem: name => ({ password: { value: 'old password' }, confirm: { checked: true } })[name] }, addEventListener(_type, handler) { submit = handler; } };
  harness.root.querySelectorAll = selector => selector === '[data-personal-form]' ? [form] : selector === '[data-auth-action]' ? [{ dataset: { authAction: 'cancel-deletion' }, addEventListener(_type, handler) { cancel = handler; } }] : [];
  const accountApi = { me: async () => ({ user: { ...active, status: pending ? 'pending_deletion' : 'active' } }), requestDeletion: async payload => { assert.deepEqual(payload, { password: 'old password', confirm: true }); requests++; pending = true; return { status: 'pending_deletion' }; }, cancelDeletion: async () => { pending = false; return { status: 'active' }; } };
  const controller = createAppController({ ...harness, accountApi }); controller.start(); await new Promise(resolve => setImmediate(resolve));
  submit({ preventDefault() {} }); await new Promise(resolve => setImmediate(resolve));
  assert.equal(requests, 1); assert.equal(harness.windowLike.location.hash, '#/me/account-status'); assert.doesNotMatch(harness.root.innerHTML, /bottom-nav/); assert.match(harness.root.innerHTML, /14 天/);
  cancel(); await new Promise(resolve => setImmediate(resolve)); assert.equal(controller.authSession.getState().user.status, 'active'); assert.equal(harness.windowLike.location.hash, '#/learning');
});

for (const action of ['delete', 'password']) test(`leaving a pending ${action} page still enforces its authoritative account transition`, async () => {
  const harness = appHarness(action === 'delete' ? '#/me/delete-account' : '#/me/security'); let release, status = 'active', submit;
  const fields = action === 'delete' ? { password: { value: 'old password' }, confirm: { checked: true } } : { current_password: { value: 'old password' }, new_password: { value: 'new password' }, confirm_password: { value: 'new password' } };
  const form = { dataset: { personalForm: action }, elements: { namedItem: name => fields[name] }, addEventListener(_type, handler) { submit = handler; } };
  harness.root.querySelectorAll = selector => selector === '[data-personal-form]' ? [form] : [];
  const accountApi = { me: async () => { if (status === 'expired') throw { code: 'session_expired', status: 401 }; return { user: { id: 'a', status, email_verified_at: '2026-10-10' } }; }, [action === 'delete' ? 'requestDeletion' : 'changePassword']: () => new Promise(resolve => { release = () => { status = action === 'delete' ? 'pending_deletion' : 'expired'; resolve({}); }; }) };
  const controller = createAppController({ ...harness, accountApi }); controller.start(); await new Promise(resolve => setImmediate(resolve));
  submit({ preventDefault() {} }); harness.windowLike.location.hash = '#/learning'; controller.renderRoute(); release(); await new Promise(resolve => setImmediate(resolve));
  assert.equal(harness.windowLike.location.hash, action === 'delete' ? '#/me/account-status' : '#/login'); assert.doesNotMatch(harness.root.innerHTML, /知识卡片|bottom-nav/);
});

for (const action of ['profile', 'confirm-email']) {
  for (const [outcome, target, message] of [
    ['session_replaced', '#/login', /另一台设备/],
    ['null_user', '#/login', /登录/],
    ['pending_deletion', '#/me/account-status', /14 天/],
    ['disabled', '#/me/account-status', /停用/],
    ['pending_verification', '#/verify-email', /验证邮箱/],
    ['active_unverified', '#/verify-email', /验证邮箱/]
  ]) test(`accepted ${action} follows ${outcome} from its authoritative identity refresh`, async () => {
    const hash = action === 'profile' ? '#/me/profile' : '#/confirm-email-change?token=abc_123';
    const harness = appHarness(hash); let mutated = false, submit, click, writes = 0;
    const active = { id: 'a', nickname: '太郎', avatar_key: 'avatar_01', masked_email: 't***@example.com', status: 'active', email_verified_at: '2026-10-10' };
    harness.windowLike.history = { replaceState(_state, _title, nextHash) { harness.windowLike.location.hash = nextHash; } };
    const form = { dataset: { personalForm: 'profile' }, elements: { namedItem: name => ({ nickname: { value: '新昵称' }, avatar_key: { value: 'avatar_03' } })[name] }, addEventListener(_type, handler) { submit = handler; } };
    harness.root.querySelectorAll = selector => selector === '[data-personal-form]' && action === 'profile' ? [form]
      : selector === '[data-personal-action]' && action === 'confirm-email' ? [{ dataset: { personalAction: 'confirm-email' }, addEventListener(_type, handler) { click = handler; } }] : [];
    const accountApi = {
      me: async () => {
        if (!mutated) return { user: active };
        if (outcome === 'session_replaced') throw { code: 'session_replaced', status: 401 };
        if (outcome === 'null_user') return { user: null };
        return { user: { ...active, status: outcome === 'active_unverified' ? 'active' : outcome, email_verified_at: outcome.includes('verif') ? null : active.email_verified_at } };
      },
      [action === 'profile' ? 'updateProfile' : 'confirmEmailChange']: async () => { mutated = true; writes++; return { user: { nickname: '新昵称', avatar_key: 'avatar_03' } }; }
    };
    const controller = createAppController({ ...harness, accountApi }); controller.start(); await new Promise(resolve => setImmediate(resolve));
    if (action === 'profile') submit({ preventDefault() {} }); else click();
    await new Promise(resolve => setImmediate(resolve));
    assert.equal(writes, 1); assert.equal(harness.windowLike.location.hash, target);
    assert.match(harness.root.innerHTML, message); assert.doesNotMatch(harness.root.innerHTML, /个人资料已保存|新邮箱验证已完成|bottom-nav/);
  });
}

test('late successful logout clears cached learning content and applies the current-route guard once', async () => {
  const harness = appHarness('#/learning/cards'); let logout, release, loads = 0, loginRenders = 0, html = '';
  Object.defineProperty(harness.root, 'innerHTML', { get: () => html, set: value => { html = value; if (value.includes('data-auth-form') && value.includes('name="remember_me"')) loginRenders++; } });
  harness.root.querySelectorAll = selector => selector === '[data-personal-action]' ? [{ dataset: { personalAction: 'logout' }, addEventListener(_type, handler) { logout = handler; } }] : [];
  const active = { id: 'a', status: 'active', email_verified_at: '2026-10-10' };
  const accountApi = { ...harness.accountApi, me: async () => ({ user: active }), login: async () => ({ user: active }), logout: () => new Promise(resolve => { release = resolve; }) };
  const controller = createAppController({ ...harness, accountApi, loadCards: async () => { loads++; return { cards: [] }; } });
  controller.start(); await new Promise(resolve => setImmediate(resolve)); assert.equal(loads, 1);
  harness.windowLike.location.hash = '#/me/security'; controller.renderRoute(); logout();
  harness.windowLike.location.hash = '#/learning'; controller.renderRoute(); release({}); await new Promise(resolve => setImmediate(resolve));
  assert.equal(controller.authSession.getState().user, null); assert.equal(harness.windowLike.location.hash, '#/login'); assert.doesNotMatch(html, /知识卡片|bottom-nav/); assert.equal(loginRenders, 1);
  await controller.authSession.login({}); harness.windowLike.location.hash = '#/learning/cards'; controller.renderRoute(); await new Promise(resolve => setImmediate(resolve)); assert.equal(loads, 2);
});

test('normal successful logout also performs only one guarded login transition', async () => {
  const harness = appHarness('#/me/security'); let logout, loginRenders = 0, html = '';
  Object.defineProperty(harness.root, 'innerHTML', { get: () => html, set: value => { html = value; if (value.includes('name="remember_me"')) loginRenders++; } });
  harness.root.querySelectorAll = selector => selector === '[data-personal-action]' ? [{ dataset: { personalAction: 'logout' }, addEventListener(_type, handler) { logout = handler; } }] : [];
  const controller = createAppController({ ...harness, accountApi: { ...harness.accountApi, logout: async () => ({}) } }); controller.start(); await new Promise(resolve => setImmediate(resolve));
  logout(); await new Promise(resolve => setImmediate(resolve)); assert.equal(harness.windowLike.location.hash, '#/login'); assert.equal(loginRenders, 1);
});

test('superseded profile identity refresh cannot redirect or repaint a newer logged-in account', async () => {
  const harness = appHarness('#/me/profile'); let submit, release, mutated = false;
  const active = { id: 'a', nickname: '太郎', avatar_key: 'avatar_01', status: 'active', email_verified_at: '2026-10-10' };
  const form = { dataset: { personalForm: 'profile' }, elements: { namedItem: name => ({ nickname: { value: '新昵称' }, avatar_key: { value: 'avatar_03' } })[name] }, addEventListener(_type, handler) { submit = handler; } };
  harness.root.querySelectorAll = selector => selector === '[data-personal-form]' ? [form] : [];
  const accountApi = { me: () => mutated ? new Promise(resolve => { release = resolve; }) : Promise.resolve({ user: active }), updateProfile: async () => { mutated = true; return { user: { nickname: '新昵称' } }; }, login: async () => ({ user: { ...active, id: 'b' } }) };
  const controller = createAppController({ ...harness, accountApi, loadCards: async () => ({ cards: [] }) }); controller.start(); await new Promise(resolve => setImmediate(resolve));
  submit({ preventDefault() {} }); await new Promise(resolve => setImmediate(resolve));
  await controller.authSession.login({}); harness.windowLike.location.hash = '#/learning'; controller.renderRoute(); await new Promise(resolve => setImmediate(resolve)); const current = harness.root.innerHTML;
  release({ user: { ...active, status: 'disabled' } }); await new Promise(resolve => setImmediate(resolve));
  assert.equal(controller.authSession.getState().user.id, 'b'); assert.equal(harness.windowLike.location.hash, '#/learning'); assert.equal(harness.root.innerHTML, current);
});

test('a late accepted profile identity refresh restricts the current page after navigation', async () => {
  const harness = appHarness('#/me/profile'); let submit, release, mutated = false;
  const active = { id: 'a', nickname: '太郎', avatar_key: 'avatar_01', status: 'active', email_verified_at: '2026-10-10' };
  const form = { dataset: { personalForm: 'profile' }, elements: { namedItem: name => ({ nickname: { value: '新昵称' }, avatar_key: { value: 'avatar_03' } })[name] }, addEventListener(_type, handler) { submit = handler; } };
  harness.root.querySelectorAll = selector => selector === '[data-personal-form]' ? [form] : [];
  const accountApi = { me: () => mutated ? new Promise(resolve => { release = resolve; }) : Promise.resolve({ user: active }), updateProfile: async () => { mutated = true; return { user: { nickname: '新昵称' } }; } };
  const controller = createAppController({ ...harness, accountApi }); controller.start(); await new Promise(resolve => setImmediate(resolve));
  submit({ preventDefault() {} }); await new Promise(resolve => setImmediate(resolve)); harness.windowLike.location.hash = '#/learning'; controller.renderRoute();
  release({ user: { ...active, status: 'disabled' } }); await new Promise(resolve => setImmediate(resolve));
  assert.equal(harness.windowLike.location.hash, '#/me/account-status'); assert.match(harness.root.innerHTML, /停用/); assert.doesNotMatch(harness.root.innerHTML, /个人资料已保存|知识卡片|bottom-nav/);
});
