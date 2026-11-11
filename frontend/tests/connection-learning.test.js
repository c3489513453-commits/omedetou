import test from "node:test";
import assert from "node:assert/strict";

import { filterConnectionsByLevel, loadConnectionExercises, normalizeConnectionDocument } from "../data/connection-exercises.js";
import { renderConnectionComplete, renderConnectionPractice } from "../components/connection-practice.js";
import { bindConnectionReviewSwipe, createAppController as createController } from '../app.js';
import { createAudioPlayer } from '../lib/audio-player.js';

const soundPreferences = { sound_enabled: true, volume: 70, show_reading: true, autoplay_title_audio: false, autoplay_example_audio: false, theme: 'system' };
const createAppController = options => createController({ ...options, accountApi: { preferences: async () => ({ preferences: soundPreferences }), ...options.accountApi } });

test('review card returns only on a deliberate right swipe outside nested controls', () => {
  const handlers = new Map(); let returns = 0;
  bindConnectionReviewSwipe({ querySelector: () => ({ addEventListener(type, handler) { handlers.set(type, handler); } }) }, () => returns++);
  const down = (target = { closest: () => null }) => handlers.get('pointerdown')({ clientX: 20, clientY: 100, pointerId: 1, target });
  const up = (x, y, pointerId = 1) => handlers.get('pointerup')({ clientX: x, clientY: y, pointerId });
  down(); up(120, 110); assert.equal(returns, 1);
  down(); up(10, 100); down(); up(100, 250); down(); up(45, 100); assert.equal(returns, 1);
  down(); handlers.get('pointercancel')(); up(150, 100); assert.equal(returns, 1);
  down(); up(150, 100, 2); assert.equal(returns, 1);
  down({ closest: () => ({}) }); up(150, 100); assert.equal(returns, 1, 'nested panel gestures and buttons retain their own interactions');
});

const rawExercise = {
  exercise_id: "exercise_0123456789ab",
  source: { card_id: "card_0123456789ab" },
  grammar: "～ようになる",
  connection: "动词辞书形／ない形＋ようになる",
  grammar_meaning_zh: "表示能力或状态发生变化。",
  question: { sentence_before: "日本語が話せる", sentence_after: "なった。", translation_zh: "变得会说日语了。" },
  options: [
    { id: "option_1", text: "ために" },
    { id: "option_2", text: "ように" },
    { id: "option_3", text: "そうに" },
    { id: "option_4", text: "ことに" }
  ],
  correct_option_id: "option_2",
  explanation: "能力变化使用ようになる。"
};

for (const [optionId, expected, fail] of [['option_1', false, false], ['option_2', true, false], ['option_1', false, true]]) {
  test(`connection completion reports first answer ${expected}; auth failure=${fail}`, async t => {
    if (fail) t.mock.method(console, 'error', () => {});
    const listeners = new Map();
    const button = (key, dataset = {}) => ({ dataset, addEventListener(_event, handler) { listeners.set(key, handler); } });
    const root = { innerHTML: '', querySelector: selector => button(selector),
      querySelectorAll: selector => selector === '[data-connection-option-id]' ? rawExercise.options.map(option => button(option.id, { connectionOptionId: option.id })) : [] };
    const reports = [];
    const controller = createAppController({ root,
      accountApi: { me: async () => ({ user: { id: 'a', status: 'active', email_verified_at: '2026-10-10' } }) },
      windowLike: { location: { hash: '#/learning/connection-practice' }, addEventListener() {} },
      storage: { getItem: () => 'N3', setItem() {} },
      loadCards: async () => ({ cards: [{ id: rawExercise.source.card_id, source: { level: 'N3' } }] }),
      loadConnections: async () => normalizeConnectionDocument({ schema_version: '1.0', exercises: [rawExercise] }),
      practiceProgress: {
        start: async () => ({ id: 's1', items: [{ question_id: rawExercise.exercise_id, position: 0, status: 'pending' }] }),
        completeQuestion: async (...args) => {
          reports.push(args);
          if (fail) throw Object.assign(new Error('Session replaced'), { status: 401, code: 'session_replaced' });
        },
        completeSession: async () => ({ reward: { status: 'awarded', acquired_count: 1 } })
      }
    });
    controller.start();
    await new Promise(resolve => setImmediate(resolve));
    listeners.get(optionId)();
    if (!expected) listeners.get('option_2')();
    await listeners.get("[data-action='next-connection']")();
    assert.deepEqual(reports, [['s1', rawExercise.exercise_id, expected]]);
    if (fail) {
      assert.match(root.innerHTML, /另一台设备/);
      assert.doesNotMatch(root.innerHTML, /練習は終わりました/);
    } else assert.match(root.innerHTML, /練習は終わりました/);
  });
}

