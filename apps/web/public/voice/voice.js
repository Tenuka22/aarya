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

export default {
  mounted(el, ctx) {
    let frame = 0;
    const gone = new AbortController();
    // What was asked for last. Anything that finishes for an older wish is dropped.
    let wish = 0;
    let wanted = false;

    // A page opened from its address may make no sound until it is clicked. Until then a clock runs in the voice's
    // place, so the lesson goes on, and the first click anywhere lets the sound in where the clock is.
    let barred = false;
    let ticking = false;
    let since = 0;
    let reached = 0;

    const rest = () => { cancelAnimationFrame(frame); ticking = false; };
    const tick = () => {
      ctx.push("at", String(el.currentTime));
      frame = requestAnimationFrame(tick);
    };
    const count = () => {
      reached = (performance.now() - since) / 1000;
      if (reached >= el.duration) { rest(); wanted = false; ctx.push("ended"); return; }
      ctx.push("at", String(reached));
      frame = requestAnimationFrame(count);
    };
    const play = async () => {
      const mine = wish;
      if (!barred) {
        try { return await el.play(); } catch (e) {
          if (e.name !== "NotAllowedError") throw e;
          barred = true;
          ctx.push("muted");
          if (mine !== wish) return;
        }
      }
      rest();
      ticking = true;
      since = performance.now() - reached * 1000;
      count();
    };

    const aloud = () => {
      // Some keys, such as Escape, do not count as a gesture.
      if (!barred || navigator.userActivation?.isActive === false) return;
      barred = false;
      el.currentTime = reached;
      ctx.push("aloud");
      if (ticking) { rest(); start(); }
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
          reached = 0;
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
    el.voice.start(url);
    if (next) sound(next).catch(() => {});
  },
  destroyed(el) {
    keys(null);
    el.voice.gone.abort();
    el.voice.pause();
  },
};
