import test from "node:test";
import assert from "node:assert/strict";

import { createAudioPlayer } from "../lib/audio-player.js";
import { normalizeCard } from "../lib/card-model.js";
import { renderGrammarCard } from "../components/grammar-card.js";


class FakeAudio {
  constructor(url, playResult = Promise.resolve()) {
    this.url = url;
    this.playResult = playResult;
    this.paused = true;
    this.currentTime = 0;
    this.listeners = new Map();
  }
  addEventListener(name, handler) { this.listeners.set(name, handler); }
  play() { this.paused = false; return this.playResult; }
  pause() { this.paused = true; }
  emit(name) { this.listeners.get(name)?.(); }
}

const prefs = overrides => ({ sound_enabled: true, volume: 70, autoplay_title_audio: false, autoplay_example_audio: false, ...overrides });
const clips = [{ kind: 'title', key: 'title', url: '/title.mp3' }, { kind: 'example', key: 'example', url: '/example.mp3' }];

test('completion chime obeys master sound and volume and replaces previous audio', async () => {
  const audios=[];
  const player=createAudioPlayer({createAudio:url=>{const audio=new FakeAudio(url);audios.push(audio);return audio;}});
  await player.toggle('title','/title.mp3',prefs());
  await player.completion(prefs({volume:35}));
  assert.equal(audios[0].paused,true);
  assert.match(audios[1].url,/answer-correct\.wav$/);
  assert.equal(audios[1].volume,.35);
  assert.equal(player.state().key,'practice:complete');
  await player.completion(prefs({sound_enabled:false}));
  await player.completion(prefs({volume:0}));
  assert.equal(audios.length,2);
});

test('answer feedback plays distinct local sounds and obeys mute and volume', async () => {
  const audios=[];
  const player=createAudioPlayer({createAudio:url=>{const audio=new FakeAudio(url);audios.push(audio);return audio;}});
  await player.feedback(true,prefs());
  await player.feedback(false,prefs({volume:30}));
  assert.match(audios[0].url,/answer-correct\.wav$/);
  assert.match(audios[1].url,/answer-wrong\.wav$/);
  assert.equal(audios[0].paused,true); assert.equal(audios[1].volume,.3);
  await player.feedback(true,prefs({sound_enabled:false}));
  await player.feedback(false,prefs({volume:0}));
  assert.equal(audios.length,2);
});

test('missing audio volume cannot assign NaN to the browser media element', async () => {
  let played = false;
  const audio = new FakeAudio('/title.mp3');
  Object.defineProperty(audio, 'volume', { set(value) { assert.ok(Number.isFinite(value)); } });
  audio.play = () => { played = true; return Promise.resolve(); };
  const player = createAudioPlayer({ createAudio: () => audio });
  await player.autoplay(clips, { autoplay_title_audio: true });
  assert.equal(played, true);
});

for (const volume of [0, 1, 70, 100]) test(`media volume maps ${volume} exactly without starting silent audio`, async () => {
  const audios = [];
  const player = createAudioPlayer({ createAudio: url => { const audio = new FakeAudio(url); audios.push(audio); return audio; } });
  await player.toggle('title', '/title.mp3', prefs({ volume }));
  if (volume === 0) { assert.equal(audios.length, 0); assert.equal(player.state().status, 'disabled'); }
  else assert.equal(audios[0].volume, volume / 100);
});

test('master sound blocks manual and automatic starts', async () => {
  const audios = [];
  const player = createAudioPlayer({ createAudio: url => { audios.push(url); return new FakeAudio(url); } });
  await player.toggle('title', '/title.mp3', prefs({ sound_enabled: false }));
  assert.equal(audios.length, 0);
  await player.autoplay(clips, prefs({ sound_enabled: false, autoplay_title_audio: true, autoplay_example_audio: true }));
  assert.equal(audios.length, 0);
});

for (const [title, example, expected] of [[false, false, []], [true, false, ['/title.mp3']], [false, true, ['/example.mp3']], [true, true, ['/title.mp3', '/example.mp3']]]) {
  test(`autoplay flags ${title}/${example} independently order eligible clips`, async () => {
    const audios = [];
    const player = createAudioPlayer({ createAudio: url => { const audio = new FakeAudio(url); audios.push(audio); return audio; } });
    await player.autoplay(clips, prefs({ autoplay_title_audio: title, autoplay_example_audio: example }));
    assert.deepEqual(audios.map(audio => audio.url), expected.slice(0, 1));
    audios[0]?.emit('ended');
    await new Promise(resolve => setImmediate(resolve));
    assert.deepEqual(audios.map(audio => audio.url), expected);
  });
}

