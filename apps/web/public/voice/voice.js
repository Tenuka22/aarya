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

// The highlight runs this many seconds ahead of the audio clock, so a word lights as it is heard, not after.
const LEAD = 0.04;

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
    // The audio clock moves in coarse steps. Between steps the time is carried on from when it last changed.
    let known = { at: 0, when: 0 };
    const tick = () => {
      const now = performance.now();
      if (el.currentTime !== known.at) known = { at: el.currentTime, when: now };
      const playing = !el.paused;
      const carried = playing ? Math.min((now - known.when) / 1000, 0.1) * el.playbackRate : 0;
      ctx.push("at", String(known.at + carried + (playing ? LEAD : 0)));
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

    // The browser reports every pause a moment later, ours too. Ours are marked, so they are not taken for a call or a
    // headset pulled out.
    let ours = false;
    const halt = () => {
      if (el.paused) return;
      ours = true;
      el.pause();
    };

    const start = async (url) => {
      const mine = ++wish;
      wanted = true;
      showing("playing");
      try {
        if (url) {
          rest();
          halt();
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
      halt();
    };

    el.addEventListener("playing", () => { rest(); tick(); });
    el.addEventListener("pause", () => {
      if (ours) { ours = false; return; }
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
      if (!el.muted) { const a = new Audio(`/voice/${what}.mp3`); a.play().catch((e) => console.error("voice:", e)); }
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
