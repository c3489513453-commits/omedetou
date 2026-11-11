import test from 'node:test';
import assert from 'node:assert/strict';
import { createPracticeProgressClient } from '../data/practice-progress.js';
import { loadLearningCards } from '../data/learning-cards.js';
import { loadConnectionExercises } from '../data/connection-exercises.js';
import { loadPuzzleRewards } from '../data/puzzle-rewards.js';

test('completion sends the actual result and refreshed CSRF cookie on every write', async () => {
  const calls = [];
  let cookie = 'other=x; omedetou_csrf=first';
  const client = createPracticeProgressClient(async (url, options) => {
    calls.push(options);
    return { ok: true, json: async () => ({ id: 's1' }) };
  }, () => cookie);
  await client.start('meaning', 'N3', ['a::0']);
  cookie = 'omedetou_csrf=second';
  await client.completeQuestion('s1', 'a::0', false);
  await client.completeQuestion('s1', 'b::0', true);
  await client.completeSession('s1');
  assert.equal(calls[0].headers['X-CSRF-Token'], 'first');
  assert.equal(calls[1].headers['X-CSRF-Token'], 'second');
  assert.deepEqual(JSON.parse(calls[1].body), { is_correct: false });
  assert.deepEqual(JSON.parse(calls[2].body), { is_correct: true });
  assert.equal(calls[3].headers['X-CSRF-Token'], 'second');
});

for (const [name, load] of [
  ['practice', fetchImpl => createPracticeProgressClient(fetchImpl).start('meaning', 'N3', ['a::0'])],
  ['cards', fetchImpl => loadLearningCards({ fetchImpl })],
  ['connections', fetchImpl => loadConnectionExercises(fetchImpl)],
  ['puzzles', fetchImpl => loadPuzzleRewards({ fetchImpl })]
]) {
  for (const [status, code] of [[401, 'session_replaced'], [403, 'account_pending_deletion']]) {
    test(`${name} propagates ${code} as a structured HTTP error`, async () => {
      await assert.rejects(load(async () => ({ ok: false, status, json: async () => ({ detail: 'Account unavailable', code }) })),
        error => error.status === status && error.code === code && error.message === 'Account unavailable');
    });
  }
}

test('practice progress client starts and completes frozen rounds',async()=>{const calls=[];const fetchImpl=async(url,options)=>{calls.push([url,options]);return{ok:true,json:async()=>({id:'s1'})};};const client=createPracticeProgressClient(fetchImpl);await client.start('meaning','N3',['a::0']);await client.completeQuestion('s1','a::0',true);await client.completeSession('s1');assert.deepEqual(calls.map(item=>item[0]),['/api/learning/practice/sessions','/api/learning/practice/sessions/s1/questions/a%3A%3A0/complete','/api/learning/practice/sessions/s1/complete']);});


test('comprehensive client explicitly opts into grouped meaning answers',async()=>{
 let body;
 const client=createPracticeProgressClient(async(url,options)=>{body=JSON.parse(options.body);return{ok:true,json:async()=>({})};});
 await client.answerComprehensive({book_title:'教材',version:1,unit:'a::0',kind:'meaning',correct:true});
 assert.equal(body.group_meanings,true);assert.equal(body.unit,'a::0');
});
