import test from "node:test";
import assert from "node:assert/strict";

import { createMeaningPracticeController, mountMeaningPracticeBrowserApp, renderPracticeView } from "../meaning-practice-app.js";

test("importing the reusable practice module does not mount into the host app", async () => {
  let queryCalls = 0;
  globalThis.document = {
    querySelector() {
      queryCalls += 1;
      return null;
    }
  };
  try {
    await import(`../meaning-practice-app.js?no-auto-mount=${Date.now()}`);
    assert.equal(queryCalls, 0);
  } finally {
    delete globalThis.document;
  }
});

function learningCard(id, level, meaning) {
  return {
    id,
    parent_id: id,
    usage_index: 0,
    content: { grammar: `～${id}`, reading: id, variants: [], usages: [{ meaning, connection: null, collocations: [], example: { ja: null, reading: null, zh: null, highlights: [] }, notes: null }] },
    source: { display: level, level },
    review: { status: "ready", issues: [] }
  };
}

const cards = [
  learningCard("a", "N2", "含义一"),
  learningCard("b", "N2", "含义二"),
  learningCard("c", "N2", "含义三"),
  learningCard("d", "N2", "含义四"),
  learningCard("e", "N1", "含义五")
];

test('textbook scope includes ungraded content and filters question levels without borrowing another book', async () => {
  const source = cards.map((c,i) => ({ ...c, source: { ...c.source, book_title:i===4?'B':'A',level:i===0?null:i===1?'N1':'N2' } }));
  for (const [levels,expected] of [[[],['a','b','c','d']],[['N1'],['a','b']],[['N1','N2'],['a','b','c','d']]]) {
    let sent;
    const controller=createMeaningPracticeController({ initialLevel:'N3', loadCards:async()=>({cards:source}),
      resolveLearningScope:()=>({bookTitle:'A',levels}), random:()=>0,
      practiceProgress:{start:async(...args)=>{sent=args;return{id:'scope',items:args[2].map((question_id,position)=>({question_id,position,status:'pending'}))};}} });
    await controller.start();
    assert.deepEqual(controller.view.session.questions.map(q=>q.cardId),expected);
    assert.deepEqual(sent[3],{bookTitle:'A',levels});
    assert.ok(controller.view.session.questions.every(q=>q.options.length===4));
    assert.ok(controller.view.session.questions.every(q=>q.options.every(o=>o.text!=='含义五')));
  }
});

test('a first wrong checkpoint restores across controllers before correct completion', async () => {
  let round; const results = [];
  const practiceProgress = {
    start: async (_type, _level, ids) => {
      round ??= { id: 'persisted', items: ids.map((question_id, position) => ({ question_id, position, status: 'pending', first_wrong_at: null })) };
      return structuredClone(round);
    },
    recordWrong: async (_id, questionId) => { round.items.find(item => item.question_id === questionId).first_wrong_at ??= '2026-10-23T00:00:00Z'; },
    completeQuestion: async (_id, questionId, correct) => { results.push(correct); round.items.find(item => item.question_id === questionId).status = 'completed'; },
    completeSession: async () => ({})
  };
  const make = () => createMeaningPracticeController({ initialLevel: 'N2', loadCards: async () => ({ cards }), random: () => 0, practiceProgress });
  const first = make(); await first.start();
  const question = first.view.session.questions[0];
  first.answer(first.view.session.currentOptions.find(option => option.id !== question.correctOptionId).id);
  await new Promise(resolve => setImmediate(resolve));
  assert.ok(round.items[0].first_wrong_at); assert.equal(round.items[0].status, 'pending'); assert.deepEqual(results, []);
  const second = make(); await second.start();
  second.answer(second.view.session.questions[0].correctOptionId);
  await new Promise(resolve => setImmediate(resolve));
  assert.deepEqual(results, [false]);
});

