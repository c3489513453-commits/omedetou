import test from "node:test";
import assert from "node:assert/strict";

import { renderGrammarCard, renderGrammarPreview } from "../components/grammar-card.js";
import { renderPracticeView } from '../meaning-practice-app.js';

const multiUsageCard = {
  id: "card_a82f06c01931",
  content: {
    grammar: "～にしても",
    reading: "～にしても",
    variants: ["～としても"],
    usages: [
      {
        meaning: "即使……也……",
        connection: "名词＋にしても",
        collocations: [],
        example: {
          ja: "忙しいにしても、電話ぐらいかけるべきだ。",
          reading: "いそがしいにしても、でんわぐらいかけるべきだ。",
          zh: "即使忙，也应该打个电话。",
          highlights: [
            { kind: "grammar", group: 0, start: 3, end: 7, surface: "にしても" }
          ]
        },
        notes: null
      },
      {
        meaning: "从某一立场来看。",
        connection: null,
        collocations: ["私にしても"],
        example: { ja: null, reading: null, zh: null, highlights: [] },
        notes: "资料未提供完整例句。"
      }
    ]
  },
  source: { display: "第三册12课重点语法" },
  review: { status: "ready", issues: [] }
};

test("renders_grammar_as_primary_heading", () => {
  const html = renderGrammarCard(multiUsageCard);

  assert.match(html, /<h1[^>]*data-role="grammar"[^>]*>～にしても<\/h1>/);
  assert.match(html, /data-role="grammar-reading"[^>]*>～にしても<\/p>/);
  assert.match(html, /data-role="grammar-audio"[^>]*aria-label="暂无可用语法音频"/);
  assert.match(html, /data-role="grammar-audio"[^>]*disabled/);
  assert.doesNotMatch(html, /data-role="grammar-audio"[^>]*data-audio-url=/);
  assert.match(html, /data-icon="volume"/);
  assert.match(html, /class="audio-wave audio-wave--near"/);
  assert.match(html, /class="audio-wave audio-wave--far"/);
  assert.match(html, /data-role="example-audio"[^>]*aria-label="暂无可用例句音频"/);
  assert.match(html, /data-role="example-audio"[^>]*disabled/);
  assert.doesNotMatch(html, /data-role="example-audio"[^>]*data-audio-url=/);
  assert.doesNotMatch(html, /data-role="example-reading"/);
  assert.doesNotMatch(html, /いそがしいにしても、でんわぐらいかけるべきだ。/);
  assert.match(html, /忙しい<mark class="example-grammar-highlight" data-highlight-group="0">にしても<\/mark>/);
  assert.match(html, /data-role="variant"[^>]*>～としても/);
});

test("renders_discontinuous_and_repeated_backend_highlights_by_utf16_offsets", () => {
  const card = structuredClone(multiUsageCard);
  card.content.usages[0].example = {
    ja: "😀𠮷これしか方法がない。しかない。",
    zh: null,
    highlights: [
      { kind: "grammar", group: 0, start: 6, end: 8, surface: "しか" },
      { kind: "grammar", group: 0, start: 11, end: 13, surface: "ない" },
      { kind: "grammar", group: 1, start: 14, end: 16, surface: "しか" },
      { kind: "grammar", group: 1, start: 16, end: 18, surface: "ない" }
    ]
  };

  const html = renderGrammarCard(card);

  assert.match(html, /😀𠮷これ<mark[^>]*data-highlight-group="0">しか<\/mark>方法が<mark[^>]*data-highlight-group="0">ない<\/mark>。<mark[^>]*data-highlight-group="1">しか<\/mark><mark[^>]*data-highlight-group="1">ない<\/mark>。/);
});

test("falls_back_to_plain_example_when_backend_surface_does_not_match", () => {
  const card = structuredClone(multiUsageCard);
  card.content.usages[0].example.highlights = [
    { kind: "grammar", group: 0, start: 0, end: 2, surface: "错误" }
  ];

  const html = renderGrammarCard(card);

  assert.match(html, /data-role="example-ja">忙しいにしても、電話ぐらいかけるべきだ。<button/);
  assert.doesNotMatch(html, /example-grammar-highlight/);
});

test("does_not_guess_a_highlight_when_backend_ranges_are_empty", () => {
  const card = structuredClone(multiUsageCard);
  card.content.usages[0].example.highlights = [];

  const html = renderGrammarCard(card);

  assert.doesNotMatch(html, /example-grammar-highlight/);
});

test("renders_all_usages_in_one_article", () => {
  const html = renderGrammarCard(multiUsageCard);

  assert.equal((html.match(/data-role="usage"/g) ?? []).length, 2);
  assert.equal((html.match(/data-role="grammar-card"/g) ?? []).length, 1);
  assert.match(html, /用法 01/);
  assert.match(html, /用法 02/);
});

