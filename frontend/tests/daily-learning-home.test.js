import test from 'node:test';
import assert from 'node:assert/strict';
import { renderLearningHome } from '../components/learning-home.js';
const book={title:'教材',display:'教材',levels:[],total:8,completed:4,round:2,grammar_total:3,grammar_completed:1,grammar_remaining:2,daily_goal:2};
test('home uses grammar totals and an empty daily goal circle before completion',()=>{
 const html=renderLearningHome({book:{...book,daily_completed:1,daily_goal_reached:false}});
 assert.match(html,/1 \/ 3 条/); assert.match(html,/剩余 2 条/);
 assert.match(html,/今日 1 \/ 2 条/); assert.match(html,/data-daily-goal-complete="false"/);
 assert.doesNotMatch(html,/daily-goal__check/);
});
test('home daily goal circle becomes checked only when target is reached',()=>{
 const html=renderLearningHome({book:{...book,daily_completed:3,daily_goal_reached:true}});
 assert.match(html,/今日 3 \/ 2 条/); assert.match(html,/data-daily-goal-complete="true"/);
 assert.match(html,/daily-goal__check/);
});