test('failed checkpoint retries before resuming and replacement remains an auth error', async () => {
  let attempts = 0, saved = false, completions = 0;
  const failure = Object.assign(new Error('offline'), { code: 'network_error' });
  const progress = {
    start: async () => ({ id: 'round', items: [{ question_id: 'a::0', position: 0, status: 'pending', first_wrong_at: saved ? 'saved' : null }] }),
    recordWrong: async () => { if (++attempts === 1) throw failure; saved = true; },
    completeQuestion: async (_id, _q, correct) => { assert.equal(correct, false); completions++; },
    completeSession: async () => ({})
  };
  const controller = createMeaningPracticeController({ initialLevel: 'N2', loadCards: async () => ({ cards }), practiceProgress: progress });
  await controller.start(); const q = controller.view.session.questions[0];
  controller.answer(controller.view.session.currentOptions.find(option => option.id !== q.correctOptionId).id);
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(controller.view.error, failure); assert.equal(completions, 0);
  controller.resume(); controller.answer(q.correctOptionId);
  assert.equal(controller.view.error, failure); assert.equal(completions, 0);
  await controller.retry(); assert.equal(attempts, 2); assert.equal(saved, true);
  controller.answer(q.correctOptionId); await new Promise(resolve => setImmediate(resolve)); assert.equal(completions, 1);
  const replaced = Object.assign(new Error('replaced'), { code: 'session_replaced', status: 401 });
  progress.recordWrong = async () => { throw replaced; };
  await controller.retry();
  controller.answer(controller.view.session.currentOptions.find(option => option.id !== q.correctOptionId).id);
  await new Promise(resolve => setImmediate(resolve)); assert.equal(controller.view.error, replaced);
});

test('standalone meaning page starts an authenticated backend round', async () => {
  const originalFetch = globalThis.fetch;
  const calls = [];
  let click;
  const root = { innerHTML: '', querySelector: () => null, contains: () => true, addEventListener(_event, listener) { click = listener; } };
  class Button { constructor() { this.dataset = { level: 'N2' }; } closest() { return this; } }
  globalThis.Element = Button;
  globalThis.document = { cookie: 'omedetou_csrf=csrf', querySelector: () => root };
  globalThis.fetch = async (url, options) => {
    calls.push([url, options]);
    return { ok: true, json: async () => url.endsWith('/cards')
      ? { schema_version: '1.2', document: { title: 'Published cards', type: 'ordinary_pdf' }, cards }
      : { id: 's1', items: [{ question_id: 'a::0', position: 0, status: 'pending' }] } };
  };
  try {
    mountMeaningPracticeBrowserApp();
    await new Promise(resolve => setImmediate(resolve));
    assert.match(root.innerHTML, /data-level/);
    click({ target: new Button() });
    await new Promise(resolve => setImmediate(resolve));
    const start = calls.find(([url]) => url === '/api/learning/practice/sessions');
    assert.ok(start, 'standalone page must persist its practice round');
    assert.equal(start[1].headers['X-CSRF-Token'], 'csrf');
    assert.equal(JSON.parse(start[1].body).practice_type, 'meaning');
  } finally {
    globalThis.fetch = originalFetch;
    delete globalThis.Element;
    delete globalThis.document;
  }
});

test('standalone level selection surfaces backend auth failure in its view', async () => {
  const error = Object.assign(new Error('Session replaced'), { status: 401, code: 'session_replaced' });
  const controller = createMeaningPracticeController({ loadCards: async () => ({ cards }),
    practiceProgress: { start: async () => { throw error; } } });
  await controller.start();
  await controller.selectLevel('N2');
  assert.equal(controller.view.kind, 'error');
  assert.equal(controller.view.error, error);
});

test('reports one wrong result only after the question is completed across review retries', async () => {
  const reports = [];
  const controller = createMeaningPracticeController({
    initialLevel: 'N2', loadCards: async () => ({ cards }), random: () => 0,
    practiceProgress: {
      start: async (_type, _level, ids) => ({ id: 's1', items: ids.map((question_id, position) => ({ question_id, position, status: 'pending' })) }),
      completeQuestion: async (...args) => { reports.push(args); },
      recordWrong: async () => {},
      completeSession: async () => ({ reward: { status: 'awarded' } })
    }
  });
  await controller.start();
  const question = controller.view.session.questions[0];
  const wrong = question.options.find(option => option.id !== question.correctOptionId).id;
  controller.answer(wrong);
  await new Promise(resolve => setImmediate(resolve));
  controller.answer(question.correctOptionId);
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(controller.view.kind, 'review');
  assert.deepEqual(reports, []);
  controller.resume();
  controller.answer(wrong);
  await new Promise(resolve => setImmediate(resolve));
  controller.answer(question.correctOptionId);
  await new Promise(resolve => setImmediate(resolve));
  assert.deepEqual(reports, []);
  controller.resume();
  controller.answer(question.correctOptionId);
  await new Promise(resolve => setImmediate(resolve));
  assert.deepEqual(reports, [['s1', question.id, false]]);
  const second = controller.view.session.questions[1];
  controller.answer(second.correctOptionId);
  await new Promise(resolve => setImmediate(resolve));
  assert.deepEqual(reports[1], ['s1', second.id, true]);
});

