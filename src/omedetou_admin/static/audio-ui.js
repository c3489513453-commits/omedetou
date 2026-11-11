const escapeHtml = value => String(value ?? '').replace(/[&<>"']/g, character => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[character]));
const labels = {pending:'待生成',queued:'已排队',generating:'生成中',generated:'待试听',approved:'试听已确认',published:'文件已就绪',failed:'失败'};

function assetRow(asset) {
  const canPreview = ['generated','approved','published'].includes(asset.status);
  const canOverride = ['pending','failed','generated','approved'].includes(asset.status);
  return `<article class="audio-asset" data-audio-asset="${asset.id}"><div><span class="status status-${asset.status}">${labels[asset.status] || escapeHtml(asset.status)}</span><strong>${asset.kind === 'title' ? '语法标题' : `例句 ${Number(asset.usage_index)+1}`}</strong><p lang="ja">${escapeHtml(asset.source_text)}</p>${canOverride ? `<label class="audio-override">合成文本<input data-role="audio-override" data-asset-id="${asset.id}" data-version="${asset.version_number}" value="${escapeHtml(asset.effective_text)}"><button data-action="save-override" data-asset-id="${asset.id}">保存文本</button></label>` : `<small>合成文本：${escapeHtml(asset.effective_text)}</small>`}${asset.error_summary ? `<p class="job-error">${escapeHtml(asset.error_summary)}</p>` : ''}</div><div class="audio-actions">${canPreview ? `<audio controls preload="none" src="/api/audio/assets/${asset.id}/preview"></audio>` : ''}</div></article>`;
}

function jobPanel(job) {
  if (!job) return '';
  const active = ['queued','running'].includes(job.status);
  return `<aside class="audio-job-drawer"><header><h2>生成任务 #${job.id}</h2><button type="button" data-action="hide-job" aria-label="收起生成任务面板">收起</button></header><p>${job.completed_count} / ${job.requested_count} 完成，${job.failed_count} 失败</p>${(job.items||[]).map(item=>`<small>资产 ${item.asset_id}：${escapeHtml(item.status)}，尝试 ${item.attempts} 次${item.error_summary?` · ${escapeHtml(item.error_summary)}`:''}</small>`).join('')}${active?`<button data-action="cancel-job" data-job-id="${job.id}">取消任务</button>`:''}${job.failed_count?`<button data-action="retry-job" data-job-id="${job.id}">重试失败项</button>`:''}</aside>`;
}

const categories = [
  ['all','全部'],['pending','待生成'],['generating','生成中'],['failed','生成失败'],
  ['generated','待试听'],['approved','试听已确认'],['published','文件已就绪']
];

function cardControls(cardId, items, voices, offline) {
  const currentStyle = Number(items.find(item=>item.style_id)?.style_id || 1937616896);
  const availableVoices = voices.length ? voices : [{style_id:currentStyle,voice_name:items.find(item=>item.voice_name)?.voice_name || 'にせ / Normal'}];
  const options = availableVoices.map(voice=>`<option value="${voice.style_id}" ${Number(voice.style_id)===currentStyle?'selected':''}>${escapeHtml(voice.voice_name)}</option>`).join('');
  const canApprove = items.length > 0 && items.every(item=>item.status==='generated');
  const canPublish = items.length > 0 && items.every(item=>item.status==='approved');
  return `<div class="audio-card-controls"><label>声音<select data-role="card-voice" data-card-id="${escapeHtml(cardId)}">${options}</select></label><button data-action="regenerate-card" data-card-id="${escapeHtml(cardId)}" ${offline?'disabled title="请先启动 AivisSpeech"':''}>换声音重新生成本卡</button>${canApprove?`<button data-action="approve-card" data-card-id="${escapeHtml(cardId)}">整卡通过</button>`:''}${canPublish?`<button data-action="publish-card" data-card-id="${escapeHtml(cardId)}">音频设为就绪</button>`:''}</div>`;
}

export function renderAudioManagement(data, filters = {}, health = null, job = null, voices = []) {
  const query = String(filters.q || '').trim().toLowerCase();
  const source = filters.source || '';
  const level = filters.level || '';
  const visibleItems = (data.items || []).filter(item => {
    if(data.grouped)return true;
    const metadata = item.source || {};
    const searchable = [item.grammar, metadata.display, metadata.document_type, metadata.level, item.source_text].filter(Boolean).join(' ').toLowerCase();
    return (!query || searchable.includes(query))
      && (!source || metadata.document_type === source)
      && (!level || (level === 'none' ? !metadata.level : metadata.level === level));
  });
  const groups = new Map();
  for (const item of visibleItems) { if (!groups.has(item.card_id)) groups.set(item.card_id, []); groups.get(item.card_id).push(item); }
  const selected = filters.status || 'all';
  const offline = health?.available === false;
  const pendingCardIds = new Set(visibleItems.filter(item => item.status === 'pending').map(item => item.card_id));
  const visibleCardIds = new Set(visibleItems.map(item => item.card_id));
  const batchMode = selected === 'pending' || (selected === 'all' && pendingCardIds.size > 0);
  const categoryMarkup = categories.map(([value,label])=>`<button class="audio-category${selected===value?' is-active':''}" data-audio-status="${value}">${label} <strong>${data.status_counts?.[value]||0}</strong></button>`).join('');
  const voiceOptions = (voices.length ? voices : [{style_id:1937616896,voice_name:'にせ / Normal'}]).map(voice=>`<option value="${voice.style_id}">${escapeHtml(voice.voice_name)}</option>`).join('');
  const generationControls = batchMode ? `<label>声音<select data-role="batch-voice">${voiceOptions}</select></label><button data-action="generate-selected" ${offline?'disabled title="请先启动 AivisSpeech"':''}>生成选中卡片</button><button class="primary" data-action="generate-all-pending" ${offline?'disabled title="请先启动 AivisSpeech"':''}>生成本页待生成</button>` : '';
  const workflowControls = selected === 'generated'
    ? '<button data-action="stage-all-visible">批量放入待发布</button><button class="primary" data-action="publish-all-visible">批量发布</button>'
    : selected === 'approved'
      ? '<button class="primary" data-action="publish-all-visible">批量发布</button>'
      : selected === 'published'
        ? '<button data-action="stage-all-visible">批量放入待发布</button>' : '';
  const toolbar = `<section class="audio-toolbar audio-filter-bar"><input type="search" data-role="audio-search" value="${escapeHtml(filters.q || '')}" placeholder="搜索语法、来源或文本"><select data-role="audio-source"><option value="">全部来源</option>${[['ordinary_pdf','普通 PDF'],['scanned_pdf','扫描 PDF'],['xmind','XMind']].map(([value,label])=>`<option value="${value}" ${source===value?'selected':''}>${label}</option>`).join('')}</select><select data-role="audio-level"><option value="">全部等级</option>${['N1','N2','N3','N4','N5'].map(value=>`<option value="${value}" ${level===value?'selected':''}>${value}</option>`).join('')}<option value="none" ${level==='none'?'selected':''}>未标等级</option></select></section>`;
  const selectedLabel = categories.find(([value])=>value===selected)?.[1] || '全部';
  const actionBar = visibleCardIds.size ? `<section class="audio-batch-bar"><strong>${selectedLabel} ${visibleCardIds.size} 项</strong><div><label class="audio-select-all"><input type="checkbox" data-action="select-all-pending"> 本页全选</label>${generationControls}${workflowControls}<button class="danger" data-action="delete-selected">批量删除</button></div></section>` : '';
  return `<header><p class="eyebrow">本地预制音频</p><h1>音频管理</h1><p>按语法合并管理标题与例句音频；学习端开放类型在教材管理中设置。</p><p class="engine-health ${health?.available?'is-ok':'is-error'}">${escapeHtml(health?.message||'正在检查语音引擎…')}</p></header><nav class="audio-categories" aria-label="音频状态分类">${categoryMarkup}</nav>${toolbar}${actionBar}<section class="audio-card-list">${[...groups].map(([cardId,items])=>{const ordered=[...items].sort((a,b)=>(a.kind==='title'?-1:b.kind==='title'?1:Number(a.usage_index)-Number(b.usage_index)));const first=ordered[0]||{};const metadata=first.source||{};const checkbox=`<label class="audio-card-select"><input type="checkbox" data-role="select-audio-card" value="${escapeHtml(cardId)}"> 选择</label>`;return `<section class="audio-card" data-card-id="${escapeHtml(cardId)}"><header class="audio-card-header"><div class="audio-card-title">${checkbox}<div><h2>${escapeHtml(first.grammar || cardId)}</h2><small>${escapeHtml(metadata.display || '')}${metadata.level?` · ${escapeHtml(metadata.level)}`:''}</small></div></div>${cardControls(cardId,ordered,voices,offline)}</header>${`<details class="audio-card-assets"><summary>试听与合成文本 · ${ordered.length} 条音频</summary>${ordered.map(assetRow).join('')}</details>`}</section>`}).join('') || '<div class="empty">没有符合当前筛选条件的音频卡片</div>'}</section><nav class="record-pagination" aria-label="音频分页"><button data-audio-page="${(Number(data.page)||1)-1}" ${(Number(data.page)||1)<=1?'disabled':''}>上一页</button><span>共 ${Number(data.card_total) || visibleCardIds.size} 条语法 · 第 ${Number(data.page)||1}/${Number(data.pages)||1} 页</span><button data-audio-page="${(Number(data.page)||1)+1}" ${(Number(data.page)||1)>=(Number(data.pages)||1)?'disabled':''}>下一页</button></nav>${jobPanel(job)}<p id="audio-message" role="status"></p>`;
}
