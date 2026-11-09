import test from "node:test";
import assert from "node:assert/strict";

import { renderPage, renderPageStatus } from "../components/page-shell.js";

const card = {
  id: "card_one",
  content: {
    grammar: "～ことから",
    variants: [],
    usages: [{ meaning: "表示依据。", connection: null, collocations: [], example: { ja: null, zh: null }, notes: null }]
  },
  source: { display: "N2语法第42页" },
  review: { status: "ready", issues: [] }
};

test("page_omits_visible_card_navigation_row", () => {
  const html = renderPage(card, { current: 1, total: 5 });

  assert.doesNotMatch(html, /card-navigation/);
  assert.doesNotMatch(html, /上一张卡片|下一张卡片|左右滑动切换卡片/);
  assert.doesNotMatch(html, /confetti/);
  assert.match(html, /data-role="card-stack"/);
  assert.doesNotMatch(html, /class="stack-card/);
});

test("moves_brand_name_from_top_bar_to_page_footer", () => {
  const html = renderPage(card, { current: 1, total: 5 });
  const topBar = html.match(/<header class="top-bar"[\s\S]*?<\/header>/)?.[0] ?? "";

  assert.doesNotMatch(topBar, /おめでどう/);
  assert.match(html, /class="app-brand"[^>]*>おめでどう</);
});

test("card top bar keeps exit active and category selection disabled", () => {
  const html = renderPage(card, { current: 1, total: 1 });
  assert.match(html, /data-action="exit"/);
  assert.match(html, /data-action="categories"[^>]*disabled/);
});

test('standalone cards show the count over the shared progress track without a page title',()=>{
  const html=renderPage(card,{current:3,total:20});
  const top=html.match(/<header class="top-bar"[\s\S]*?<\/header>/)[0];
  assert.doesNotMatch(top,/文法カード|top-bar__title"/);
  assert.match(top,/role="progressbar"[^>]*aria-valuenow="3"[^>]*aria-valuemax="20"/);
  assert.match(top,/width:15%/);
  assert.match(top,/learning-progress__value[^>]*>3\/20</);
});

test('swipe hints are decorative and only appear for a deck with multiple cards',()=>{
  const html=renderPage(card,{current:1,total:5});
  assert.equal((html.match(/class="card-neighbor /g)??[]).length,2);
  assert.equal((html.match(/class="card-neighbor [^"]+" aria-hidden="true"/g)??[]).length,2);
  assert.equal((html.match(/data-role="grammar-card"/g)??[]).length,1);
  assert.doesNotMatch(renderPage(card,{current:1,total:1}),/class="card-neighbor /);
});

test('standalone cards default to name reading audio and meaning, with full details available in the same shell',()=>{
  const input={...card,content:{...card.content,reading:'ことから',usages:[{...card.content.usages[0],connection:'名詞＋ことから',example:{ja:'例文',zh:'例句'}}]}};
  const preview=renderPage(input,{current:1,total:5});
  assert.match(preview,/grammar-card--preview/);
  assert.match(preview,/～ことから|表示依据/);
  assert.match(preview,/data-role="grammar-audio"/);
  assert.doesNotMatch(preview,/data-role="connection"|data-role="example-ja"/);
  const detail=renderPage(input,{current:1,total:5},undefined,{preview:false});
  assert.match(detail,/data-role="connection"/);
  assert.doesNotMatch(detail,/grammar-card--preview/);
  assert.match(detail,/app-shell--card-browser/);
});

test("renders_plain_semantic_states_without_changing_card_markup", () => {
  const loading = renderPageStatus("正在加载卡片…", { busy: true });
  const failure = renderPageStatus("卡片加载失败。", { error: true });

  assert.match(loading, /aria-busy="true"/);
  assert.match(loading, /role="status"[^>]*>正在加载卡片…/);
  assert.match(failure, /role="alert"[^>]*>卡片加载失败。/);
  assert.doesNotMatch(loading + failure, /data-role="grammar-card"/);
});

test("error state can expose an accessible retry action", () => {
  const failure = renderPageStatus("卡片加载失败。", {
    error: true,
    action: { name: "retry", label: "重新加载" }
  });
  assert.match(failure, /role="alert"/);
  assert.match(failure, /data-action="retry"/);
  assert.match(failure, />重新加载</);
});
