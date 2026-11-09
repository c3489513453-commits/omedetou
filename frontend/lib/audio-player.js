export function createAudioPlayer({ createAudio = url => new Audio(url), onStateChange = () => {} } = {}) {
  let active = null;
  let sequence = 0;
  let queue = [];
  let currentState = { key: null, status: "idle" };

  const publish = state => {
    currentState = Object.freeze(state);
    onStateChange(currentState);
  };

  const stop = (status = "idle") => {
    sequence += 1;
    queue = [];
    if (active) {
      active.audio.pause();
      active.audio.currentTime = 0;
      active = null;
    }
    publish({ key: null, status });
  };

  const audible = preferences => preferences?.sound_enabled !== false && preferences?.volume !== 0;
  const start = async (key, url, preferences) => {
    const token = ++sequence;
    let audio;
    const finish = status => {
      if (!active || active.token !== token) return;
      active = null;
      if (status === 'error') queue = [];
      publish({ key: null, status });
      const next = queue.shift();
      if (next && token === sequence) void start(next.key, next.url, preferences);
    };
    try {
      audio = createAudio(url);
      if (Number.isFinite(preferences?.volume)) audio.volume = Math.min(100, Math.max(0, preferences.volume)) / 100;
      active = { key, audio, token };
      audio.addEventListener("ended", () => finish("idle"));
      audio.addEventListener("error", () => finish("error"));
      publish({ key, status: "playing" });
      await audio.play();
    } catch (_error) {
      if (active?.token === token) {
        audio.pause();
        finish("error");
      } else if (sequence === token) {
        queue = []; publish({ key: null, status: 'error' });
      }
    }
  };

  const toggle = async (key, url, preferences) => {
    if (!audible(preferences)) { stop('disabled'); return; }
    if (!key || !url) return;
    if (active?.key === key) { stop(); return; }
    stop();
    await start(key, url, preferences);
  };
  const autoplay = async (clips, preferences) => {
    if (!audible(preferences)) { stop('disabled'); return; }
    const eligible = clips.filter(clip => clip.key && clip.url && preferences?.[`autoplay_${clip.kind}_audio`] === true);
    if (!eligible.length || active?.key === eligible[0].key) return;
    stop(); queue = eligible.slice(1);
    await start(eligible[0].key, eligible[0].url, preferences);
  };

  const feedback = (correct, preferences) => {
    stop();
    const name = correct ? 'correct' : 'wrong';
    return toggle(`answer:${name}`, new URL(`../assets/audio/answer-${name}.wav`, import.meta.url).href, preferences);
  };
  const completion = preferences => toggle('practice:complete', new URL('../assets/audio/answer-correct.wav', import.meta.url).href, preferences);
  return Object.freeze({ toggle, autoplay, feedback, completion, stop, dispose: stop, state: () => currentState });
}
