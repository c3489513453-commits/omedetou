import test from 'node:test';
import assert from 'node:assert/strict';
import { bindMeaningCardNavigation } from '../lib/meaning-card-navigation.js';

function harness() {
  const handlers = new Map(), navigations = [], focusEvents = [];
  const card = { focus: options => focusEvents.push(options), addEventListener: (name, fn) => handlers.set(name, fn) };
  bindMeaningCardNavigation({ querySelector: () => card }, direction => navigations.push(direction));
  const down = (x=200,y=100,excluded=false) => handlers.get('pointerdown')({clientX:x,clientY:y,pointerId:1,target:{closest:()=>excluded?{}:null}});
  const up = (x,y=100) => handlers.get('pointerup')({clientX:x,clientY:y,pointerId:1});
  return { handlers, card, navigations, down, up, focusEvents };
}

test('horizontal swipes navigate history and suppress the resulting option click', () => {
  const h=harness(); h.down(); h.up(300); assert.deepEqual(h.navigations,[1]);
  let prevented=0; h.handlers.get('click')({preventDefault(){prevented++},stopPropagation(){prevented++}}); assert.equal(prevented,2);
  h.down(); h.up(80); assert.deepEqual(h.navigations,[1,-1]);
});

test('vertical scrolling, nested audio/panels and cancelled gestures cannot change cards', () => {
  const h=harness(); h.down(); h.up(260,250); h.down(200,100,true); h.up(300);
  h.down(); h.handlers.get('pointercancel')(); h.up(300); assert.deepEqual(h.navigations,[]);
});

test('arrow keys navigate only when the card frame itself has keyboard focus', () => {
  const h=harness(); const key=(target,key)=>h.handlers.get('keydown')({target,key,preventDefault(){}});
  key({},'ArrowLeft'); key(h.card,'ArrowLeft'); key(h.card,'ArrowRight'); assert.deepEqual(h.navigations,[-1,1]); assert.equal(h.focusEvents.length,2);
});
