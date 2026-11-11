import test from 'node:test';
import assert from 'node:assert/strict';
import { updateAdminNavigation } from '../../src/omedetou_admin/static/navigation.js';

function links(){return ['dashboard','cards','connections','audio','processing','textbooks','puzzles','users','dev-mail'].map(name=>({href:`#/${name}`,attrs:{},active:false,getAttribute(key){return key==='href'?this.href:this.attrs[key];},setAttribute(key,value){this.attrs[key]=value;},removeAttribute(key){delete this.attrs[key];},classList:{toggle(){}}}));}
for(const [hash,expected] of [['','dashboard'],['#/cards/card_a12345678901?return_to=x','cards'],['#/connections/exercise_a12345678901','connections'],['#/audio?card_id=x','audio'],['#/textbooks?page=2','textbooks'],['#/processing?q=example','processing'],['#/sources','processing'],['#/users/user-id','users'],['#/puzzles','puzzles'],['#/dev-mail/message','dev-mail']]){
 test(`sidebar tracks ${hash||'initial page'}`,()=>{
  const nodes=links(),root={querySelectorAll:()=>nodes};
  updateAdminNavigation(root,hash);
  assert.deepEqual(nodes.filter(link=>link.attrs['aria-current']==='page').map(link=>link.href),[`#/${expected}`]);
  updateAdminNavigation(root,'#/audio');
  assert.deepEqual(nodes.filter(link=>link.attrs['aria-current']==='page').map(link=>link.href),['#/audio']);
 });
}
