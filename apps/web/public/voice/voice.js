// Plays a lesson's voice on an <audio> element for the scenes island.
// In:  "play\n<url>\n<next url>", "pause", and "resume" from where it paused.
// Out: "ready", "at" with the seconds heard (every frame), "ended", "paused" when something else paused it (a
// call, a headset pulled out), "muted" when the browser allows no sound before a click, so only its time runs,
// "aloud" when the first click or key anywhere turns the sound on, "silent" when it cannot play, and "key" with
// the media key that was pressed: "play", "pause", "back" or "on".

// Voices are small, so each is fetched whole and played from memory. Streaming them in ranges can leave
// the element waiting for ever on a cached piece of an older file.
const sounds = new Map();

function sound(url) {
  if (!sounds.has(url)) {
    const got = fetch(url)
      .then((r) => (r.ok ? r.blob() : Promise.reject(new Error(`${r.status} ${url}`))))
      .then((b) => URL.createObjectURL(b));
    got.catch(() => sounds.delete(url));
    sounds.set(url, got);
  }
  return sounds.get(url);
}

// The keyboard's media keys, headset buttons and the system's player drive the lesson, not the sound alone.
const KEYS = { play: "play", pause: "pause", stop: "pause", previoustrack: "back", nexttrack: "on" };

function keys(act) {
  const session = navigator.mediaSession;
  if (!session) return;
  for (const [key, name] of Object.entries(KEYS)) {
    try { session.setActionHandler(key, act && (() => act(name))); } catch { /* This browser has no such key. */ }
  }
  session.metadata = act ? new MediaMetadata({ title: document.title, artist: "Aarya" }) : null;
}

function showing(state) {
  if (navigator.mediaSession) navigator.mediaSession.playbackState = state;
}

function tone(kind) {
  const Ctx = window.AudioContext || window.webkitAudioContext;
  if (!Ctx) return;
  const ctx = new Ctx();
  const now = ctx.currentTime;
  const gain = ctx.createGain();
  gain.connect(ctx.destination);
  gain.gain.setValueAtTime(0.0001, now);
  gain.gain.exponentialRampToValueAtTime(0.18, now + 0.02);
  gain.gain.exponentialRampToValueAtTime(0.0001, now + (kind === "correct" ? 0.35 : 0.28));
  const play = (freq, start, end) => {
    const osc = ctx.createOscillator();
    osc.type = "sine";
    osc.frequency.setValueAtTime(freq, start);
    osc.connect(gain);
    osc.start(start);
    osc.stop(end);
  };
  if (kind === "correct") {
    play(523.25, now, now + 0.14);        // C5
    play(783.99, now + 0.09, now + 0.35);  // G5
  } else {
    play(220, now, now + 0.12);
    play(165, now + 0.08, now + 0.28);
  }
  setTimeout(() => ctx.close(), 500);
}

export default {
  mounted(el, ctx) {
    let frame = 0;
    const gone = new AbortController();
    // What was asked for last. Anything that finishes for an older wish is dropped.
    let wish = 0;
    let wanted = false;

    // A page opened from its address may make no sound until it is clicked. Until then the lesson waits, and the
    // first click or key anywhere lets the voice in and starts it.
    let barred = false;

    const rest = () => { cancelAnimationFrame(frame); };
    const tick = () => {
      ctx.push("at", String(el.currentTime));
      frame = requestAnimationFrame(tick);
    };
    const play = async () => {
      if (barred) return;
      try { return await el.play(); } catch (e) {
        if (e.name !== "NotAllowedError") throw e;
        barred = true;
        ctx.push("muted");
      }
    };

    const aloud = () => {
      // Some keys, such as Escape, do not count as a gesture.
      if (!barred || navigator.userActivation?.isActive === false) return;
      barred = false;
      ctx.push("aloud");
      if (wanted) start();
    };
    for (const act of ["click", "keydown"]) document.addEventListener(act, aloud, { capture: true, signal: gone.signal });

    const start = async (url) => {
      const mine = ++wish;
      wanted = true;
      showing("playing");
      try {
        if (url) {
          rest();
          el.pause();
          const from = await sound(url);
          if (mine !== wish) return;
          el.src = from;
        }
        await play();
      } catch (e) {
        if (mine !== wish) return;
        wanted = false;
        console.error("voice:", e);
        ctx.push("silent");
      }
    };

    const pause = () => {
      wish++;
      wanted = false;
      showing("paused");
      rest();
      el.pause();
    };

    el.addEventListener("playing", () => { rest(); tick(); });
    el.addEventListener("pause", () => {
      if (!el.paused) return;
      rest();
      if (wanted && !el.ended && el.currentTime > 0) { showing("paused"); ctx.push("paused"); }
    });
    el.addEventListener("ended", () => { rest(); wanted = false; ctx.push("ended"); });

    el.voice = { start, pause, gone };
    keys((name) => ctx.push("key", name));
    ctx.push("ready");
  },
  onPort(el, data) {
    const [what, url, next] = data.split("\n");
    if (what === "pause") { el.voice.pause(); return; }
    if (what === "mute") { el.muted = true; return; }
    if (what === "unmute") { el.muted = false; return; }
    if (what === "correct" || what === "wrong") {
      if (!el.muted) { const a = new Audio(`/voice/${what}.mp3`); a.play().catch(() => tone(what)); }
      return;
    }
    el.voice.start(url);
    if (next) sound(next).catch(() => {});
  },
  destroyed(el) {
    keys(null);
    el.voice.gone.abort();
    el.voice.pause();
  },
};