test('preserves auth failure on completion and never displays a successful round', async () => {
  const error = Object.assign(new Error('Session replaced'), { status: 401, code: 'session_replaced' });
  const controller = createMeaningPracticeController({
    initialLevel: 'N2', loadCards: async () => ({ cards }), random: () => 0,
    practiceProgress: {
      start: async (_type, _level, ids) => ({ id: 's1', items: [{ question_id: ids[0], position: 0, status: 'pending' }] }),
      completeQuestion: async () => { throw error; },
      completeSession: async () => { assert.fail('must not complete after auth failure'); }
    }
  });
  await controller.start();
  controller.answer(controller.view.session.questions[0].correctOptionId);
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(controller.view.kind, 'error');
  assert.equal(controller.view.error, error);
});

test('retrying a failed save retains the wrong outcome for the same frozen question', async () => {
  const reports = [];
  const controller = createMeaningPracticeController({
    initialLevel: 'N2', loadCards: async () => ({ cards }), random: () => 0,
    practiceProgress: {
      start: async (_type, _level, ids) => ({ id: 's1', items: [{ question_id: ids[0], position: 0, status: 'pending' }] }),
      completeQuestion: async (...args) => {
        reports.push(args);
        if (reports.length === 1) throw new Error('offline');
      },
      recordWrong: async () => {},
      completeSession: async () => ({ reward: { status: 'awarded', acquired_count: 1 } })
    }
  });
  await controller.start();
  const question = controller.view.session.questions[0];
  controller.answer(question.options.find(option => option.id !== question.correctOptionId).id);
  await new Promise(resolve => setImmediate(resolve));
  controller.answer(question.correctOptionId);
  controller.resume();
  controller.answer(question.correctOptionId);
  await new Promise(resolve => setImmediate(resolve));
  assert.equal(controller.view.kind, 'error');
  await controller.retry();
  controller.answer(question.correctOptionId);
  await new Promise(resolve => setImmediate(resolve));
  assert.deepEqual(reports, [['s1', question.id, false], ['s1', question.id, false]]);
  assert.equal(controller.view.kind, 'complete');
  assert.equal(controller.view.session.reward.status, 'awarded');
});

test("loads official cards once and opens on the five-level selection", async () => {
  let calls = 0;
  const controller = createMeaningPracticeController({
    loadCards: async () => { calls += 1; return { cards }; },
    random: () => 0
  });
  await controller.start();
  assert.equal(calls, 1);
  assert.equal(controller.view.kind, "level-selection");
  assert.deepEqual(controller.view.levels, ["N1", "N2", "N3", "N4", "N5"]);
});

test("embedded practice starts directly from the shared level and exits to the app", async () => {
  const publishedKinds = [];
  const controller = createMeaningPracticeController({
    initialLevel: "N2",
    loadCards: async () => ({ cards }),
    random: () => 0,
    onChange: view => publishedKinds.push(view.kind)
  });
  await controller.start();
  assert.equal(controller.view.kind, "question");
  assert.equal(controller.view.session.level, "N2");
  assert.doesNotMatch(publishedKinds.join(","), /level-selection/);
  controller.chooseLevel();
  assert.equal(controller.view.kind, "exit");
});