test("loads and normalizes the published connection exercise contract", async () => {
  const calls = [];
  const documentData = await loadConnectionExercises(async (url, options) => {
    calls.push([url, options]);
    return { ok: true, json: async () => ({ schema_version: "1.0", exercises: [rawExercise] }) };
  });
  assert.equal(calls[0][0], "/api/learning/connection-exercises");
  assert.equal(documentData.exercises[0].correctOptionId, "option_2");
  assert.equal(documentData.exercises[0].meaning, "表示能力或状态发生变化。");
  assert.equal(documentData.exercises[0].connection, "动词辞书形／ない形＋ようになる");
});

for (const failFinalization of [false, true]) {
test(`wrong connection answer retries its original result; finalization failure=${failFinalization}`, async t => {
  t.mock.method(console, 'error', () => {});
  const listeners = new Map();
  const button = (key, dataset = {}) => ({ dataset, addEventListener(_event, handler) { listeners.set(key, handler); } });
  const root = { innerHTML: '', querySelector: selector => button(selector),
    querySelectorAll: selector => selector === '[data-connection-option-id]'
      ? rawExercise.options.map(option => button(option.id, { connectionOptionId: option.id })) : [] };
  const reports = [];
  let starts = 0;
  let rewards = 0;
  let finalizations = 0;
  let releaseRetry;
  const controller = createAppController({ root,
    accountApi: { me: async () => ({ user: { id: 'a', status: 'active', email_verified_at: '2026-10-10' } }) },
    windowLike: { location: { hash: '#/learning/connection-practice' }, addEventListener() {} },
    storage: { getItem: () => 'N3', setItem() {} },
    loadCards: async () => ({ cards: [{ id: rawExercise.source.card_id, source: { level: 'N3' } }] }),
    loadConnections: async () => normalizeConnectionDocument({ schema_version: '1.0', exercises: [rawExercise] }),
    practiceProgress: {
      start: async () => { starts += 1; return { id: 's1', items: [{ question_id: rawExercise.exercise_id, position: 0, status: 'pending' }] }; },
      completeQuestion: async (...args) => {
        reports.push(args);
        if (reports.length === 1) throw new Error('network unavailable');
        await new Promise(resolve => { releaseRetry = resolve; });
      },
      completeSession: async () => {
        finalizations += 1;
        if (failFinalization && finalizations === 1) throw new Error('finalization response lost');
        rewards += 1;
        return { reward: { status: 'awarded', acquired_count: 1 } };
      }
    }
  });
  controller.start();
  await new Promise(resolve => setImmediate(resolve));
  listeners.get('option_1')();
  assert.match(root.innerHTML, /接续提示/);
  listeners.get('option_2')();
  await listeners.get("[data-action='next-connection']")();
  assert.match(root.innerHTML, /保存失败/);
  assert.match(root.innerHTML, /data-connection-option-id="option_1" disabled/);
  assert.match(root.innerHTML, /data-connection-option-id="option_2" disabled/);
  assert.match(root.innerHTML, /重试保存/);
  assert.doesNotMatch(root.innerHTML, /本轮练习完成|获得一块拼图奖励/);
  assert.equal(rewards, 0);
  // Even an already-queued selection event cannot replace the original choice.
  listeners.get('option_2')();
  const retry = listeners.get("[data-action='next-connection']")();
  assert.doesNotMatch(root.innerHTML, /data-action="next-connection"|正在保存/);
  assert.match(root.innerHTML, /data-connection-option-id="option_2" disabled/);
  await listeners.get("[data-action='next-connection']")();
  assert.deepEqual(reports, [['s1', rawExercise.exercise_id, false], ['s1', rawExercise.exercise_id, false]]);
  assert.equal(starts, 1);
  assert.equal(rewards, 0);
  assert.doesNotMatch(root.innerHTML, /練習は終わりました/);
  releaseRetry();
  await retry;
  if (failFinalization) {
    assert.match(root.innerHTML, /保存失败/);
    assert.equal(rewards, 0);
    const finishRetry = listeners.get("[data-action='next-connection']")();
    assert.equal(reports.length, 2, 'a saved question must not be resubmitted when retrying round finalization');
    await finishRetry;
  }
  assert.equal(rewards, 1);
  assert.match(root.innerHTML, /練習は終わりました/);
  assert.deepEqual(reports.map(([, , correct]) => correct), [false, false]);
});
}

