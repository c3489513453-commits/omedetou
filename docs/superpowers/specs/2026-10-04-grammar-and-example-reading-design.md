# Grammar and Example Reading Design

## Purpose

Add user-visible standard readings to every newly generated grammar card. The reading data covers both the shared grammar title and every Japanese example sentence. It is display text, not TTS phoneme input, and must preserve the visible structure of the source text.

This work starts from `feat/local-admin-backend` commit `f333801` because that branch contains the current source-processing pipeline, SQLite draft/version workflow, review interface, publishing boundary, and learning API.

## Final JSON Contract

The final card contract becomes Grammar Card Schema 1.1. Schema 1.0 remains unchanged and available for identifying legacy documents.

Each 1.1 card requires `content.reading`:

```json
{
  "content": {
    "grammar": "～甲斐があって",
    "reading": "～かいがあって"
  }
}
```

Each usage keeps the existing example object and adds `example.reading`:

```json
{
  "example": {
    "ja": "努力した甲斐があって、合格できた。",
    "reading": "どりょくしたかいがあって、ごうかくできた。",
    "zh": "努力有了回报，成功考上了。"
  }
}
```

The rules are:

- `content.reading` is a required non-empty string in Schema 1.1.
- When `example.ja` is a non-empty string, `example.reading` is a required non-empty string.
- When `example.ja` is `null`, `example.reading` must also be `null`.
- `example.zh` is never given a reading.
- Schema 1.0 does not gain these fields and therefore keeps its original contract.
- Newly finalized documents declare `schema_version: "1.1"` and validate only against the 1.1 schema.

## Reading Generation

A focused module, `src/omedetou_cards/reading.py`, owns reading generation and confidence checks. Dify continues to identify and clean grammar titles and examples but does not generate reading fields.

The module exposes a result containing the display reading and zero or more review issues. A card-level enrichment operation applies it to `content.grammar` and every `usages[*].example.ja` after Dify final content is known and before final Schema validation or SQLite import.

### Fast path without kanji

Text without kanji does not invoke Sudachi:

- ordinary hiragana, katakana, punctuation, and grammar symbols are copied exactly;
- grammar-title optional sounds are expanded deterministically, so `～（よ）うが／～（よ）うと` becomes `～ようが／～ようと`;
- an example sentence without kanji is copied unchanged;
- the required reading field is still written, keeping all Schema 1.1 cards structurally consistent.

The title and every example are checked independently. A kana-only title does not bypass conversion for an example sentence that contains kanji.

### Kanji conversion

Text containing kanji is tokenized locally with SudachiPy and `sudachidict_core`:

- readings produced for kanji-containing material are converted from Sudachi katakana to hiragana;
- hiragana already present in the source remains hiragana;
- katakana already present in the source remains katakana;
- punctuation, spaces, `～`, `＋`, `+`, `／`, and other structural characters remain in their original order;
- multiple grammar forms remain separate and aligned; the generator does not merge or drop alternatives;
- title numbering and unrelated cleanup remain the responsibility of the existing upstream title-cleaning flow.

If preserving source katakana within a mixed token cannot be aligned confidently with the dictionary reading, the candidate is retained for inspection and a blocking review issue is emitted instead of silently rewriting it.

## Confidence and Review Policy

Reading generation is conservative. It emits categorized blocking issues for at least:

- empty or missing generated readings;
- an out-of-vocabulary Sudachi token involving kanji;
- kanji remaining in the generated reading;
- suspicious OCR characters or non-Japanese text inside Japanese fields;
- configured ambiguous or classical expressions that cannot be accepted from dictionary output alone;
- a structural mismatch such as lost or reordered grammar separators;
- a missing example reading when `example.ja` exists;
- a legacy 1.0 card that lacks the new fields.

The generated value is a candidate, not proof of correctness. Issues are stored through the existing review-issue mechanism. An administrator can edit the candidate, save it as a new SQLite draft version, and explicitly complete review. Publishing still performs Schema 1.1 validation and refuses any unresolved blocking issue.

## Pipeline Integration

All three source types use the same boundary:

```text
ordinary PDF ─┐
scanned PDF  ─┼→ Extraction Envelope 1.1 → Dify candidate
XMind        ─┘                              ↓
                       deterministic finalization and reading enrichment
                                                   ↓
                                Schema 1.1 validation / candidate split
                                                   ↓
                                      SQLite import and human review
```

The scanned path does not depend on OCR furigana. Page images remain evidence for manual review only. The reading module receives the same final title/example strings regardless of source type.

Finalization continues to preserve incomplete cards as review candidates. Reading failures therefore do not discard an otherwise useful card; they add blocking issues and keep the card out of the publishable result until reviewed.

## Legacy Compatibility

The schema loader selects the schema by the document's declared version. Strict 1.0 import remains valid as historical input, but a 1.0 card cannot be published through the new learning boundary without first becoming a 1.1 draft with complete readings.

Candidate import converts missing title and example readings into explicit blocking issues. It does not invent a `ready` state and does not treat a legacy file as a new-format final document. Existing database rows do not require a complex migration; operators can back up and delete an import batch, rerun the source through the upgraded pipeline, and import the new 1.1 output.

Generated artifacts, databases, source documents, model data, credentials, and PSD files remain ignored and are not committed.

## Admin and Learning API

The detail page displays:

- the title reading directly below the grammar title;
- an editable title-reading input alongside the shared grammar fields;
- an editable example-reading textarea directly below each Japanese example;
- both readings in the complete-field audit panel.

The recommended learner presentation is two lines: original Japanese first, then a smaller and visually quieter reading line. This remains readable for grammar symbols and alternatives and does not require brittle per-character ruby alignment. Audio controls and TTS cleanup are outside this branch.

Saving either reading writes the complete draft payload and creates the existing `CardVersion` history entry. The learning API returns the published Schema 1.1 payload unchanged, including title and example readings.

## Verification

Tests cover:

- kanji-to-hiragana conversion;
- unchanged hiragana and unchanged source katakana;
- preservation of `～`, `＋`, `+`, `／`, punctuation, and ordering;
- optional-sound expansion and multiple aligned grammar forms;
- the no-kanji fast path not invoking Sudachi;
- independent title and example routing;
- ambiguity, classical forms, OCR errors, out-of-vocabulary tokens, and residual kanji producing blocking review issues;
- all three source paths producing both kinds of reading;
- valid and invalid Schema 1.1 examples and unchanged Schema 1.0 behavior;
- legacy 1.0 candidate import being blocked from publication;
- admin display, editing, draft save, version history, and publish blocking;
- learning API responses containing both reading locations;
- the full Python suite, browser-interface tests, formatting checks, and dependency declarations.

## Out of Scope

- audio generation, playback, caching, or voice selection;
- TTS-specific symbol removal or pronunciation rewriting;
- recovering furigana structure from scanned PDFs;
- bulk in-place migration of the current runtime SQLite database;
- modifying original PDFs, XMind files, old Dify outputs, generated results, models, secrets, or user PSD files.
