const PRACTICE_LEVELS = new Set(["N1", "N2", "N3", "N4", "N5"]);
export function normalizeMeaning(value) { return typeof value === 'string' ? value.trim().replace(/\s+/gu,' ') : ''; }
export function grammarIdentity(value) { return String(value??'').normalize('NFKC').replace(/\s+/gu,'').replace(/^[~〜～]+/u,''); }
function identity(card) { const cardId=card.parent_id??card.id,usageIndex=Number.isInteger(card.usage_index)?card.usage_index:0;return {cardId,usageIndex,id:`${cardId}::${usageIndex}`}; }
const meaning=card=>card?.content?.usages?.[0]?.meaning;
function shuffled(values,random){const result=[...values];for(let i=result.length-1;i>0;i--){const j=Math.floor(random()*(i+1));[result[i],result[j]]=[result[j],result[i]];}return result;}
function expand(cards){return cards.flatMap(card=>!card.parent_id&&card.content?.usages?.length>1?card.content.usages.map((usage,index)=>({...card,id:`${card.id}__usage_${index+1}`,parent_id:card.id,usage_index:index,content:{...card.content,usages:[usage]}})):[card]);}

export function buildPracticeDeck(cards,level,{random=Math.random,allLevels=false,questionCards=null}={}){
 if(!allLevels&&!PRACTICE_LEVELS.has(level))throw new RangeError(`Unsupported practice level: ${level}`);
 const source=expand(Array.isArray(cards)?cards:[]);
 const selected=questionCards?expand(questionCards):allLevels?source:source.filter(card=>card.source?.level===level);
 const selectedIds=new Set(selected.map(card=>identity(card).id));
 const groups=new Map();
 for(const card of source){
  if(card.source?.learning_modes&&!card.source.learning_modes.includes('meaning'))continue;
  if(!allLevels&&!selectedIds.has(identity(card).id)&&!PRACTICE_LEVELS.has(card.source?.level))continue;
  const grammar=grammarIdentity(card.content?.grammar),book=(card.source?.book_title||card.source?.display||'').trim();
  const key=JSON.stringify([book,grammar||identity(card).id]);
  if(!groups.has(key))groups.set(key,{key,grammar,members:[],meanings:[],meaningKeys:[],selected:[]});
  const group=groups.get(key);group.members.push(card);
  if(selectedIds.has(identity(card).id))group.selected.push(card);
  const text=normalizeMeaning(meaning(card));if(text&&!group.meaningKeys.includes(text)){group.meaningKeys.push(text);group.meanings.push(meaning(card));}
 }
 const chosen=[...groups.values()].filter(group=>group.selected.length),others=[...groups.values()].filter(group=>!group.selected.length);
 const questions=[],skipped=[];
 for(const group of chosen){
  const card=group.selected[0],unit=identity(card);
  if(!group.grammar){skipped.push({id:unit.id,reason:'empty_grammar'});continue;}
  if(!group.meanings.length){skipped.push({id:unit.id,reason:'empty_meaning'});continue;}
  const seen=new Set([JSON.stringify([...group.meaningKeys].sort())]);
  const candidates=values=>values.filter(candidate=>{
   if(!candidate.grammar||candidate.grammar===group.grammar||!candidate.meanings.length||candidate.meaningKeys.some(text=>group.meaningKeys.includes(text)))return false;
   const key=JSON.stringify([...candidate.meaningKeys].sort());if(seen.has(key))return false;seen.add(key);return true;
  });
  const distractors=[...shuffled(candidates(chosen),random),...shuffled(candidates(others),random)].slice(0,3);
  if(distractors.length<3){skipped.push({id:unit.id,reason:'insufficient_unique_meanings'});continue;}
  const correctMeaning=group.meanings.join('；'),correctOptionId=`${unit.id}:correct`;
  const options=shuffled([{id:correctOptionId,text:correctMeaning},...distractors.map((candidate,index)=>({id:`${unit.id}:distractor:${index+1}`,text:candidate.meanings.join('；')}))],random);
  questions.push(Object.freeze({...unit,card,grammar:card.content.grammar,reading:card.content.reading??null,correctMeaning,correctOptionId,
   unitIds:Object.freeze([...new Set(group.members.map(member=>identity(member).id))]),usageCards:Object.freeze(group.members),options:Object.freeze(options.map(Object.freeze))}));
 }
 return Object.freeze({level,questions:Object.freeze(questions),skipped:Object.freeze(skipped.map(Object.freeze))});
}
