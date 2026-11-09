import test from 'node:test';
import assert from 'node:assert/strict';
import { filterAuxiliaryDeck } from '../lib/learning-books.js';

const deck = { cards: [
  { id:'a', source:{book_title:'A',level:'N1'} },
  { id:'b', source:{book_title:'A',level:'N2'} },
  { id:'c', source:{book_title:'A',level:null} },
  { id:'d', source:{book_title:'B',level:'N2'} }
] };
test('auxiliary content includes ungraded grammar with every selected level',()=>{
  assert.deepEqual(filterAuxiliaryDeck(deck,'A',[]).cards.map(c=>c.id),['a','b','c']);
  assert.deepEqual(filterAuxiliaryDeck(deck,'A',['N2']).cards.map(c=>c.id),['b','c']);
  assert.deepEqual(filterAuxiliaryDeck(deck,'A',['N1','N2']).cards.map(c=>c.id),['a','b','c']);
  assert.equal(deck.cards.length,4);
});