for (const interrupt of ['stop', 'dispose', 'manual', 'new-card', 'mute']) test(`${interrupt} cancels a queued automatic example`, async () => {
  const audios = [];
  const player = createAudioPlayer({ createAudio: url => { const audio = new FakeAudio(url); audios.push(audio); return audio; } });
  const settings = prefs({ autoplay_title_audio: true, autoplay_example_audio: true });
  await player.autoplay(clips, settings);
  if (interrupt === 'manual') await player.toggle('manual', '/manual.mp3', settings);
  else if (interrupt === 'new-card') await player.autoplay([{ kind: 'title', key: 'new', url: '/new.mp3' }], settings);
  else if (interrupt === 'mute') await player.toggle('title', '/title.mp3', prefs({ sound_enabled: false }));
  else player[interrupt]();
  audios[0].emit('ended'); await new Promise(resolve => setImmediate(resolve));
  assert.equal(audios.some(audio => audio.url === '/example.mp3'), false);
});

test('rejected autoplay safely stops its queue and duplicate entry does not restart a clip', async () => {
  let starts = 0;
  const audio = new FakeAudio('/title.mp3');
  audio.play = () => { starts++; return Promise.reject(new Error('browser blocked autoplay')); };
  const player = createAudioPlayer({ createAudio: () => audio });
  await player.autoplay(clips, prefs({ autoplay_title_audio: true, autoplay_example_audio: true }));
  assert.equal(starts, 1); assert.equal(player.state().status, 'error');
  audio.emit('ended'); await new Promise(resolve => setImmediate(resolve)); assert.equal(starts, 1);
  const working = new FakeAudio('/title.mp3'); let creations = 0;
  const other = createAudioPlayer({ createAudio: () => { creations++; return working; } });
  await other.autoplay(clips, prefs({ autoplay_title_audio: true }));
  await other.autoplay(clips, prefs({ autoplay_title_audio: true }));
  assert.equal(creations, 1); assert.equal(working.paused, false);
});


test("player replaces the current clip and ignores stale completion events", async () => {
  const audios = [];
  const states = [];
  const player = createAudioPlayer({
    createAudio: url => { const audio = new FakeAudio(url); audios.push(audio); return audio; },
    onStateChange: state => states.push(state)
  });

  await player.toggle("title", "/title.mp3");
  await player.toggle("example", "/example.mp3");
  audios[0].emit("ended");

  assert.equal(audios[0].paused, true);
  assert.deepEqual(player.state(), { key: "example", status: "playing" });
  assert.deepEqual(states.at(-1), { key: "example", status: "playing" });
});


test("repeating the active button stops playback", async () => {
  const audio = new FakeAudio("/title.mp3");
  const player = createAudioPlayer({ createAudio: () => audio, onStateChange: () => {} });

  await player.toggle("title", "/title.mp3");
  await player.toggle("title", "/title.mp3");

  assert.equal(audio.paused, true);
  assert.equal(audio.currentTime, 0);
  assert.deepEqual(player.state(), { key: null, status: "idle" });
});


test("ended, error and rejected play restore safe state", async () => {
  const states = [];
  const audio = new FakeAudio("/bad.mp3", Promise.reject(new Error("blocked")));
  const player = createAudioPlayer({ createAudio: () => audio, onStateChange: state => states.push(state) });

  await player.toggle("bad", "/bad.mp3");

  assert.deepEqual(player.state(), { key: null, status: "error" });
  assert.equal(states.at(-1).status, "error");
});


test("card model preserves optional published audio and renderer enables only available clips", () => {
  const card = normalizeCard({
    id: "card_aaaaaaaaaaaa",
    audio: { title: { url: "/api/audio/public/1", sha256: "a".repeat(64), mime_type: "audio/mpeg" } },
    content: { grammar: "～ようが", reading: "～ようが", variants: [], usages: [
      { meaning: "让步", connection: null, collocations: [], example: { ja: "雨でも行く。", reading: "あめでもいく。", zh: "下雨也去。", highlights: [], audio: { url: "/api/audio/public/2", sha256: "b".repeat(64), mime_type: "audio/mpeg" } }, notes: null },
      { meaning: "无例句音频", connection: null, collocations: [], example: { ja: "続ける。", reading: "つづける。", zh: "继续。", highlights: [] }, notes: null }
    ]},
    source: { display: "测试" }, review: { status: "ready", issues: [] }
  });

  const first = renderGrammarCard(card);
  const withoutExampleAudio = renderGrammarCard({ ...card, content: { ...card.content, usages: [card.content.usages[1]] } });

  assert.equal(card.audio.title.url, "/api/audio/public/1");
  assert.equal(card.content.usages[0].example.audio.url, "/api/audio/public/2");
  assert.match(first, /data-role="grammar-audio"[^>]*data-audio-url="\/api\/audio\/public\/1"/);
  assert.match(first, /data-role="example-audio"[^>]*data-audio-url="\/api\/audio\/public\/2"/);
  assert.doesNotMatch(first.match(/data-role="grammar-audio"[^>]*>/)[0], /disabled/);
  assert.match(withoutExampleAudio.match(/data-role="example-audio"[^>]*>/)[0], /disabled/);
});
