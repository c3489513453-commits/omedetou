import test from "node:test";
import assert from "node:assert/strict";
import { renderPuzzleRewards } from "../components/puzzle-rewards.js";
import { buildPuzzleWeekState } from "../lib/puzzle-week.js";
import { puzzleClipPath, puzzleEdgeClasses } from "../lib/puzzle-mask.js";
import { readFileSync } from "node:fs";
import { resolveAdjacentPuzzleMonth } from "../lib/puzzle-week.js";
import { createPuzzlePreviewData } from "../data/puzzle-preview.js";

const days=[{date:"2026-10-06",day:6,mark:"thin",meaning_completed:8,connection_completed:6,grammar_completed:2,piece_id:null},{date:"2026-10-08",day:8,mark:"solid",meaning_completed:4,connection_completed:2,grammar_completed:3,piece_id:"r1c1"}];
const pieces=[{piece_id:"r1c1",row:0,column:0,image_url:"/p1",edges:{top:"flat",right:"tab",bottom:"blank",left:"flat"},acquired:true,acquired_date:"2026-10-08"},{piece_id:"r1c2",row:0,column:1,image_url:"/p2",edges:{},acquired:false,acquired_date:null}];
function view(yearMonth="2026-10",selectedDate=null){return {week:buildPuzzleWeekState({yearMonth,today:"2026-10-09"}),selectedDate};}
function data(overrides={}){return {status:"available",year_month:"2026-10",display_mode:"jigsaw",acquired_count:1,total_count:25,learning_days_total:2,month_grammar_completed:4,master_url:"/master",thumbnail_url:"/thumb",calendar:days,months:[],pieces,...overrides};}

test('footer switches between the authoritative monthly and selected-day comprehensive counts',()=>{
 const monthly=()=>renderPuzzleRewards(data(),view());
 assert.match(monthly(),/本月共学习2天，学习语法4个/);
 const selected=renderPuzzleRewards(data(),view('2026-10','2026-10-08'));
 assert.match(selected,/学习语法3个/);assert.doesNotMatch(selected,/本月共学习|接续练习 2 道/);
 assert.match(monthly(),/本月共学习2天，学习语法4个/);
 assert.match(renderPuzzleRewards(data({month_grammar_completed:1}),view()),/学习语法1个/);
 const unknown=renderPuzzleRewards(data({month_grammar_completed:null}),view());
 assert.match(unknown,/语法数量暂无统计/);assert.doesNotMatch(unknown,/学习语法—个/);
});

test("current month renders learning summary, brand, week and jigsaw shadows",()=>{const html=renderPuzzleRewards(data(),view());assert.match(html,/学习日[\s\S]*>2</);assert.match(html,/おめでどう/);assert.match(html,/puzzle-summary__rule/);assert.match(html,/puzzle-week/);assert.match(html,/puzzle-board--jigsaw/);assert.match(html,/is-missing/);assert.match(html,/edge-right-tab/);assert.match(html,/--puzzle-display-ratio/);});
test("selected reward date outlines its piece and shows the practice summary in a separate row below the legend",()=>{const html=renderPuzzleRewards(data(),view("2026-10","2026-10-08"));assert.match(html,/is-selected/);assert.doesNotMatch(html,/10月8日/);assert.match(html,/学习语法3个/);assert.match(html,/aria-pressed="true"/);assert.ok(html.indexOf("puzzle-day-summary-slot")>html.indexOf("puzzle-stage"));assert.ok(html.indexOf("puzzle-day-summary-slot")>html.indexOf("puzzle-legend"));});

