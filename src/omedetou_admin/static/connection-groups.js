export function buildConnectionGroups(candidates, exercises, jobs, {q='',source='',level=''}={}) {
  const groups={candidates:[],generating:[],failed:[],review:[],publish:[],published:[]};
  const latestJobs=new Map(),units=new Map();
  for(const job of jobs)if(!latestJobs.has(job.candidate_id)||Number(job.id)>Number(latestJobs.get(job.candidate_id).id))latestJobs.set(job.candidate_id,job);
  for(const candidate of candidates){
    const key=candidate.card_id!==undefined?`${candidate.card_id}:${candidate.usage_index??0}`:`id:${candidate.id}`;
    if(!units.has(key)||Number(candidate.id)>Number(units.get(key).id))units.set(key,candidate);
  }
  for(const candidate of units.values()){
    if(['skipped','stale','archived'].includes(candidate.status))continue;
    const meta=candidate.source||{},query=q.trim().toLocaleLowerCase();
    const text=[candidate.grammar,candidate.connection,candidate.example_ja,meta.display].filter(Boolean).join(' ').toLocaleLowerCase();
    if(query&&!text.includes(query)||source&&meta.document_type!==source||level&&(level==='none'?!!meta.level:meta.level!==level))continue;
    const exercise=exercises.find(item=>candidate.exercise_id!==undefined?item.id===candidate.exercise_id:item.payload?.source?.source_usage_key===candidate.source_usage_key&&candidate.source_usage_key!==undefined||item.payload?.source?.card_id===candidate.card_id&&candidate.card_id!==undefined&&(item.payload?.source?.usage_index??0)===(candidate.usage_index??0));
    const job=latestJobs.get(candidate.id);
    if(job&&['queued','generating'].includes(job.status)){groups.generating.push(job);continue;}
    if(candidate.status==='generation_failed'&&job?.status==='generation_failed'){groups.failed.push(job);continue;}
    const bucket={needs_review:'review',approved:'publish',published:'published'}[exercise?.status];
    if(bucket){groups[bucket].push(exercise);continue;}
    groups.candidates.push(candidate);
  }
  return groups;
}