test("omits_empty_optional_sections", () => {
  const sparseCard = structuredClone(multiUsageCard);
  sparseCard.content.variants = [];
  sparseCard.content.usages = [
    {
      meaning: "正是……。",
      connection: null,
      collocations: [],
      example: { ja: "努力の結果だ。", zh: "这是努力的结果。" },
      notes: null
    }
  ];

  const html = renderGrammarCard(sparseCard);

  assert.doesNotMatch(html, /data-role="variants"/);
  assert.doesNotMatch(html, /data-role="connection"/);
  assert.doesNotMatch(html, /data-role="collocations"/);
  assert.doesNotMatch(html, /data-role="notes"/);
});

test("omits_the_audio_control_when_title_reading_is_missing", () => {
  const card = structuredClone(multiUsageCard);
  card.content.reading = null;

  const html = renderGrammarCard(card);

  assert.doesNotMatch(html, /data-role="grammar-reading-row"/);
  assert.doesNotMatch(html, /data-role="grammar-audio"/);
});

test("omits_example_wrapper_when_both_values_are_missing", () => {
  const html = renderGrammarCard(multiUsageCard);
  const secondUsage = html.split('data-role="usage"')[2];

  assert.doesNotMatch(secondUsage, /data-role="study-panel"/);
});

test("keeps_review_metadata_out_of_the_learning_ui", () => {
  const reviewCard = structuredClone(multiUsageCard);
  reviewCard.review = {
    status: "needs_review",
    issues: ["接续部分存在无法确认的字符"]
  };

  const html = renderGrammarCard(reviewCard);
  assert.doesNotMatch(html, /data-role="review-notice"/);
  assert.doesNotMatch(html, /接续部分存在无法确认的字符/);
});

test("keeps_connection_slashes_inline_and_only_breaks_on_newline_markers", () => {
  const slashCard = structuredClone(multiUsageCard);
  slashCard.content.grammar = "～ないではおかない／～ずにはおかない";
  slashCard.content.usages[0].connection = "动词ない形＋ではおかない／动词ず形＋にはおかない\\n普通形＋ことから\n名词＋にしても";

  const html = renderGrammarCard(slashCard);

  assert.match(html, /data-role="grammar"[^>]*>～ないではおかない／～ずにはおかない<\/h1>/);
  assert.doesNotMatch(html.match(/data-role="grammar"[^>]*>[\s\S]*?<\/h1>/)?.[0], /<br/);
  assert.doesNotMatch(html, /动词ない形＋ではおかない<br[^>]*>／动词ず形＋にはおかない/);
  assert.match(html, /动词ず形＋にはおかない<br>普通形＋ことから<br>名词＋にしても/);
});

test("gives_arbitrarily_long_grammar_a_width_based_single_line_size", () => {
  const longCard = structuredClone(multiUsageCard);
  longCard.content.grammar = "あ".repeat(40);

  const html = renderGrammarCard(longCard);

  assert.match(html, /class="grammar-title grammar-title--long"/);
  assert.match(html, /--grammar-title-fit:0\.45rem/);
  assert.match(html, /--grammar-title-fit-narrow:0\.35rem/);
});

test("shrinks_visually_wide_ten_character_grammar_before_it_is_clipped", () => {
  const wideCard = structuredClone(multiUsageCard);
  wideCard.content.grammar = "～(よ)うではないか";

  const html = renderGrammarCard(wideCard);

  assert.match(html, /class="grammar-title grammar-title--long"/);
  assert.match(html, /--grammar-title-fit:1\.8rem/);
  assert.match(html, /--grammar-title-fit-narrow:1\.4rem/);
});

test("fits_the_real_eight_character_card_title_without_a_threshold_gap", () => {
  const card = structuredClone(multiUsageCard);
  card.content.grammar = "～う・ようと思う";

  const html = renderGrammarCard(card);

  assert.match(html, /class="grammar-title grammar-title--long"/);
  assert.match(html, /--grammar-title-fit:2\.25rem/);
  assert.match(html, /--grammar-title-fit-narrow:1\.75rem/);
});

test("renders_meaning_without_a_visible_field_label", () => {
  const html = renderGrammarCard(multiUsageCard);
  const meaning = html.match(/<div class="meaning"[\s\S]*?<\/div>/)?.[0];

  assert.doesNotMatch(meaning, />意味</);
  assert.match(meaning, /即使……也……/);
});

test("renders_multi_usage_numbers_without_label_copy", () => {
  const html = renderGrammarCard(multiUsageCard);

  assert.match(html, /class="usage__number"[^>]*>01</);
  assert.match(html, /class="usage__number"[^>]*>02</);
  assert.match(html, /class="usage__heading"[\s\S]*?usage__number[\s\S]*?meaning__text/);
  assert.doesNotMatch(html, />用法 01</);
});

test("omits_the_grammar_kicker", () => {
  assert.doesNotMatch(renderGrammarCard(multiUsageCard), />GRAMMAR</);
});

