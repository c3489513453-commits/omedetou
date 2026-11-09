const imageUrl = "/frontend/assets/learning/pastoral-study-background.png";
const septemberImageUrl = "/frontend/assets/rewards/puzzle-preview-2026-09.png";

function shiftMonth(yearMonth,offset) { const [year,month]=yearMonth.split("-").map(Number); return new Date(Date.UTC(year,month-1+offset,1)).toISOString().slice(0,7); }
function edge(row,column,side) { if((side==="top"&&row===0)||(side==="bottom"&&row===4)||(side==="left"&&column===0)||(side==="right"&&column===4))return "flat";return ((row+column)%2)?"tab":"blank"; }
function calendarFor(yearMonth,rewardDays,learningDays) { const days=new Date(Number(yearMonth.slice(0,4)),Number(yearMonth.slice(5,7)),0).getDate();return Array.from({length:days},(_,index)=>{const day=index+1,solid=rewardDays.includes(day),thin=learningDays.includes(day);return {date:`${yearMonth}-${String(day).padStart(2,"0")}`,day,mark:solid?"solid":thin?"thin":null,meaning_completed:solid?8+day%4:thin?18:0,connection_completed:solid?5+day%3:thin?12:0,piece_id:solid?`r${Math.floor(rewardDays.indexOf(day)/5)+1}c${rewardDays.indexOf(day)%5+1}`:null};}); }

export function createPuzzlePreviewData(month="current",today=new Date().toISOString().slice(0,10)) {
  const currentMonth=today.slice(0,7),september=shiftMonth(currentMonth,-1),august=shiftMonth(currentMonth,-2),july=shiftMonth(currentMonth,-3),yearMonth=month==="current"?currentMonth:month,history=yearMonth!==currentMonth;
  const states={
    [september]:{rewardDays:[2,4,7,9,12,15,18,21,24,27,30],learningDays:[1,3,5,6,8,10,11,13,14,16,17,19,20,22,23,25,26,28,29],imageUrl:septemberImageUrl},
    [august]:{rewardDays:[],learningDays:[1,3,5,7,9,12,14,16,18,21,23,25,27,29,31],imageUrl},
    [july]:{rewardDays:[2,6,10,14,18,22,26,30],learningDays:[1,3,5,7,9,11,13,15,17,19,21,23,25,27,29,31],imageUrl}
  };
  const previewState=states[yearMonth]??{rewardDays:[1,3,5,7,9],learningDays:[2,4,6,8],imageUrl};
  const {rewardDays,learningDays}=previewState;
  const calendar=calendarFor(yearMonth,rewardDays,learningDays);
  const pieces=Array.from({length:25},(_,index)=>{const row=Math.floor(index/5),column=index%5,acquired=index<rewardDays.length;return {piece_id:`r${row+1}c${column+1}`,row,column,image_url:previewState.imageUrl,edges:{top:edge(row,column,"top"),right:edge(row,column,"right"),bottom:edge(row,column,"bottom"),left:edge(row,column,"left")},acquired,acquired_date:acquired?calendar.find(item=>item.day===rewardDays[index])?.date:null};});
  return {status:"available",year_month:yearMonth,display_mode:history?"history_grid":"jigsaw",acquired_count:rewardDays.length,total_count:25,learning_days_total:rewardDays.length+learningDays.length,master_url:previewState.imageUrl,thumbnail_url:previewState.imageUrl,calendar,pieces,months:[currentMonth,september,august,july].map(value=>({year_month:value})),preview:true};
}