test("embedded practice normalizes an invalid shared level and keeps empty states scoped", async () => {
  const invalid = createMeaningPracticeController({ initialLevel: "N9", loadCards: async () => ({ cards }), random: () => 0 });
  await invalid.start();
  assert.equal(invalid.view.kind, "empty");
  assert.equal(invalid.view.reason, "empty-level");
  assert.equal(invalid.view.level, "N3");

  const empty = createMeaningPracticeController({ initialLevel: "N5", loadCards: async () => ({ cards }), random: () => 0 });
  await empty.start();
  assert.equal(empty.view.kind, "empty");
  assert.equal(empty.view.reason, "empty-level");
  assert.equal(empty.view.level, "N5");
});

test("embedded practice renders app-return copy while standalone copy remains unchanged", () => {
  const complete = { kind: "complete", session: { level: "N2", completedQuestionIds: ["a"], questions: [{}] } };
  assert.match(renderPracticeView(complete, { embedded: true }), /返回首页/);
  assert.doesNotMatch(renderPracticeView(complete, { embedded: true }), /返回等级选择/);
  assert.match(renderPracticeView(complete), /返回等级选择/);
});

test("distinguishes an empty level from a level with insufficient unique meanings", async () => {
  const controller = createMeaningPracticeController({ loadCards: async () => ({ cards: [cards[4]] }), random: () => 0 });
  await controller.start();
  controller.selectLevel("N5");
  assert.equal(controller.view.reason, "empty-level");
  controller.selectLevel("N1");
  assert.equal(controller.view.reason, "insufficient-content");
});

test("runs answer, review, resume, completion, restart, and level-return actions", async () => {
  const controller = createMeaningPracticeController({ loadCards: async () => ({ cards }), random: () => 0 });
  await controller.start();
  controller.selectLevel("N2");
  const first = controller.view.session;
  const wrong = first.currentOptions.find((option) => option.id !== first.questions[0].correctOptionId);
  controller.answer(wrong.id);
  controller.answer(first.questions[0].correctOptionId);
  assert.equal(controller.view.kind, "review");
  controller.resume();
  assert.equal(controller.view.kind, "question");
  assert.equal(controller.view.session.currentIndex, 0);
  controller.answer(controller.view.session.questions[0].correctOptionId);
  while (controller.view.kind === "question") {
    const session = controller.view.session;
    controller.answer(session.questions[session.currentIndex].correctOptionId);
  }
  assert.equal(controller.view.kind, "complete");
  controller.restart();
  assert.equal(controller.view.kind, "question");
  assert.equal(controller.view.session.completedQuestionIds.length, 0);
  controller.chooseLevel();
  assert.equal(controller.view.kind, "level-selection");
});

test("exposes retry after API failure without substituting fixture cards", async () => {
  let fail = true;
  const controller = createMeaningPracticeController({
    loadCards: async () => {
      if (fail) throw new Error("offline");
      return { cards };
    }
  });
  await controller.start();
  assert.equal(controller.view.kind, "error");
  fail = false;
  await controller.retry();
  assert.equal(controller.view.kind, "level-selection");
});

test("ignores a reentrant duplicate answer while one selection is processing", async () => {
  const controller = createMeaningPracticeController({ loadCards: async () => ({ cards }), random: () => 0 });
  await controller.start();
  controller.selectLevel("N2");
  const session = controller.view.session;
  const wrong = session.currentOptions.find((option) => option.id !== session.questions[0].correctOptionId);
  controller.answer(wrong.id, () => controller.answer(wrong.id));
  assert.equal(controller.view.session.attemptCount, 1);
});

test("shows a correct capsule preview before advancing", async () => {
  let commitAnswer;
  const controller = createMeaningPracticeController({
    loadCards: async () => ({ cards }),
    random: () => 0,
    schedule: (commit) => { commitAnswer = commit; }
  });
  await controller.start();
  controller.selectLevel("N2");
  const question = controller.view.session.questions[0];
  controller.answer(question.correctOptionId);
  assert.equal(controller.view.kind, "question");
  assert.equal(controller.view.session.feedback, "correct");
  assert.equal(controller.view.session.selectedOptionId, question.correctOptionId);
  commitAnswer();
  assert.equal(controller.view.session.currentIndex, 1);
});

