import test from 'node:test';
import assert from 'node:assert/strict';
import { shuffleConnectionOptions } from '../data/connection-exercises.js';
import { renderConnectionPractice } from '../components/connection-practice.js';

const exercise=Object.freeze({id:'e1',grammar:'文法',connection:'接続',sentenceBefore:'例',sentenceAfter:'。',options:Object.freeze(['correct','b','c','d'].map(id=>Object.freeze({id,text:id}))),correctOptionId:'correct'});

test('connection shuffle can place the correct answer in any of four positions without changing its identity',()=>{
 for(let target=0;target<4;target++){
   // Choose the last swap involving position zero to cover every result slot.
   const samples=target===3?[0,0.99,0.99]:target===2?[0.99,0,0.99]:target===1?[0.99,0.99,0]:[0.99,0.99,0.99];
   let i=0;const shuffled=shuffleConnectionOptions(exercise,()=>samples[i++]);
   assert.equal(shuffled.options.findIndex(o=>o.id===shuffled.correctOptionId),target);
   assert.deepEqual([...shuffled.options].map(o=>o.id).sort(),['b','c','correct','d']);
   assert.equal(exercise.options[0].id,'correct');
 }
});

test('connection option order is stable through answers, saving and detail re-render',()=>{
 const shuffled=shuffleConnectionOptions(exercise,()=>0);
 const ids=html=>[...html.matchAll(/data-connection-option-id="([^"]+)"/g)].map(m=>m[1]);
 const initial=ids(renderConnectionPractice({exercise:shuffled,current:1,total:1}));
 for(const state of [{selectedOptionId:'b'},{selectedOptionId:'correct',answeredCorrect:true},{selectedOptionId:'correct',answeredCorrect:true,saving:true}]){
   assert.deepEqual(ids(renderConnectionPractice({exercise:shuffled,current:1,total:1,...state})),initial);
 }
 assert.equal(shuffled.correctOptionId,'correct');
});
