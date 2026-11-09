import test from "node:test";
import assert from "node:assert/strict";

import { renderAudioManagement } from "../../src/omedetou_admin/static/audio-ui.js";


test("audio management moves review actions to the whole card", () => {
  const html = renderAudioManagement({
    items: [
      { id: 1, card_id: "card_a", kind: "title", usage_index: null, source_text: "～ようが", adapted_text: "ようが", effective_text: "ようが", status: "pending", version_number: 1 },
      { id: 2, card_id: "card_a", kind: "example", usage_index: 0, source_text: "雨でも行く。", adapted_text: "雨でも行く。", effective_text: "雨でも行く。", status: "generated", version_number: 2 },
      { id: 3, card_id: "card_b", kind: "title", usage_index: null, source_text: "危険<script>", adapted_text: "危険<script>", effective_text: "危険<script>", status: "approved", version_number: 3 }
    ],
    total: 3
  }, {}, { engine: "AivisSpeech Engine", available: true, message: "语音引擎已连接" },
  { id: 20, status: "running", requested_count: 3, completed_count: 1, failed_count: 0, items: [{asset_id: 1, status: "generating", attempts: 2}] });

  assert.match(html, /音频管理/);
  assert.doesNotMatch(html, /data-action="generate"[^>]*data-asset-id="1"/);
  assert.match(html, /audio[^>]*\/api\/audio\/assets\/2\/preview/);
  assert.doesNotMatch(html, /data-action="approve"[^>]*data-asset-id/);
  assert.doesNotMatch(html, /data-action="publish"[^>]*data-asset-id/);
  assert.doesNotMatch(html, /data-action="reject"/);
  assert.match(html, /data-role="audio-override"[^>]*data-asset-id="1"/);
  assert.match(html, /data-action="regenerate-card"[^>]*data-card-id="card_a"/);
  assert.doesNotMatch(html, /data-action="generate"[^>]*data-asset-id="1"/);
  assert.match(html, /class="audio-job-drawer"/);
  assert.match(html, /任务 #20/);
  assert.match(html, /1 \/ 3/);
  assert.match(html, /尝试 2 次/);
  assert.match(html, /语音引擎已连接/);
  assert.doesNotMatch(html, /<script>/);
  assert.match(html, /危険&lt;script&gt;/);
});


test("audio management offers card-level voice regeneration, approval and publishing", () => {
  const voices = [
    { style_id: 1937616896, voice_name: "にせ / ノーマル", model_uuid: "model-nise" },
    { style_id: 1310138976, voice_name: "阿井田 茂 / ノーマル", model_uuid: "model-aida" }
  ];
  const generated = renderAudioManagement({
    items: [
      { id: 1, card_id: "card_a", kind: "title", usage_index: null, source_text: "文法", effective_text: "文法", status: "generated", version_number: 1, style_id: 1937616896 },
      { id: 2, card_id: "card_a", kind: "example", usage_index: 0, source_text: "例文。", effective_text: "例文。", status: "generated", version_number: 1, style_id: 1937616896 }
    ], total: 2
  }, {}, { available: true, message: "语音引擎已连接" }, null, voices);

  assert.match(generated, /data-role="card-voice"[^>]*data-card-id="card_a"/);
  assert.match(generated, /阿井田 茂 \/ ノーマル/);
  assert.match(generated, /data-action="regenerate-card"[^>]*data-card-id="card_a"/);
  assert.match(generated, />换声音重新生成本卡</);
  assert.match(generated, /data-action="approve-card"[^>]*data-card-id="card_a"/);
  assert.doesNotMatch(generated, /data-action="publish-card"/);

  const approved = renderAudioManagement({
    items: [
      { id: 1, card_id: "card_a", kind: "title", usage_index: null, source_text: "文法", effective_text: "文法", status: "approved", version_number: 2, style_id: 1937616896 },
      { id: 2, card_id: "card_a", kind: "example", usage_index: 0, source_text: "例文。", effective_text: "例文。", status: "approved", version_number: 2, style_id: 1937616896 }
    ], total: 2
  }, {}, { available: true }, null, voices);
  assert.match(approved, /data-action="publish-card"[^>]*data-card-id="card_a"/);
});


test("audio management uses status category cards and orders title before examples", () => {
  const html = renderAudioManagement({
    items: [
      { id: 2, card_id: "card_a", kind: "example", usage_index: 0, source_text: "例文。", effective_text: "例文。", status: "pending", version_number: 1 },
      { id: 1, card_id: "card_a", kind: "title", usage_index: null, source_text: "～文法", effective_text: "文法", status: "pending", version_number: 1 }
    ],
    total: 2,
    status_counts: { all: 12, pending: 5, generating: 2, failed: 1, generated: 2, approved: 1, published: 1 }
  });

  assert.match(html, /data-audio-status="pending"[^>]*>[^<]*待生成[\s\S]*?5/);
  assert.match(html, /data-audio-status="generating"[^>]*>[^<]*生成中[\s\S]*?2/);
  assert.match(html, /data-audio-status="failed"[^>]*>[^<]*生成失败[\s\S]*?1/);
  assert.ok(html.indexOf("语法标题") < html.indexOf("例句 1"));
  assert.match(html, /换声音重新生成本卡/);
  assert.match(html, />保存文本</);
  assert.doesNotMatch(html, /保存文本并重新生成/);
});


test("audio management removes id filters and keeps readable failures", () => {
  const html = renderAudioManagement({
    items: [{ id: 7, card_id: "card_x", kind: "title", usage_index: null, source_text: "例", adapted_text: "例", effective_text: "例", status: "failed", version_number: 2, error_summary: "引擎未启动" }],
    total: 1
  });

  assert.doesNotMatch(html, /data-role="audio-card-filter"/);
  assert.doesNotMatch(html, /data-role="audio-batch-filter"/);
  assert.doesNotMatch(html, /data-action="apply-audio-filters"/);
  assert.match(html, /引擎未启动/);
  assert.doesNotMatch(html, /data-action="generate"[^>]*data-asset-id="7"/);
});


test("generation controls are disabled while AivisSpeech is offline", () => {
  const html = renderAudioManagement({
    items: [{ id: 1, card_id: "card_a", kind: "title", usage_index: null, source_text: "～ようが", effective_text: "ようが", status: "pending", version_number: 1 }],
    total: 1,
    status_counts: { all: 1, pending: 1 }
  }, { status: "pending" }, { available: false, message: "AivisSpeech 未启动或无法连接" });

  assert.match(html, /data-action="generate-all-pending"[^>]*disabled/);
  assert.match(html, /data-action="generate-selected"[^>]*disabled/);
  assert.match(html, /data-action="regenerate-card"[^>]*disabled/);
});


test("pending cards can be selected or generated all at once", () => {
  const html = renderAudioManagement({
    items: [
      { id: 1, card_id: "card_a", kind: "title", usage_index: null, source_text: "文法", effective_text: "文法", status: "pending", version_number: 1 },
      { id: 2, card_id: "card_a", kind: "example", usage_index: 0, source_text: "例。", effective_text: "例。", status: "pending", version_number: 1 }
    ], total: 2, status_counts: { all: 2, pending: 2 }
  }, { status: "pending" }, { available: true }, null, [
    { style_id: 1937616896, voice_name: "にせ / Normal" },
    { style_id: 606865152, voice_name: "fumifumi / Normal" }
  ]);

  assert.match(html, /data-role="audio-search"/);
  assert.match(html, /data-role="audio-source"/);
  assert.match(html, /data-role="audio-level"/);
  assert.match(html, /data-role="batch-voice"/);
  assert.match(html, /fumifumi \/ Normal/);
  assert.match(html, /data-role="select-audio-card"[^>]*value="card_a"/);
  assert.match(html, /data-action="select-all-pending"/);
  assert.match(html, /data-action="generate-selected"/);
  assert.match(html, /data-action="generate-all-pending"/);
  assert.doesNotMatch(html, /已过期/);
});


test("audio filters match grammar source and level", () => {
  const html = renderAudioManagement({
    items: [
      { id: 1, card_id: "card_n2", grammar: "～わけではない", source: { document_type: "ordinary_pdf", display: "N2教材", level: "N2" }, kind: "title", usage_index: null, source_text: "文法", effective_text: "文法", status: "pending", version_number: 1 },
      { id: 2, card_id: "card_n1", grammar: "～ずにはおかない", source: { document_type: "xmind", display: "N1整理", level: "N1" }, kind: "title", usage_index: null, source_text: "別文法", effective_text: "別文法", status: "pending", version_number: 1 }
    ], total: 2, status_counts: { all: 2, pending: 2 }
  }, { status: "pending", q: "わけ", source: "ordinary_pdf", level: "N2" }, { available: true });

  assert.match(html, /card_n2/);
  assert.doesNotMatch(html, /card_n1/);
  assert.match(html, /N2教材/);
});


test("review, staged and published categories expose matching bulk actions", () => {
  const item = status => ({ id: 1, card_id: "card_a", kind: "title", usage_index: null, source_text: "文法", effective_text: "文法", status, version_number: 1 });
  const counts = { all: 1, generated: 1, approved: 1, published: 1 };
  const review = renderAudioManagement({ items: [item("generated")], status_counts: counts }, { status: "generated" }, { available: true });
  const staged = renderAudioManagement({ items: [item("approved")], status_counts: counts }, { status: "approved" }, { available: true });
  const published = renderAudioManagement({ items: [item("published")], status_counts: counts }, { status: "published" }, { available: true });

  assert.match(review, /data-action="stage-all-visible"[^>]*>批量放入待发布/);
  assert.match(review, /data-action="publish-all-visible"[^>]*>批量发布/);
  assert.match(review, /class="audio-batch-bar"/);
  assert.match(review, /data-role="select-audio-card"[^>]*value="card_a"/);
  assert.match(review, /data-action="delete-selected"[^>]*>批量删除/);
  assert.ok(review.indexOf('data-role="audio-level"') < review.indexOf('class="audio-batch-bar"'));
  assert.doesNotMatch(staged, /stage-all-visible/);
  assert.match(staged, /data-action="publish-all-visible"[^>]*>批量发布/);
  assert.match(published, /data-action="stage-all-visible"[^>]*>批量放入待发布/);
  assert.doesNotMatch(published, /publish-all-visible/);
});


test("default audio view also exposes pending batch generation", () => {
  const html = renderAudioManagement({
    items: [
      { id: 1, card_id: "card_pending", kind: "title", usage_index: null, source_text: "文法", effective_text: "文法", status: "pending", version_number: 1 },
      { id: 2, card_id: "card_done", kind: "title", usage_index: null, source_text: "済み", effective_text: "済み", status: "generated", version_number: 1 }
    ], total: 2, status_counts: { all: 2, pending: 1, generated: 1 }
  }, {}, { available: true });

  assert.match(html, /data-role="select-audio-card"[^>]*value="card_pending"/);
  assert.match(html, /data-role="select-audio-card"[^>]*value="card_done"/);
  assert.match(html, /data-action="generate-selected"/);
  assert.match(html, /data-action="generate-all-pending"/);
  assert.match(html, /class="audio-batch-bar"[\s\S]*全部 2 项/);
});