test("opens the last completed grammar card and returns without changing the current question", async () => {
  const controller = createMeaningPracticeController({ loadCards: async () => ({ cards }), random: () => 0 });
  await controller.start();
  controller.selectLevel("N2");
  const firstQuestion = controller.view.session.questions[0];
  controller.answer(firstQuestion.correctOptionId);
  const currentSession = controller.view.session;
  assert.equal(currentSession.currentIndex, 1);
  controller.reviewPrevious();
  assert.equal(controller.view.kind, "history-review");
  assert.equal(controller.view.question.id, firstQuestion.id);
  controller.continueCurrent();
  assert.equal(controller.view.kind, "question");
  assert.equal(controller.view.session, currentSession);
});

test('swiping only browses completed history and never completes or skips the current question', async () => {
  const controller = createMeaningPracticeController({ loadCards: async () => ({ cards }), random: () => 0 });
  await controller.start(); await controller.selectLevel('N2');
  const first = controller.view.session.questions[0];
  controller.browseHistory(1);
  assert.equal(controller.view.session.currentIndex, 0);
  controller.answer(first.correctOptionId);
  const second = controller.view.session.questions[1];
  controller.answer(second.correctOptionId);
  const current = controller.view.session;
  controller.browseHistory(-1); assert.equal(controller.view.question.id, second.id);
  controller.browseHistory(-1); assert.equal(controller.view.question.id, first.id);
  controller.browseHistory(-1); assert.equal(controller.view.question.id, first.id);
  controller.browseHistory(1); assert.equal(controller.view.question.id, second.id);
  controller.browseHistory(1); assert.equal(controller.view.kind, 'question');
  assert.equal(controller.view.session, current);
  controller.browseHistory(1); assert.equal(controller.view.session, current);
});

test('resumed rounds expose completed cards for read-only history without adding them to the pending queue', async () => {
  const reports = [];
  const controller = createMeaningPracticeController({ initialLevel: 'N2', loadCards: async () => ({ cards }), random: () => 0,
    practiceProgress: {
      start: async (_kind, _level, ids) => ({ id:'restored', items: ids.map((id,index) => ({question_id:id, position:index, status:index===0?'completed':'pending'})) }),
      completeQuestion: async (...args) => reports.push(args)
    }
  });
  await controller.start();
  const current = controller.view.session;
  assert.equal(current.historyQuestions.length, 1);
  const pendingIds = current.questions.map(q => q.id);
  controller.browseHistory(-1); assert.equal(controller.view.kind, 'history-review');
  assert.equal(controller.view.question.id, current.historyQuestions[0].id);
  assert.ok(!pendingIds.includes(controller.view.question.id));
  controller.browseHistory(1); assert.equal(controller.view.session, current);
  assert.equal(controller.view.kind, 'question'); assert.deepEqual(reports, []);
});

test('meaning mistakes retain hints until correct, then detail swipes advance to the next question', async () => {
 const controller=createMeaningPracticeController({initialLevel:'N2',deferWrongAnswers:true,loadCards:async()=>({cards}),random:()=>0});
 await controller.start(); const first=controller.view.session.questions[0];
 for(let i=0;i<5;i++) {
  controller.answer(first.options.find(o=>o.id!==first.correctOptionId).id);
  assert.equal(controller.view.kind,'question'); assert.equal(controller.view.session.feedback,'wrong');
 }
 controller.answer(first.correctOptionId); assert.equal(controller.view.kind,'review');
 controller.browseHistory(1); assert.equal(controller.view.kind,'question');
 assert.notEqual(controller.view.session.questions[controller.view.session.currentIndex].id,first.id);
 assert.equal(controller.view.session.currentIndex,1); assert.deepEqual(controller.view.session.completedQuestionIds,[first.id]);
 while(controller.view.kind!=='complete') {
  if(controller.view.kind==='review') controller.browseHistory(1);
  else {const q=controller.view.session.questions[controller.view.session.currentIndex];controller.answer(q.correctOptionId);assert.notEqual(controller.view.kind,'review');}
 }
});

