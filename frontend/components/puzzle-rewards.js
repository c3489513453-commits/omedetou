import { puzzleClipPath, puzzleEdgeClasses } from "../lib/puzzle-mask.js";

const MONTHS=["一月","二月","三月","四月","五月","六月","七月","八月","九月","十月","十一月","十二月"];
const WEEKDAYS=["月","火","水","木","金","土","日"];
const escapeHtml=(value="")=>String(value).replace(/[&<>'"]/g,char=>({"&":"&amp;","<":"&lt;",">":"&gt;","'":"&#39;",'"':"&quot;"})[char]);

function summaryHeader(data){return `<header class="puzzle-summary"><div class="puzzle-summary__metric"><span>学习日</span><strong>${Number(data.learning_days_total??0)}</strong></div><span class="puzzle-summary__brand">おめでどう</span><i class="puzzle-summary__rule" aria-hidden="true"></i></header>`;}

function weekMarkup(data,viewState){
  const byDate=new Map((data.calendar??[]).map(item=>[item.date,item]));
  const week=viewState.week??{days:[],canMovePrevious:false,canMoveNext:false};
  const days=week.days.map((day,index)=>{const record=byDate.get(day.date);const mark=record?.mark?` puzzle-week__day--${record.mark}`:"";const selected=viewState.selectedDate===day.date;return `<button type="button" class="puzzle-week__day${mark}${day.isToday?' is-today':''}${day.disabled?' is-disabled':''}" data-puzzle-date="${day.date}" aria-pressed="${selected}" ${day.disabled?'disabled':''}><span>${WEEKDAYS[index]}</span><strong>${day.day}</strong>${day.isToday?'<i aria-label="今天"></i>':""}</button>`;}).join("");
  return `<section class="puzzle-week" aria-label="每周学习记录"><button class="puzzle-week__nav" type="button" data-action="puzzle-prev-week" aria-label="上一周" ${week.canMovePrevious?'':'disabled'}>‹</button><div class="puzzle-week__days">${days}</div><button class="puzzle-week__nav" type="button" data-action="puzzle-next-week" aria-label="下一周" ${week.canMoveNext?'':'disabled'}>›</button></section>`;
}

function selectedSummary(data, selectedDate) {
  const count = value => Number.isInteger(value) && value >= 0 ? String(value) : '—';
  const record = (data.calendar ?? []).find(item => item.date === selectedDate);
  const grammar = selectedDate ? (record ? record.grammar_completed : (data.grammar_statistics_complete === false ? null : 0)) : data.month_grammar_completed;
  const grammarText = Number.isInteger(grammar) && grammar >= 0 ? `学习语法${String(grammar)}个` : '语法数量暂无统计';
  const text = selectedDate ? grammarText : `本月共学习${count(data.learning_days_total)}天，${grammarText}`;
  const hint = data.grammar_statistics_complete === false ? '仅统计有日期的学习记录，未注明日期的历史记录保持原样' : '';
  return `<aside class="puzzle-day-summary"${hint ? ` title="${hint}"` : ''}>${text}</aside>`;
}

function calendarMarkup(yearMonth,marks=[]){const[year,month]=yearMonth.split("-").map(Number);const days=new Date(year,month,0).getDate();const offset=(new Date(year,month-1,1).getDay()+6)%7;const byDay=new Map(marks.map(item=>[item.day,item.mark]));return `<div class="puzzle-history-calendar"><div class="puzzle-history-calendar__week">${WEEKDAYS.map(day=>`<span>${day}</span>`).join("")}</div><div class="puzzle-history-calendar__days">${"<span></span>".repeat(offset)}${Array.from({length:days},(_,index)=>{const day=index+1;const mark=byDay.get(day);return `<span class="calendar-day ${mark?`calendar-day--${mark}`:""}">${day}</span>`;}).join("")}</div></div>`;}

function selectionOverlay(data, viewState) {
  const selected = (data.pieces ?? []).filter(piece => piece.acquired && piece.acquired_date === viewState.selectedDate);
  if (!selected.length) return '';
  const paths = selected.map(piece => {
    const x = Number((Number(piece.column) - .14).toFixed(2));
    const y = Number((Number(piece.row) - .14).toFixed(2));
    return `<path class="puzzle-piece__selection-solid" d="${puzzleClipPath(piece.edges ?? {})}" transform="translate(${x} ${y}) scale(1.28)" vector-effect="non-scaling-stroke"></path>`;
  }).join('');
  const id = `puzzle-selection-${String(data.year_month).replace(/[^a-zA-Z0-9-]/g, '')}`;
  return `<svg class="puzzle-selection-overlay" aria-hidden="true">
    <defs>
      <clipPath id="${id}-clip"><rect width="100%" height="100%" rx="1.15rem" ry="1.15rem"></rect></clipPath>
      <filter id="${id}-border" x="0" y="0" width="100%" height="100%" filterUnits="userSpaceOnUse" color-interpolation-filters="sRGB">
        <feMorphology in="SourceAlpha" operator="erode" radius="2" result="inner"></feMorphology>
        <feComposite in="SourceAlpha" in2="inner" operator="out" result="edge"></feComposite>
        <feFlood flood-color="currentColor" result="pink"></feFlood>
        <feComposite in="pink" in2="edge" operator="in"></feComposite>
      </filter>
    </defs>
    <g filter="url(#${id}-border)"><g clip-path="url(#${id}-clip)"><svg width="100%" height="100%" viewBox="0 0 5 5" preserveAspectRatio="none">${paths}</svg></g></g>
  </svg>`;
}

function currentBoard(data,viewState){const clipDefs=[];const compositeUrl=data.master_url??data.thumbnail_url??"";const pieces=(data.pieces??[]).map((piece,index)=>{const selected=piece.acquired&&piece.acquired_date===viewState.selectedDate;const clipId=`puzzle-clip-${index}-${String(piece.piece_id).replace(/[^a-zA-Z0-9_-]/g,"")}`;const pieceX=(-3.793+Number(piece.column)*26.897).toFixed(3);const pieceY=(-3.793+Number(piece.row)*26.897).toFixed(3);const pathData=puzzleClipPath(piece.edges??{});clipDefs.push(`<clipPath id="${clipId}" clipPathUnits="objectBoundingBox"><path d="${pathData}"></path></clipPath>`);return `<button type="button" class="puzzle-piece ${puzzleEdgeClasses(piece.edges??{})} ${piece.acquired?'is-acquired':'is-missing'}${selected?' is-selected':''} is-composite-source" data-puzzle-piece="${piece.piece_id}" ${piece.acquired_date?`data-puzzle-date="${piece.acquired_date}"`:'disabled'} style="--row:${piece.row};--column:${piece.column};--piece-x:${pieceX}%;--piece-y:${pieceY}%;background-image:url('${escapeHtml(compositeUrl)}');clip-path:url('#${clipId}')" aria-label="${piece.acquired?`已获得 ${piece.acquired_date??piece.piece_id}`:'未获得拼图'}" aria-pressed="${selected}"><svg class="puzzle-piece__seam" viewBox="0 0 1 1" preserveAspectRatio="none" aria-hidden="true"><path d="${pathData}" vector-effect="non-scaling-stroke"></path></svg></button>`;}).join("");return `<div class="puzzle-stage" style="--puzzle-display-ratio:1 / 1"><div class="puzzle-board puzzle-board--jigsaw" style="background-image:url('${escapeHtml(data.thumbnail_url)}')"><svg class="puzzle-clip-defs" aria-hidden="true"><defs>${clipDefs.join("")}</defs></svg>${pieces}</div>${selectionOverlay(data,viewState)}</div>`;}

function historyPiecesMarkup(data,viewState){const source=data.master_url??data.thumbnail_url??"";const clipDefs=[];const hasMissing=(data.pieces??[]).some(piece=>!piece.acquired);const pieces=(data.pieces??[]).map((piece,index)=>{const acquired=Boolean(piece.acquired);const selected=acquired&&piece.acquired_date===viewState.selectedDate;if(!acquired)return `<span data-history-piece="${piece.piece_id}" class="puzzle-piece is-missing" style="--row:${piece.row};--column:${piece.column}" aria-hidden="true"></span>`;const clipId=`history-puzzle-clip-${index}-${String(piece.piece_id).replace(/[^a-zA-Z0-9_-]/g,"")}`;const pieceX=(-3.793+Number(piece.column)*26.897).toFixed(3);const pieceY=(-3.793+Number(piece.row)*26.897).toFixed(3);const pathData=puzzleClipPath(piece.edges??{});clipDefs.push(`<clipPath id="${clipId}" clipPathUnits="objectBoundingBox"><path d="${pathData}"></path></clipPath>`);return `<span data-history-piece="${piece.piece_id}" class="puzzle-piece ${puzzleEdgeClasses(piece.edges??{})} is-acquired has-texture is-composite-source${selected?' is-selected':''}" style="--row:${piece.row};--column:${piece.column};--piece-x:${pieceX}%;--piece-y:${pieceY}%;background-image:url('${escapeHtml(source)}');clip-path:url('#${clipId}')" aria-hidden="true"><svg class="puzzle-piece__seam puzzle-piece__seam--history" viewBox="0 0 1 1" preserveAspectRatio="none"><path d="${pathData}" vector-effect="non-scaling-stroke"></path></svg></span>`;}).join("");return `<div class="puzzle-history-pieces${hasMissing?' has-missing':''}" style="--history-source:url('${escapeHtml(source)}')"><svg class="puzzle-clip-defs" aria-hidden="true"><defs>${clipDefs.join("")}</defs></svg>${pieces}</div>`;}

function historyBoard(data,viewState){const protectedImage=Number(data.acquired_count??0)<Number(data.total_count??25);const hotspots=(data.pieces??[]).filter(piece=>piece.acquired).map(piece=>`<button type="button" class="puzzle-history-hotspot${piece.acquired_date===viewState.selectedDate?' is-selected':''}" data-puzzle-piece="${piece.piece_id}" data-puzzle-date="${piece.acquired_date??''}" style="--row:${piece.row};--column:${piece.column}" aria-label="查看 ${piece.acquired_date??piece.piece_id}" aria-pressed="${piece.acquired_date===viewState.selectedDate}"></button>`).join("");return `<div class="puzzle-stage" style="--puzzle-display-ratio:1 / 1"><div class="puzzle-board puzzle-board--history${protectedImage?' is-protected':''}" style="background-image:url('${escapeHtml(data.master_url)}')">${historyPiecesMarkup(data,viewState)}<div class="puzzle-history-hotspots">${hotspots}</div>${calendarMarkup(data.year_month,data.calendar)}</div>${selectionOverlay(data,viewState)}</div>`;}

export function renderPuzzleRewards(data,viewState={}){
  const monthIndex=Number(data.year_month?.slice(5))-1;const title=data.year_month?`${data.year_month.slice(0,4)} · ${MONTHS[monthIndex]}`:"本月拼图";
  const common=`${summaryHeader(data)}${weekMarkup(data,viewState)}`;
  if(data.status==='unavailable')return `<section class="puzzle-page" data-puzzle-clear tabindex="-1">${common}<div class="puzzle-empty"><span>▦</span><h1>${title}</h1><h2>本月拼图尚未开放</h2><p>发布后，完成一轮练习即可正常领取。</p><button data-action="retry-puzzle">重新加载</button></div><div class="puzzle-day-summary-slot" aria-live="polite" aria-atomic="true">${selectedSummary(data,null)}</div></section>`;
  const history=data.display_mode==='history_grid';return `<section class="puzzle-page" data-puzzle-clear tabindex="-1">${common}<div class="puzzle-month-label"><strong>${escapeHtml(title)}</strong><small>${Number(data.acquired_count??0)}/${Number(data.total_count??25)}</small></div>${history?historyBoard(data,viewState):currentBoard(data,viewState)}<div class="puzzle-afterboard"><div class="puzzle-legend"><span><i class="legend-thin"></i>学习日</span><span><i class="legend-solid"></i>获得拼图</span></div></div><div class="puzzle-day-summary-slot" aria-live="polite" aria-atomic="true">${selectedSummary(data,viewState.selectedDate)}</div></section>`;
}