test("does not substitute the textbook or material name for exam evidence", () => {
  const html = renderGrammarCard(multiUsageCard);

  assert.doesNotMatch(html, /data-role="source"/);
  assert.doesNotMatch(html, /data-role="grammar-source"/);
  assert.doesNotMatch(html, /教材：|来源：|第三册12课重点语法<\//);
});

test("merges_notes_into_swipeable_example_panel", () => {
  const card = structuredClone(multiUsageCard);
  card.content.usages = [card.content.usages[0]];
  card.content.usages[0].notes = "注意内容。";
  const html = renderGrammarCard(card);

  assert.match(html, /data-role="study-panel"/);
  assert.match(html, /data-panel-kind="notes"/);
  assert.match(html, />注意</);
  assert.equal((html.match(/data-role="panel-dot"/g) ?? []).length, 2);
  assert.doesNotMatch(html, /notes--quote|<aside/);
});

test("renders_backend_note_newlines_as_line_breaks", () => {
  const card = structuredClone(multiUsageCard);
  card.content.usages = [card.content.usages[0]];
  card.content.usages[0].notes = "第一条\\n第二条\n第三条";

  const html = renderGrammarCard(card);

  assert.match(html, /第一条<br>第二条<br>第三条/);
});

test("removes_card_corner_decorations", () => {
  const html = renderGrammarCard(multiUsageCard);

  assert.doesNotMatch(html, /grammar-card__marker/);
});

test('full details always show reading while the preview respects hidden reading', () => {
  const card = structuredClone(multiUsageCard);
  card.audio = { title: { url: '/title.mp3' } };
  const before = structuredClone(card);
  const html = renderGrammarCard(card, { show_reading: false, sound_enabled: true, volume: 70 });
  assert.match(html, /data-role="grammar-reading"/);
  assert.doesNotMatch(renderGrammarPreview(card,{show_reading:false}),/data-role="grammar-reading"/);
  assert.match(html, /data-role="grammar-audio"[^>]*data-audio-url="\/title.mp3"/);
  assert.deepEqual(card, before);
  assert.match(renderGrammarCard(card, { show_reading: true }), /data-role="grammar-reading"/);
});

for (const preferences of [{ sound_enabled: false, volume: 70 }, { sound_enabled: true, volume: 0 }]) {
  test(`audio controls explain disabled sound for ${JSON.stringify(preferences)}`, () => {
    const card = structuredClone(multiUsageCard);
    card.audio = { title: { url: '/title.mp3' } };
    card.content.usages[0].example.audio = { url: '/example.mp3' };
    const html = renderGrammarCard(card, preferences);
    for (const role of ['grammar-audio', 'example-audio']) {
      const button = html.match(new RegExp(`data-role="${role}"[^>]*>`))[0];
      assert.match(button, /disabled/);
      assert.match(button, /aria-label="[^"]*(声音已关闭|音量为零)/);
    }
  });
}

test('embedded meaning questions and detail cards receive reading preferences without changing practice data', () => {
  const question = { id: 'q', grammar: '～にしても', reading: 'にしても', card: multiUsageCard };
  const session = { questions: [question], currentIndex: 0, completedQuestionIds: [], currentOptions: [] };
  const before = structuredClone(session);
  for (const kind of ['question', 'review', 'history-review']) {
    const html = renderPracticeView({ kind, session, question }, { embedded: true, preferences: { show_reading: false } });
    if(kind==='question')assert.doesNotMatch(html, /class="practice-reading"|data-role="grammar-reading"/);
    else assert.match(html,/data-role="grammar-reading"/);
    assert.match(html, /～にしても/);
  }
  assert.deepEqual(session, before);
});

test('details place a parent-grammar favorite beside the title and show level/exam evidence safely',()=>{
 const card=structuredClone(multiUsageCard);card.parent_id=card.id;card.id+='__usage_2';
 card.source={book_title:'考试教材',display:'第三课',level:'N1',exam_frequency:{count:4,sources:['N5-2017.7真题','<出处>']}};
 const html=renderGrammarCard(card,{show_reading:false},{favorite:{selected:true}});
 assert.match(html,/data-role="grammar-favorite"/);assert.match(html,/data-favorite-card="card_a82f06c01931"/);
 assert.match(html,/aria-pressed="true"/);assert.match(html,/N1/);assert.match(html,/考过 4 次/);
 assert.match(html,/N5-2017.7真题/);assert.match(html,/&lt;出处&gt;/);
 assert.doesNotMatch(html,/教材：|来源：|考试教材<\//);
 assert.match(html,/class="grammar-reading-meta-row"[\s\S]*data-role="grammar-reading"[\s\S]*data-role="grammar-source"/);
 assert.ok(html.indexOf('data-role="grammar-favorite"')<html.indexOf('data-role="grammar-reading-row"'));
 assert.ok(html.indexOf('data-role="grammar-source"')<html.indexOf('grammar-card__content'));
 const privateCard={...card,source:{book_title:'private:do-not-show',level:null}};
 assert.doesNotMatch(renderGrammarCard(privateCard),/private:do-not-show<\/p>|未提供|未标注等级/);
});