test('formal meaning skips detail for clean answers and replays question snapshots without accepting answers', async () => {
 const controller=createMeaningPracticeController({initialLevel:'N2',deferWrongAnswers:true,loadCards:async()=>({cards}),random:()=>0});
 await controller.start(); const first=controller.view.session.questions[0];
 controller.answer(first.correctOptionId);
 assert.equal(controller.view.kind,'question'); assert.equal(controller.view.session.currentIndex,1);
 controller.browseHistory(-1);
 assert.equal(controller.view.question.id,first.id);
 const html=renderPracticeView(controller.view);
 assert.match(html,/meaning-question-card/); assert.match(html,/data-option-id="[^"]+"[^>]*disabled/);
 controller.answer(first.correctOptionId);
 controller.browseHistory(1); assert.equal(controller.view.session.currentIndex,1);
});

test('answered meaning detail can be inspected, then right swipe continues to the next pending question', async () => {
 const controller=createMeaningPracticeController({initialLevel:'N2',deferWrongAnswers:true,loadCards:async()=>({cards}),random:()=>0});
 await controller.start(); const first=controller.view.session.questions[0];
 controller.answer(first.options.find(o=>o.id!==first.correctOptionId).id);
 controller.answer(first.correctOptionId); assert.equal(controller.view.kind,'review');
 controller.returnToQuestion(); assert.equal(controller.view.kind,'question');
 assert.equal(controller.view.session.questions[controller.view.session.currentIndex].id,first.id);
 controller.answer(first.correctOptionId); assert.equal(controller.view.session.currentIndex,0);
 controller.browseHistory(1);
 assert.notEqual(controller.view.session.questions[controller.view.session.currentIndex].id,first.id);
 assert.deepEqual(controller.view.session.completedQuestionIds,[first.id]);
 controller.browseHistory(-1); assert.equal(controller.view.question.id,first.id);
 assert.match(renderPracticeView(controller.view),/meaning-question-card/);
});

test('last wrong-then-correct question finishes after review and saves the original wrong outcome once', async () => {
 const reports=[];let completed=0;
 const controller=createMeaningPracticeController({initialLevel:'N2',deferWrongAnswers:true,loadCards:async()=>({cards}),random:()=>0,
  practiceProgress:{start:async(_type,_level,ids)=>({id:'last',items:[{question_id:ids[0],position:0,status:'pending'}]}),recordWrong:async()=>{},completeQuestion:async(...args)=>reports.push(args),completeSession:async()=>{completed++;return {reward:null};}}});
 await controller.start();const first=controller.view.session.questions[0];
 controller.answer(first.options.find(option=>option.id!==first.correctOptionId).id);
 await new Promise(resolve=>setImmediate(resolve));
 controller.answer(first.correctOptionId);assert.equal(controller.view.kind,'review');
 controller.browseHistory(1);controller.browseHistory(1);
 await new Promise(resolve=>setImmediate(resolve));
 assert.equal(controller.view.kind,'complete');assert.equal(completed,1);
 assert.deepEqual(reports,[['last',first.id,false]]);
});


test('grouped meaning detail selects numbered usages without answering and swipes to the next grammar',async()=>{
 const first=learningCard('a','N2','动作进行');first.content.grammar='～ている';
 const second={...learningCard('a1','N2','状态持续'),parent_id:'a',usage_index:1};second.content.grammar='～ている';
 const controller=createMeaningPracticeController({loadCards:async()=>({cards:[first,second,...cards.slice(1)]}),initialLevel:'N2',deferWrongAnswers:true,random:()=>0});
 await controller.start();
 const question=controller.view.session.questions[0];
 assert.equal(question.usageCards.length,2);
 controller.answer(question.options.find(option=>option.id!==question.correctOptionId).id);
 controller.answer(question.correctOptionId);
 assert.equal(controller.view.kind,'review');
 controller.selectUsage(1);
 assert.equal(controller.view.usageIndex,1);
 assert.equal(controller.view.session.completedQuestionIds.length,0);
 const html=renderPracticeView(controller.view,{embedded:true});
 assert.match(html,/data-meaning-usage-index="1"[^>]*aria-pressed="true"/);
 assert.match(html,/状态持续/);assert.doesNotMatch(html,/动作进行/);
 controller.browseHistory(1);
 assert.equal(controller.view.kind,'question');
 assert.notEqual(controller.view.session.questions[controller.view.session.currentIndex].grammar,'～ている');
});
