import test from 'node:test';
import assert from 'node:assert/strict';
import { updateConnectionFeedback } from '../components/connection-practice.js';

const node = () => {
  const classes = new Set();
  return { textContent:'', disabled:false, attributes:{}, classList:{toggle:(name,on)=>on?classes.add(name):classes.delete(name), contains:name=>classes.has(name)}, setAttribute(name,value){this.attributes[name]=value;} };
};

test('connection feedback keeps the existing card, options and event nodes', () => {
  const blank=node(), hint=node(), previous=node(), footer=node();
  const options=['a','b','c','d'].map(id=>{const button=node(), mark=node();return Object.assign(button,{dataset:{connectionOptionId:id},querySelector:()=>mark,mark});});
  const root={querySelector:selector=>({'.connection-practice-blank':blank,'.connection-practice-hint':hint,'.connection-card-footer':footer,"[data-action='review-previous-connection']":previous}[selector]),querySelectorAll:()=>options};
  Object.defineProperty(root,'innerHTML',{set(){throw new Error('Answering must not replace the card');}});
  const exercise={options:options.map((o,index)=>({id:o.dataset.connectionOptionId,text:`答え${index}`}))};
  assert.equal(updateConnectionFeedback(root,{exercise,selectedOptionId:'a',answeredCorrect:false}),true);
  assert.equal(blank.textContent,'答え0'); assert.equal(hint.attributes['aria-hidden'],'false');
  assert.equal(options[0].mark.textContent,'×'); assert.equal(options[0].disabled,false);
  updateConnectionFeedback(root,{exercise,selectedOptionId:'b',answeredCorrect:true,saving:true});
  assert.equal(options[0].mark.textContent,''); assert.equal(options[1].mark.textContent,'√');
  assert.doesNotMatch(footer.innerHTML, /正在保存|<button/);
  assert.ok(options.every(o=>o.disabled)); assert.equal(previous.disabled,true);
});