test('current and history selections draw solid outlines in a board overlay outside the piece clip',()=>{
 const outline=puzzleClipPath(pieces[0].edges);
 for(const display_mode of ['jigsaw','history_grid']) {
  const selected=renderPuzzleRewards(data({display_mode}),view('2026-10','2026-10-08'));
  assert.ok(selected.includes(`class="puzzle-piece__selection-solid" d="${outline}"`));
  assert.match(selected,/class="puzzle-selection-overlay"/);
  assert.match(selected,/<rect width="100%" height="100%" rx="1.15rem"/);
  assert.match(selected,/<feMorphology[^>]*operator="erode"/);
  assert.match(selected,/<feComposite[^>]*operator="out"/);
  assert.match(selected,/transform="translate\(-0\.14 -0\.14\) scale\(1\.28\)"/);
  assert.equal((selected.match(/class="puzzle-piece__selection-solid"/g)??[]).length,1);
  assert.doesNotMatch(selected,/puzzle-piece__selection-runner/);
  assert.doesNotMatch(renderPuzzleRewards(data({display_mode}),view()),/puzzle-selection-overlay/);
 }
});
test("unfinished history uses one continuous mask beneath original acquired cuts",()=>{const historyPieces=Array.from({length:25},(_,index)=>({...pieces[0],piece_id:`r${Math.floor(index/5)+1}c${index%5+1}`,row:Math.floor(index/5),column:index%5,acquired:index<8,acquired_date:index<8?`2026-09-${String(index+1).padStart(2,"0")}`:null}));const html=renderPuzzleRewards(data({year_month:"2026-09",display_mode:"history_grid",acquired_count:8,pieces:historyPieces}),view("2026-09"));assert.match(html,/puzzle-board--history/);assert.match(html,/is-protected/);assert.match(html,/puzzle-history-pieces has-missing/);assert.match(html,/--history-source:url\('\/master'\)/);assert.equal((html.match(/data-history-piece=/g)??[]).length,25);assert.equal((html.match(/data-history-piece=[^>]*is-acquired[^>]*has-texture[^>]*is-composite-source/g)??[]).length,8);assert.equal((html.match(/data-history-piece=[^>]*is-missing/g)??[]).length,17);assert.equal((html.match(/<clipPath id="history-puzzle-clip-/g)??[]).length,8);assert.equal((html.match(/clip-path:url\('#history-puzzle-clip-/g)??[]).length,8);assert.equal((html.match(/puzzle-piece__seam--history/g)??[]).length,8);assert.doesNotMatch(html,/is-missing[^>]*has-texture/);assert.doesNotMatch(html,/is-missing[^>]*clip-path/);assert.ok(html.indexOf("puzzle-history-pieces")<html.indexOf("puzzle-history-calendar"));});
test("completed history reveals the full image with original cut texture on all tiles",()=>{const completePieces=Array.from({length:25},(_,index)=>({...pieces[0],piece_id:`r${Math.floor(index/5)+1}c${index%5+1}`,row:Math.floor(index/5),column:index%5,acquired:true,acquired_date:`2026-09-${String(index+1).padStart(2,"0")}`}));const html=renderPuzzleRewards(data({year_month:"2026-09",display_mode:"history_grid",acquired_count:25,pieces:completePieces}),view("2026-09"));assert.doesNotMatch(html,/is-protected/);assert.equal((html.match(/data-history-piece=/g)??[]).length,25);assert.equal((html.match(/<clipPath id="history-puzzle-clip-/g)??[]).length,25);assert.equal((html.match(/puzzle-piece__seam--history/g)??[]).length,25);assert.doesNotMatch(html,/is-missing/);});
test("history and unavailable states remain explicit",()=>assert.match(renderPuzzleRewards({status:"unavailable",year_month:"2026-10",calendar:[],months:[]},view()),/本月拼图尚未开放/));
test("edge helper emits four stable classes",()=>assert.equal(puzzleEdgeClasses({top:"flat",right:"tab",bottom:"blank",left:"flat"}),"edge-top-flat edge-right-tab edge-bottom-blank edge-left-flat"));
test("current pieces use complementary rounded interlocking paths",()=>{const html=renderPuzzleRewards(data(),view());assert.match(html,/<clipPath[^>]*clipPathUnits="objectBoundingBox"/);assert.match(html,/clip-path:url\('#puzzle-clip-/);assert.match(puzzleClipPath({top:"tab"}),/C\.44 0 \.56 0 \.58 \.08/);assert.match(puzzleClipPath({right:"blank"}),/C\.78 \.44 \.78 \.56 \.86 \.58/);assert.match(puzzleClipPath({bottom:"blank"}),/C\.56 \.78 \.44 \.78 \.42 \.86/);assert.match(puzzleClipPath({left:"blank"}),/C\.22 \.56 \.22 \.44 \.14 \.42/);});
test("week uses Japanese weekday abbreviations",()=>{const html=renderPuzzleRewards(data(),view());for(const label of ["月","火","水","木","金","土","日"])assert.match(html,new RegExp(`<span>${label}</span>`));});
test("puzzle visual rules use the shared pink token and no week panel",()=>{const css=readFileSync(new URL("../styles/app.css",import.meta.url),"utf8");assert.match(css,/--puzzle-accent:var\(--color-accent-celebration\)/);assert.match(css,/\.puzzle-summary__metric span[^}]*color:var\(--puzzle-accent\)/);assert.match(css,/\.puzzle-week\{[^}]*background:transparent/);});
test("puzzle swipe resolves the adjacent configured month",()=>{const months=[{year_month:"2026-10"},{year_month:"2026-09"},{year_month:"2026-08"}];assert.equal(resolveAdjacentPuzzleMonth(months,"2026-10",1),null);assert.equal(resolveAdjacentPuzzleMonth(months,"2026-10",-1),"2026-09");assert.equal(resolveAdjacentPuzzleMonth(months,"2026-09",1),"2026-10");});
test("isolated preview includes current plus September August and July states",()=>{const current=createPuzzlePreviewData("current","2026-10-09");const september=createPuzzlePreviewData("2026-09","2026-10-09");const august=createPuzzlePreviewData("2026-08","2026-10-09");const july=createPuzzlePreviewData("2026-07","2026-10-09");assert.deepEqual(current.months.map(item=>item.year_month),["2026-10","2026-09","2026-08","2026-07"]);assert.equal(current.display_mode,"jigsaw");assert.equal(september.display_mode,"history_grid");assert.equal(september.master_url,"/frontend/assets/rewards/puzzle-preview-2026-09.png");assert.equal(september.acquired_count,11);assert.equal(august.acquired_count,0);assert.ok(august.calendar.some(day=>day.mark==="thin"));assert.equal(july.acquired_count,8);assert.ok(july.calendar.some(day=>day.mark==="solid"));});
test("preview jigsaw edges are complementary on every shared boundary",()=>{const pieces=createPuzzlePreviewData("current","2026-10-09").pieces;const at=(row,column)=>pieces.find(piece=>piece.row===row&&piece.column===column);const opposite=value=>value==="tab"?"blank":"tab";for(let row=0;row<5;row+=1){for(let column=0;column<5;column+=1){const piece=at(row,column);if(column<4)assert.equal(piece.edges.right,opposite(at(row,column+1).edges.left),`horizontal ${row},${column}`);if(row<4)assert.equal(piece.edges.bottom,opposite(at(row+1,column).edges.top),`vertical ${row},${column}`);}}});
test("page omits month pills and preview copy while swipe data remains available",()=>{const html=renderPuzzleRewards({...data(),preview:true,months:[{year_month:"2026-10"},{year_month:"2026-09"}]},view());assert.doesNotMatch(html,/data-puzzle-month/);assert.doesNotMatch(html,/开发预览数据/);});
test("month row keeps only the month title and progress",()=>{const html=renderPuzzleRewards(data(),view());assert.doesNotMatch(html,/>当月</);assert.doesNotMatch(html,/>完成月</);assert.match(html,/puzzle-month-label[^]*2026 · 十月[^]*1\/25/);assert.match(html,/--puzzle-display-ratio:1 \/ 1/);});
test("rewards page has no inner color block and owns a single viewport",()=>{const css=readFileSync(new URL("../styles/app.css",import.meta.url),"utf8");assert.match(css,/\.app-content--rewards\{[^}]*overflow:hidden/);assert.match(css,/\.puzzle-page\{[^}]*background:transparent/);assert.match(css,/\.puzzle-stage\{[^}]*height:auto/);});
test("month row board footer and stage share one aligned width with breathing room",()=>{const css=readFileSync(new URL("../styles/app.css",import.meta.url),"utf8");assert.match(css,/--puzzle-content-width:/);assert.match(css,/\.puzzle-month-label\{[^}]*width:var\(--puzzle-content-width\)[^}]*padding:0[^}]*margin:[^;]*auto/);assert.match(css,/\.puzzle-stage\{[^}]*width:var\(--puzzle-content-width\)/);assert.match(css,/\.puzzle-afterboard\{[^}]*width:var\(--puzzle-content-width\)[^}]*margin:[^;]*auto/);assert.match(css,/\.puzzle-page\{[^}]*row-gap:clamp\(/);});
test("unselected pieces meet at a fine seam while selection adds a thick edge",()=>{const css=readFileSync(new URL("../styles/app.css",import.meta.url),"utf8");assert.match(puzzleClipPath({}),/^M\.11 \.11/);assert.match(css,/\.puzzle-piece\.is-selected\{[^}]*transform:none/);assert.match(css,/\.puzzle-selection-overlay\{[^}]*pointer-events:none[^}]*color:var\(--color-review-warning\)/);assert.doesNotMatch(css,/puzzle-outline-travel|stroke-dasharray/);});
test("week marks share the pink token and today's dot hugs the date",()=>{const css=readFileSync(new URL("../styles/app.css",import.meta.url),"utf8");assert.match(css,/\.puzzle-week__day--thin strong\{[^}]*var\(--puzzle-accent\)/);assert.match(css,/\.puzzle-week__day--solid strong\{[^}]*background:var\(--puzzle-accent\)/);assert.match(css,/\.puzzle-week__day i\{[^}]*bottom:\.12rem/);});
test("week and month swipe listeners do not capture taps away from date and piece buttons",()=>{const source=readFileSync(new URL("../app.js",import.meta.url),"utf8");const puzzleRoute=source.slice(source.indexOf("async function renderPuzzleRoute"),source.indexOf("function renderRoute"));assert.doesNotMatch(puzzleRoute,/week\.setPointerCapture/);assert.doesNotMatch(puzzleRoute,/stage\.setPointerCapture/);});
test("month metadata matches the legend type scale",()=>{const css=readFileSync(new URL("../styles/app.css",import.meta.url),"utf8");assert.match(css,/\.puzzle-month-label strong\{[^}]*font-size:\.72rem/);assert.match(css,/\.puzzle-month-label small\{[^}]*font-size:\.72rem/);});
test("current and history boards share the same full size and rounded outer frame",()=>{const css=readFileSync(new URL("../styles/app.css",import.meta.url),"utf8");assert.match(css,/\.puzzle-board\{[^}]*width:100%[^}]*border-radius:1\.15rem[^}]*overflow:hidden/);assert.match(css,/\.puzzle-board--jigsaw\{[^}]*width:100%[^}]*margin-top:0/);assert.match(css,/\.puzzle-board--history\{[^}]*border-radius:1\.15rem/);});
test("history removes the badge and uses a continuous masked underlay behind missing tiles",()=>{const css=readFileSync(new URL("../styles/app.css",import.meta.url),"utf8");assert.match(css,/\.puzzle-history-pieces\{[^}]*grid-template-columns:repeat\(5,1fr\)/);assert.match(css,/\.puzzle-history-pieces\.has-missing::before\{[^}]*var\(--history-source\)[^}]*background-blend-mode:screen/);assert.match(css,/\.puzzle-history-pieces \.puzzle-piece\{[^}]*margin:0[^}]*clip-path:none/);assert.match(css,/\.puzzle-history-pieces \.puzzle-piece\.is-missing\{[^}]*background:none[^}]*filter:none/);assert.match(css,/\.puzzle-history-pieces \.puzzle-piece\.is-acquired\{[^}]*opacity:1/);assert.doesNotMatch(css,/content:"尚未集齐"/);assert.match(css,/\.puzzle-history-calendar\{[^}]*background:transparent[^}]*box-shadow:none[^}]*backdrop-filter:none/);});
test("jigsaw shares the full week width",()=>{const css=readFileSync(new URL("../styles/app.css",import.meta.url),"utf8");assert.match(css,/--puzzle-content-width:100%/);});
test("all current pieces slice the master image with expanded-edge compensation",()=>{const css=readFileSync(new URL("../styles/app.css",import.meta.url),"utf8");const html=renderPuzzleRewards(data(),view());assert.match(html,/puzzle-piece[^\"]*is-composite-source/);assert.doesNotMatch(html,/background-image:url\('\/p1'\)/);assert.match(html,/background-image:url\('\/master'\)/);assert.match(html,/--piece-x:-3\.793%;--piece-y:-3\.793%/);assert.match(css,/\.puzzle-piece\.is-composite-source\{[^}]*background-size:390% 390%[^}]*background-position:var\(--piece-x\) var\(--piece-y\)/);});
test("default seams stay fine and connected without blurred joint blobs",()=>{const css=readFileSync(new URL("../styles/app.css",import.meta.url),"utf8");assert.match(css,/\.puzzle-board--jigsaw \.puzzle-piece\.is-acquired\{[^}]*drop-shadow\(0 0 \.45px/);assert.match(css,/\.puzzle-board--jigsaw \.puzzle-piece\.is-missing\{[^}]*opacity:1[^}]*background-blend-mode:screen[^}]*drop-shadow\(0 0 \.9px/);assert.doesNotMatch(css,/\.puzzle-board--jigsaw \.puzzle-piece\.is-missing\{[^}]*blur\(/);});
test("each piece draws its complete thin seam path",()=>{const css=readFileSync(new URL("../styles/app.css",import.meta.url),"utf8");const html=renderPuzzleRewards(data(),view());assert.match(html,/class="puzzle-piece__seam"[^>]*viewBox="0 0 1 1"/);assert.match(css,/\.puzzle-piece__seam\{[^}]*stroke-width:\.55px/);assert.doesNotMatch(css,/\.is-selected \.puzzle-piece__seam\{[^}]*opacity:0/);});

test('dated statistics remain visible when old records have no dates',()=>{
 const known=data({grammar_statistics_complete:false,month_grammar_completed:2});
 assert.match(renderPuzzleRewards(known,view()),/学习语法2个/);
 assert.match(renderPuzzleRewards(known,view('2026-10','2026-10-06')),/学习语法2个/);
});

test('missing selected-day statistics never fall back to the monthly count or invent zero',()=>{
 const legacy=data({grammar_statistics_complete:false,calendar:[{date:'2026-10-08',grammar_completed:null}]});
 const html=renderPuzzleRewards(legacy,view('2026-10','2026-10-08'));
 assert.match(html,/语法数量暂无统计/);
 assert.doesNotMatch(html,/学习语法0个/);
 const noRecord=renderPuzzleRewards(data(),view('2026-10','2026-10-09'));
 assert.match(noRecord,/学习语法0个/);
 assert.doesNotMatch(noRecord,/本月共学习|学习语法4个/);
});