test("filters exercises through the stable source card id and shared level", () => {
  const documentData = normalizeConnectionDocument({ schema_version: "1.0", exercises: [rawExercise] });
  const deck = { cards: [{ id: "card_0123456789ab__usage_1", parent_id: "card_0123456789ab", source: { level: "N2" } }] };
  assert.equal(filterConnectionsByLevel(documentData, deck, "N2").length, 1);
  assert.equal(filterConnectionsByLevel(documentData, deck, "N3").length, 0);
});

test("keeps connection guidance hidden until the learner answers incorrectly", () => {
  const exercise = normalizeConnectionDocument({ schema_version: "1.0", exercises: [rawExercise] }).exercises[0];
  const initial = renderConnectionPractice({ exercise, current: 1, total: 1 });
  assert.match(initial, /表示能力或状态发生变化/);
  assert.match(initial, /connection-practice-hint is-hidden"[^>]*aria-hidden="true"/);
  assert.match(initial, /动词辞书形／ない形/); // Reserves its real height without revealing the hint.

  const wrong = renderConnectionPractice({ exercise, current: 1, total: 1, selectedOptionId: "option_1" });
  assert.match(wrong, /动词辞书形／ない形＋ようになる/);
  assert.match(wrong, /class="practice-option is-selected is-wrong"[^>]*data-connection-option-id="option_1"/);
  assert.doesNotMatch(wrong, /data-action="next-connection"/);
  assert.doesNotMatch(wrong, /data-connection-option-id="option_2" disabled/);
});

test("only a correct connection answer unlocks the next question", () => {
  const exercise = normalizeConnectionDocument({ schema_version: "1.0", exercises: [rawExercise] }).exercises[0];
  const html = renderConnectionPractice({ exercise, current: 1, total: 1, selectedOptionId: "option_2", answeredCorrect: true });
  assert.match(html, /class="practice-option is-selected is-correct"[^>]*data-connection-option-id="option_2"/);
  assert.doesNotMatch(html, /data-action="next-connection"/);
  assert.match(html, /动词辞书形／ない形＋ようになる/);
});

test("rejects malformed option contracts", () => {
  assert.throws(
    () => normalizeConnectionDocument({ schema_version: "1.0", exercises: [{ ...rawExercise, correct_option_id: "option_9" }] }),
    /correct_option_id/
  );
});

test("connection completion uses the shared greeting and a single home action", () => {
  const html = renderConnectionComplete({ total: 10, reward: { status: "awarded", acquired_count: 4 } });
  assert.match(html, /練習は終わりました/);
  assert.match(html, />返回首页<\/button>/);
  assert.equal((html.match(/<button /g) ?? []).length, 1);
});

test("preserves trusted grammar ranges around the blank, hides translation and places meaning below the title", () => {
  const raw = { ...rawExercise, grammar: "～甲斐がある", question: {
    sentence_before: "3時間", sentence_after: "かいがあって、雨がやんだ。", original_sentence: "3時間待ったかいがあって、雨がやんだ。",
    translation_zh: "等了三个小时，雨终于停了。",
    grammar_highlights: [{ kind: "grammar", group: 0, start: 6, end: 12, surface: "かいがあって" }]
  }, options: rawExercise.options.map(option => option.id === 'option_2' ? { ...option, text: '待った' } : option) };
  const exercise = normalizeConnectionDocument({ schema_version: '1.0', exercises: [raw] }).exercises[0];
  const html = renderConnectionPractice({ exercise, current: 1, total: 1 });
  assert.match(html, /<mark class="connection-grammar-highlight">かいがあって<\/mark>/);
  assert.match(html, /id="connection-translation" hidden/);
  assert.match(html, /aria-expanded="false"/);
  assert.ok(html.indexOf('<h1') < html.indexOf('connection-practice-meaning'));
  const expanded = renderConnectionPractice({ exercise, current: 1, total: 1, translationVisible: true });
  assert.match(expanded, /aria-expanded="true"/);
  assert.doesNotMatch(expanded, /id="connection-translation" hidden/);
  const malformed = renderConnectionPractice({ exercise: { ...exercise, grammarHighlights: [{ start: 6, end: 12, surface: '<bad>' }] }, current: 1, total: 1 });
  assert.doesNotMatch(malformed, /<mark/);
});

for (const wrongFirst of [false, true]) test(`correct feedback waits, then ${wrongFirst ? 'reviews and retries the same card' : 'automatically advances'}`, async () => {
  const listeners = new Map(), scheduled = [], reports = [], audioCalls = [];
  const node = (key, dataset = {}) => ({ dataset, addEventListener(_event, handler) { listeners.set(key, handler); } });
  const root = { innerHTML: '', querySelector: selector => node(selector), querySelectorAll: selector => selector === '[data-connection-option-id]' ? rawExercise.options.map(option => node(option.id, { connectionOptionId: option.id })) : [] };
  const windowLike = { location: { hash: '#/learning/connection-practice' }, addEventListener() {}, setTimeout(callback, delay) { scheduled.push({ callback, delay }); } };
  const card = { id: rawExercise.source.card_id, source: { level: 'N3' }, audio: { title: { url: '/title.mp3' } }, content: { grammar: rawExercise.grammar, reading: 'ようになる', usages: [{ meaning: '变化', connection: rawExercise.connection, example: { ja: '話せるようになった。', zh: '会说了。' } }] } };
  const controller = createAppController({ root, windowLike,
    audioPlayer: { stop() {}, autoplay(clips, prefs) { audioCalls.push({ clips, prefs }); } },
    accountApi: { me: async () => ({ user: { id: 'a', status: 'active', email_verified_at: '2026-10-10' } }) },
    storage: { getItem: () => 'N3', setItem() {} }, loadCards: async () => ({ cards: [card] }),
    loadConnections: async () => normalizeConnectionDocument({ schema_version: '1.0', exercises: [rawExercise] }),
    practiceProgress: { start: async () => ({ id: 's1', items: [{ question_id: rawExercise.exercise_id, position: 0, status: 'pending' }] }), completeQuestion: async (...args) => { reports.push(args); }, completeSession: async () => ({ reward: null }) }
  });
  controller.start(); await new Promise(resolve => setImmediate(resolve));
  assert.equal(audioCalls.length, 1);
  assert.deepEqual(audioCalls[0].clips, [{ kind: 'title', key: `${card.id}:title`, url: '/title.mp3' }]);
  assert.equal(audioCalls[0].prefs.autoplay_title_audio, true);
  assert.match(root.innerHTML, /data-audio-url="\/title.mp3"/);
  listeners.get("[data-action='toggle-connection-translation']")();
  assert.match(root.innerHTML, /aria-expanded="true"/);
  assert.equal(audioCalls.length, 1, 'translation repaint must not replay title audio');
  if (wrongFirst) { listeners.get('option_1')(); assert.match(root.innerHTML, /接续提示/); }
  listeners.get('option_2')();
  assert.match(root.innerHTML, /接续提示/);
  assert.deepEqual(reports, []);
  assert.equal(scheduled[0].delay, 1500);
  await scheduled.shift().callback(); await new Promise(resolve => setImmediate(resolve));
  if (wrongFirst) {
    assert.match(root.innerHTML, /data-role="grammar-card"/);
    assert.deepEqual(reports, []);
    assert.match(root.innerHTML, /icon-button[^>]*data-action="resume-connection"/);
    assert.doesNotMatch(root.innerHTML, /class="practice-primary"/);
    listeners.get("[data-action='resume-connection']")();
    assert.match(root.innerHTML, /learning-progress__value[^>]*>0\/1</);
    assert.doesNotMatch(root.innerHTML, /data-role="grammar-card"/);
    listeners.get('option_2')();
    await scheduled.shift().callback(); await new Promise(resolve => setImmediate(resolve));
  }
  assert.match(root.innerHTML, /練習は終わりました/);
  assert.deepEqual(reports, [['s1', rawExercise.exercise_id, !wrongFirst]]);
});

test('selected answers fill the sentence with distinct wrong and correct feedback and shared audio controls', () => {
  const exercise = normalizeConnectionDocument({ schema_version: '1.0', exercises: [rawExercise] }).exercises[0];
  const wrong = renderConnectionPractice({ exercise, current: 1, total: 1, selectedOptionId: 'option_1' });
  assert.match(wrong, /connection-practice-blank is-wrong[^>]*>ために<\/span>/);
  const correct = renderConnectionPractice({ exercise, current: 1, total: 1, selectedOptionId: 'option_2', answeredCorrect: true });
  assert.match(correct, /connection-practice-blank is-correct[^>]*>ように<\/span>/);
  assert.match(correct, /data-role="grammar-audio"[^>]*disabled/);
  assert.match(correct, /audio-wave--near/);
  const muted = renderConnectionPractice({ exercise: { ...exercise, reviewCard: { id: 'card', audio: { title: { url: '/title.mp3' } } } }, current: 1, total: 1, preferences: { sound_enabled: false } });
  assert.match(muted, /声音已关闭/);
  assert.match(muted, /data-role="grammar-audio"[^>]*disabled/);
});

test('leaving connection practice cancels the effect of an outstanding auto-advance', async () => {
  const listeners = new Map(); let scheduled;
  const node = (key, dataset = {}) => ({ dataset, addEventListener(_event, handler) { listeners.set(key, handler); } });
  const root = { innerHTML: '', querySelector: selector => node(selector), querySelectorAll: selector => selector === '[data-connection-option-id]' ? [node('answer', { connectionOptionId: 'option_2' })] : [] };
  const windowLike = { location: { hash: '#/learning/connection-practice' }, addEventListener() {}, setTimeout(callback) { scheduled = callback; } };
  const controller = createAppController({ root, windowLike, accountApi: { me: async () => ({ user: { id: 'a', status: 'active', email_verified_at: '2026-10-10' } }) }, storage: { getItem: () => 'N3', setItem() {} }, loadCards: async () => ({ cards: [{ id: rawExercise.source.card_id, source: { level: 'N3' } }] }), loadConnections: async () => normalizeConnectionDocument({ schema_version: '1.0', exercises: [rawExercise] }) });
  controller.start(); await new Promise(resolve => setImmediate(resolve)); listeners.get('answer')();
  windowLike.location.hash = '#/learning'; controller.renderRoute(); await new Promise(resolve => setImmediate(resolve));
  const home = root.innerHTML; await scheduled();
  assert.equal(root.innerHTML, home);
});

test('fresh connection entry loads volume before real playback and previous-card review preserves the active question', async () => {
  const listeners = new Map(), timers = [], media = [];
  let releasePreferences;
  const node = (key, dataset = {}) => ({ dataset, addEventListener(_event, handler) { listeners.set(key, handler); } });
  const root = { innerHTML: '', querySelector: selector => node(selector), querySelectorAll: selector => selector === '[data-connection-option-id]' ? rawExercise.options.map(option => node(option.id, { connectionOptionId: option.id })) : [] };
  const windowLike = { location: { hash: '#/learning/connection-practice' }, addEventListener() {}, setTimeout(callback) { timers.push(callback); } };
  const raws = [rawExercise, { ...rawExercise, exercise_id: 'exercise_111111111111', source: { card_id: 'card_111111111111' }, grammar: '第二个语法' }];
  const cards = raws.map((raw, index) => ({ id: raw.source.card_id, source: { level: 'N3' }, audio: { title: { url: `/title-${index}.mp3` } }, content: { grammar: raw.grammar, reading: 'よみ', usages: [{ meaning: raw.grammar_meaning_zh, connection: raw.connection, example: { ja: '例文', zh: '例句' } }] } }));
  const player = createAudioPlayer({ createAudio: url => {
    const audio = { url, played: false, pause() {}, addEventListener() {}, play() { this.played = true; return Promise.resolve(); } };
    Object.defineProperty(audio, 'volume', { set(value) { assert.ok(Number.isFinite(value)); this.appliedVolume = value; } });
    media.push(audio); return audio;
  } });
  const controller = createAppController({ root, windowLike, storage: { getItem: () => 'N3', setItem() {} }, audioPlayer: player,
    accountApi: { me: async () => ({ user: { id: 'a', status: 'active', email_verified_at: '2026-10-10' } }), preferences: () => new Promise(resolve => { releasePreferences = resolve; }) },
    loadCards: async () => ({ cards }), loadConnections: async () => normalizeConnectionDocument({ schema_version: '1.0', exercises: raws })
  });
  controller.start(); await new Promise(resolve => setImmediate(resolve));
  assert.match(root.innerHTML, /正在加载个人设置/);
  assert.equal(media.length, 0);
  releasePreferences({ preferences: soundPreferences }); await new Promise(resolve => setImmediate(resolve));
  assert.equal(media[0].played, true);
  assert.equal(media[0].appliedVolume, .7);
  assert.match(root.innerHTML, /data-action="review-previous-connection"[^>]*disabled/);
  listeners.get('option_2')(); await timers.shift()(); await new Promise(resolve => setImmediate(resolve));
  assert.match(media[1].url, /answer-correct\.wav$/); assert.equal(media[2].url, '/title-1.mp3'); assert.equal(media[2].played, true);
  assert.match(root.innerHTML, /回顾上一题：～ようになる/);
  listeners.get('option_1')(); listeners.get("[data-action='toggle-connection-translation']")();
  listeners.get("[data-action='review-previous-connection']")();
  assert.match(root.innerHTML, /data-card-id="card_0123456789ab"/);
  assert.match(root.innerHTML, /icon-button[^>]*data-action="continue-current-connection"/);
  assert.doesNotMatch(root.innerHTML, /class="practice-primary"/);
  listeners.get("[data-action='continue-current-connection']")();
  assert.match(root.innerHTML, /第二个语法/);
  assert.match(root.innerHTML, /connection-practice-blank is-wrong/);
  assert.match(root.innerHTML, /aria-expanded="true"/);
  assert.match(media[3].url, /answer-wrong\.wav$/); assert.equal(media.length, 4, 'returning from history must not replay or change the current question');
});

test('deferred connection errors move behind pending exercises and details exit goes home', async () => {
 const listeners=new Map(),gestures=new Map(), frameGestures=new Map(), timers=[];
 const button=(key,dataset={})=>({dataset,addEventListener:(_type,fn)=>listeners.set(key,fn)});
 const root={innerHTML:'',querySelector:s=>s==='[data-role="connection-swipe-card"]'?{addEventListener:(type,fn)=>frameGestures.set(type,fn)}:s==="[data-role='grammar-card']"?{addEventListener:(type,fn)=>gestures.set(type,fn)}:button(s),querySelectorAll:s=>s==='[data-connection-option-id]'?rawExercise.options.map(o=>button(o.id,{connectionOptionId:o.id})):[]};
 const raws=[rawExercise,{...rawExercise,exercise_id:'exercise_abcdef012345',grammar:'次の文法'}];
 const card={id:rawExercise.source.card_id,source:{level:'N3'},content:{grammar:rawExercise.grammar,reading:'よみ',variants:[],usages:[{meaning:'意味',connection:'接続',example:{ja:null,zh:null},notes:null}]}};
 const controller=createAppController({root,deferWrongAnswers:true,loadCards:async()=>({cards:[card]}),loadConnections:async()=>normalizeConnectionDocument({schema_version:'1.0',exercises:raws}),storage:{getItem:()=> 'N3',setItem(){}},windowLike:{location:{hash:'#/learning/connection-practice'},addEventListener(){},setTimeout:fn=>timers.push(fn)},accountApi:{me:async()=>({user:{id:'a',status:'active',email_verified_at:'2026-10-10'}})}});
 controller.start();await new Promise(r=>setImmediate(r));
 listeners.get("[data-action='open-connection-detail']")();
 assert.match(root.innerHTML,/data-role="grammar-card"/);
 frameGestures.get('pointerdown')({clientX:100,clientY:100,pointerId:1,target:{closest:()=>null}});
 frameGestures.get('pointerup')({clientX:300,clientY:100,pointerId:1});
 assert.doesNotMatch(root.innerHTML,/data-role="grammar-card"/);
 assert.match(root.innerHTML,/aria-valuenow="0"/);
 listeners.get('option_1')();
 assert.match(root.innerHTML,/接续提示/); assert.doesNotMatch(root.innerHTML,/data-role="grammar-card"/);
 listeners.get('option_2')();
 assert.equal(timers.length,1); timers.shift()();
 assert.match(root.innerHTML,/data-role="grammar-card"/);assert.match(root.innerHTML,/aria-label="退出练习" data-action="exit"/);
 frameGestures.get('pointerdown')({clientX:200,clientY:100,pointerId:1,target:{closest:()=>null}});
 frameGestures.get('pointerup')({clientX:350,clientY:100,pointerId:1});
 assert.match(root.innerHTML,/次の文法/);assert.doesNotMatch(root.innerHTML,/data-role="grammar-card"/);
 assert.match(root.innerHTML,/aria-valuenow="0"/);
 listeners.get('option_2')();
 assert.equal(timers.length,1); assert.doesNotMatch(root.innerHTML,/data-role="grammar-card"/);
 assert.match(root.innerHTML,/aria-valuenow="0"/);
 timers.shift()();
 await new Promise(resolve=>setImmediate(resolve));
 assert.doesNotMatch(root.innerHTML,/data-role="grammar-card"/);
 assert.match(root.innerHTML,/aria-valuenow="1"/);

});

test('connection question shares card frame with sentence, grammar summary, translation then options', () => {
 const exercise=normalizeConnectionDocument({schema_version:'1.0',exercises:[rawExercise]}).exercises[0];
 const html=renderConnectionPractice({exercise,current:1,total:4});
 assert.match(html,/app-shell--card-browser/); assert.match(html,/data-role="connection-swipe-card"/);
 assert.match(html,/connection-question-card__answers/);
 assert.ok(html.indexOf('<h1') < html.indexOf('connection-grammar-summary'));
 assert.ok(html.indexOf('connection-grammar-summary') < html.indexOf('connection-practice-translation'));
 assert.ok(html.indexOf('connection-practice-translation') < html.indexOf('class="practice-options"'));
});

async function connectionHistoryHarness() {
 const listeners=new Map(),cardGestures=new Map(),frameGestures=new Map(),reports=[],timers=[];
 const node=(key,dataset={})=>({dataset,addEventListener:(_type,fn)=>listeners.set(key,fn)});
 const root={innerHTML:'',querySelector:selector=>selector==="[data-role='grammar-card']"?{addEventListener:(type,fn)=>cardGestures.set(type,fn)}:selector==='[data-role="connection-swipe-card"]'?{addEventListener:(type,fn)=>frameGestures.set(type,fn)}:node(selector),querySelectorAll:selector=>selector==='[data-connection-option-id]'?rawExercise.options.map(option=>node(option.id,{connectionOptionId:option.id})):[]};
 const raws=[rawExercise,{...rawExercise,exercise_id:'exercise_abcdef012345',grammar:'次の文法'}];
 const card={id:rawExercise.source.card_id,source:{level:'N3'},content:{grammar:rawExercise.grammar,reading:'よみ',variants:[],usages:[{meaning:'意味',connection:'接続',example:{ja:null,zh:null},notes:null}]}};
 createAppController({root,deferWrongAnswers:true,loadCards:async()=>({cards:[card]}),loadConnections:async()=>normalizeConnectionDocument({schema_version:'1.0',exercises:raws}),storage:{getItem:()=> 'N3',setItem(){}},windowLike:{location:{hash:'#/learning/connection-practice'},addEventListener(){},setTimeout:fn=>timers.push(fn)},accountApi:{me:async()=>({user:{id:'a',status:'active',email_verified_at:'2026-10-10'}})},practiceProgress:{start:async()=>({id:'s',items:raws.map((raw,position)=>({question_id:raw.exercise_id,position,status:'pending'}))}),completeQuestion:async(...args)=>reports.push(args),completeSession:async()=>({reward:null})}}).start();
 await new Promise(resolve=>setImmediate(resolve));
 const swipe=(handlers,direction)=>{handlers.get('pointerdown')({clientX:200,clientY:100,pointerId:1,target:{closest:()=>null}});handlers.get('pointerup')({clientX:200+direction*140,clientY:100,pointerId:1});};
 return {root,listeners,reports,cardGestures,timers,frame:direction=>swipe(frameGestures,direction),detail:()=>swipe(frameGestures,1),flush:()=>new Promise(resolve=>setImmediate(resolve)),commit:async()=>{timers.shift()?.();await new Promise(resolve=>setImmediate(resolve));}};
}

test('formal connection clean answers auto-advance, remedial details tap back and history stays on questions',async()=>{
 const h=await connectionHistoryHarness();h.listeners.get('option_2')();await h.commit();
 assert.equal(h.reports.length,1);assert.match(h.root.innerHTML,/次の文法/);
 h.listeners.get('option_1')();await h.flush();assert.doesNotMatch(h.root.innerHTML,/data-role="grammar-card"/);
 h.listeners.get('option_2')();await h.commit();assert.match(h.root.innerHTML,/data-role="grammar-card"/);
 h.cardGestures.get('click')({target:{closest:()=>null}});
 assert.doesNotMatch(h.root.innerHTML,/data-role="grammar-card"/);assert.match(h.root.innerHTML,/connection-practice-blank is-correct/);
 h.listeners.get("[data-action='open-connection-detail']")();
 assert.match(h.root.innerHTML,/data-role="grammar-card"/);
 h.frame(-1);assert.doesNotMatch(h.root.innerHTML,/data-role="grammar-card"/);
 assert.equal(h.reports.length,1);h.frame(1);h.frame(1);
 h.listeners.get('option_2')();await h.commit();
 assert.equal(h.reports.length,2);assert.match(h.root.innerHTML,/練習は終わりました/);
 assert.match(h.root.innerHTML,/>返回首页<\/button>/);
});

test('backward browsing shows answered options; opening its detail then advancing goes to the next grammar',async()=>{
 const h=await connectionHistoryHarness();h.listeners.get('option_2')();h.frame(1);await h.flush();
 assert.equal(h.reports.length,1);h.frame(-1);
 assert.doesNotMatch(h.root.innerHTML,/data-role="grammar-card"/);
 assert.match(h.root.innerHTML,/connection-practice-blank is-correct/);
 h.listeners.get("[data-action='open-connection-detail']")();assert.match(h.root.innerHTML,/data-role="grammar-card"/);
 h.detail();assert.doesNotMatch(h.root.innerHTML,/data-role="grammar-card"/);assert.match(h.root.innerHTML,/次の文法/);assert.equal(h.reports.length,1);
});

test('unanswered detail counts as a hint and requires a later clean answer without recording a wrong answer',async()=>{
 const h=await connectionHistoryHarness();h.listeners.get("[data-action='open-connection-detail']")();h.detail();
 assert.equal(h.reports.length,0);h.listeners.get('option_2')();h.frame(1);await h.flush();
 assert.match(h.root.innerHTML,/次の文法/);assert.equal(h.reports.length,0);
 h.listeners.get('option_2')();h.frame(1);await h.flush();assert.equal(h.reports.length,1);
 h.listeners.get('option_2')();h.frame(1);await h.flush();assert.equal(h.reports.length,2);
 assert.deepEqual(h.reports.map(report=>report[2]),[true,true]);assert.match(h.root.innerHTML,/練習は終わりました/);
});


test('formal connection repeated wrong answers never advance or report completion', async () => {
 const h=await connectionHistoryHarness();
 for(let i=0;i<2;i++) {
   h.listeners.get('option_1')(); await h.flush();
   assert.equal(h.timers.length,0);
   assert.equal(h.reports.length,0);
   assert.match(h.root.innerHTML,/connection-practice-blank is-wrong/);
   assert.doesNotMatch(h.root.innerHTML,/次の文法/);
 }
 h.listeners.get('option_2')(); await h.commit();
 assert.match(h.root.innerHTML,/data-role="grammar-card"/);
 assert.equal(h.reports.length,0,'review remains required after correction');
});


test('saving a correct connection answer keeps the footer stable and failures remain retryable', () => {
 const exercise=normalizeConnectionDocument({schema_version:'1.0',exercises:[rawExercise]}).exercises[0];
 const props={exercise,current:1,total:1,selectedOptionId:'option_2',answeredCorrect:true};
 const ready=renderConnectionPractice(props);
 const saving=renderConnectionPractice({...props,saving:true});
 assert.equal(saving,ready);
 assert.doesNotMatch(saving,/正在保存|data-action="next-connection"/);
 const failed=renderConnectionPractice({...props,saveError:new Error('offline')});
 assert.match(failed,/练习进度保存失败/);
 assert.match(failed,/data-action="next-connection"/);
 assert.match(failed,/重试保存/);
});
