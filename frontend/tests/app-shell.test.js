import test from "node:test";
import assert from "node:assert/strict";
import { renderAppShell } from "../components/app-shell.js";
import * as learningHome from "../components/learning-home.js";
const { renderLearningHome } = learningHome;
import { renderPlaceholderPage } from "../components/placeholder-page.js";

test("renders the three navigation items in product order", () => {
  const html = renderAppShell("<p>content</p>", { route: "learning" });
  assert.ok(html.indexOf("拼图奖励") < html.indexOf("学习"));
  assert.ok(html.indexOf("学习") < html.indexOf("我的"));
  assert.match(html, /aria-current="page"[^>]*>[^<]*学习|data-route="learning"[^>]*aria-current="page"/);
  assert.match(html, /app-shell--route-learning/);
  assert.match(html, /data-icon="puzzle"/);
  assert.match(html, /data-icon="fireworks"/);
  assert.match(html, /class="bottom-nav__fireworks"/);
  assert.match(html, /data-icon="user"/);
  assert.doesNotMatch(html, />[◇▤○]</);
});

test("learning home presents the selected book from source.display with progress and multi-select levels", () => {
  const html = renderLearningHome({ book: { display: "N1必背1000词", total: 100, levels: ["N1", "N2"] }, selectedLevels: ["N1", "N2"] });
  assert.match(html, /N1必背1000词/);
  assert.match(html, /修改/);
  assert.match(html, /role="progressbar"|<progress/);
  assert.match(html, /100/);
  assert.match(html, /Round 1/);
  assert.match(html, /0 \/ 100 张/);
  assert.doesNotMatch(html, /轮次待接入|— \/ 100 张/);
  for (const level of ["N1", "N2", "N3", "N4", "N5"]) assert.match(html, new RegExp(`>${level}<`));
  assert.match(html, /data-book-level="N1"[^>]*aria-pressed="true"/);
  assert.match(html, /data-book-level="N2"[^>]*aria-pressed="true"/);
  assert.doesNotMatch(html, /level-sheep|learning-books__heading|learning-books__note/);
});

test("learning home keeps four actions in order and marks pending features", () => {
  const html = renderLearningHome({ book: { display: "教材", total: 3, levels: ["N2"] }, selectedLevels: [] });
  assert.equal((html.match(/class="learning-action learning-action--/g) ?? []).length, 4);
  const actions = html.slice(html.indexOf('class="learning-actions"'));
  assert.ok(actions.indexOf("综合") < actions.indexOf("卡片"));
  assert.ok(actions.indexOf("卡片") < actions.indexOf("含义"));
  assert.ok(actions.indexOf("含义") < actions.indexOf("接续"));
  assert.match(actions, /data-route="comprehensive"/);
  assert.equal((actions.match(/paper-sheep\.png/g) ?? []).length, 4);
  assert.match(html, /data-route="cards"/);
  assert.match(html, /data-route="meaning-practice"/);
  assert.match(html, /data-route="connection-practice"/);
  assert.match(html, /综合[^<]*<\/span>|综合/);
});

test('the supplied blue textbook cover stays alongside its information panel', () => {
  const html = renderLearningHome({ book: { display: '蓝宝书', total: 8, levels: ['N2'] } });
  assert.match(html, /lanbaoshu-cover\.png/);
  assert.match(html, /alt="蓝宝书封面"/);
  assert.match(html, /<section class="learning-book-feature"[^>]*>[\s\S]*learning-book-feature__cover[\s\S]*learning-book-feature__details[\s\S]*<\/section>/);
});

test('one textbook panel groups the cover, live round badge, progress metadata and level bar',()=>{
 const html=renderLearningHome({book:{display:'蓝宝书',total:8,completed:5,round:1,levels:['N1','N2']},selectedLevels:['N2']});
 assert.match(html,/进行中 · 第 1 轮/);assert.match(html,/learning-book-feature__status/);
 assert.match(html,/>修改 ›<\/button>/);assert.doesNotMatch(html,/data-action="edit-plan"|>修改计划<\/button>/);
 assert.ok(html.indexOf('learning-book-feature__heading')<html.indexOf('learning-book-feature__summary'));
 assert.ok(html.indexOf('learning-book-feature__summary')<html.indexOf('learning-book-feature__progress'));
 assert.ok(html.indexOf('learning-book-feature__progress')<html.indexOf('learning-book-feature__levels'));
 assert.match(html,/aria-valuenow="63"/);assert.match(html,/data-book-level="N2"[^>]*aria-pressed="true"/);
 for(const [completed,status]of [[0,'待开始'],[8,'本轮完成']])assert.match(renderLearningHome({book:{display:'教材',total:8,completed,levels:[]}}),new RegExp(status));
});

test('every sheep action places its visible caption after the image within the same button',()=>{
 const html=renderLearningHome({book:{display:'教材',total:8,levels:[]}});
 const buttons=[...html.matchAll(/<button[^>]*data-learning-action[^>]*>([\s\S]*?)<\/button>/g)];
 assert.equal(buttons.length,4);
 for(const button of buttons)assert.ok(button[1].indexOf('learning-action__sheep')<button[1].indexOf('learning-action__title'));
});

test('sheep actions start unselected and only the explicitly chosen feature is selected', () => {
  const book = { display: '蓝宝书', total: 8, levels: ['N2'] };
  const initial = renderLearningHome({ book });
  const actions = initial.slice(initial.indexOf('class="learning-actions"'));
  assert.equal((actions.match(/aria-pressed="false"/g) ?? []).length, 4);
  assert.doesNotMatch(actions, /aria-pressed="true"/);
  const selected = renderLearningHome({ book, selectedAction: 'cards' });
  assert.match(selected, /data-learning-action="cards"[^>]*aria-pressed="true"/);
  assert.equal((selected.match(/data-learning-action="[^"]+" aria-pressed="true"/g) ?? []).length, 1);
  assert.doesNotMatch(initial, /综合学习计入教材轮次；缺接续题的语法待补齐后学习|learning-home__pending/);
});

test("learning home reports loading, failed, and empty published book states", () => {
  for (const status of ["loading", "error", "empty"]) {
    const html = renderLearningHome({ status });
    assert.match(html, /role="status"|role="alert"/);
    assert.doesNotMatch(html, /蓝宝书|TRY N2/);
  }
});

test('textbook picker exposes published titles and a single current selection', () => {
  const html = learningHome.renderBookPicker([{ display: '<long title>', total: 2 }, { display: 'B', total: 1 }], 'B');
  assert.match(html, /role="dialog" aria-modal="true" aria-labelledby="book-picker-title"/);
  assert.match(html, /数量按语法卡去重/);
  assert.match(html, /&lt;long title&gt;/);
  assert.doesNotMatch(html, /<long title>/);
  assert.equal((html.match(/aria-current="true"/g) ?? []).length, 1);
  assert.match(html, /data-action="close-book-picker" aria-label="关闭教材选择"/);
  assert.match(renderLearningHome({ book: { display: 'B', total: 1, levels: [] } }), /data-action="switch-book" aria-label="修改教材与学习计划"/);
});

test("placeholder page clearly marks unavailable areas", () => {
  assert.match(renderPlaceholderPage({ title: "拼图奖励", description: "奖励内容正在准备中。" }), /即将开放/);
});

test('account flow routes reuse the shell with no bottom navigation', () => {
  for (const route of ['login', 'register', 'verify-email', 'forgot-password', 'reset-password', 'account-status']) {
    const html = renderAppShell('<form></form>', { route });
    assert.match(html, /app-shell/); assert.doesNotMatch(html, /bottom-nav|App 主导航/);
  }
});
