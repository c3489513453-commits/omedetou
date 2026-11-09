import test from 'node:test';
import assert from 'node:assert/strict';
import { renderLearningProgress } from '../components/learning-progress.js';

test('progress places its count over the rounded track and scales the fill',()=>{
  const html=renderLearningProgress({current:1,total:10,label:'学习进度'});
  assert.match(html,/role="progressbar"[^>]*aria-valuenow="1"[^>]*aria-valuemax="10"/);
  assert.match(html,/width:10%/);
  assert.match(html,/learning-progress__value[^>]*>1\/10</);
});
test('empty and complete progress never produce invalid fill widths',()=>{
  assert.match(renderLearningProgress({current:0,total:0}),/width:0%/);
  assert.match(renderLearningProgress({current:8,total:8}),/width:100%/);
});
