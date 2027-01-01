# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = [
#   "kokoro>=0.9.4,<1.0",
#   "soundfile",
#   "torch==2.8.0",
#   "torchaudio==2.8.0",
#   "hf_xet",
# ]
# ///
"""Speaks the English lines of the lessons and the character samples with Kokoro TTS, on this machine.

    uv run scripts/voice.py [lesson ... | characters]

Run it again whenever a lesson's English changes; it speaks only the lines that did. For each line it writes
apps/web/public/voice/<unit>/<lesson>/<n>.mp3 and a Blood table of the words' times and the lips: one letter per
1/50 second, taken from Kokoro's own phoneme durations. Each line is spoken whole, in one call, so the voice makes
its own pauses. The character voices, names and samples come from pkg/aarya.characters/registry.blood; the samples
are written to apps/web/public/voice/characters/<slug>.mp3 and pkg/aarya.characters/samples_voice.blood.
The first run downloads the voice and, if it is needed, the recogniser.
"""

import hashlib
import json
import re
import sys
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

import soundfile as sf
import speech
import torch
import torchaudio
from kokoro import KPipeline

ROOT = Path(__file__).resolve().parent.parent
RATE = 24000
# 1.0 is normal pace; a little slower gives clearer phrasing for a lesson. A line's mood multiplies it.
SPEED = 0.92
# Bump when what is stored for a line changes, so every line is spoken again.
VERSION = "lips-1"
REGISTRY = ROOT / "pkg/aarya.characters/registry.blood"
SAMPLES = ROOT / "pkg/aarya.characters/samples_voice.blood"
CHARACTERS = ROOT / "apps/web/public/voice/characters"

UNIT = "birth-of-the-buddha"
# Lesson: the namespace its lines are in, the file that holds them in order, and the function to write.
LESSONS = {
    "remarks": ("aarya.scenes", ROOT / "apps/scenes/remarks.blood", "remarks_voice"),
    "five-observations": ("aarya.scenes.tusita", ROOT / "apps/scenes/tusita/five_observations.blood", "voice"),
    "mahamayas-dream": ("aarya.scenes.kapilavatthu", ROOT / "apps/scenes/kapilavatthu/dream.blood", "dream_voice"),
    "journey-to-lumbini": ("aarya.scenes.kapilavatthu", ROOT / "apps/scenes/kapilavatthu/journey.blood", "journey_voice"),
    "birth-in-the-sal-grove": ("aarya.scenes.lumbini", ROOT / "apps/scenes/lumbini/birth.blood", "birth_voice"),
    "seven-steps": ("aarya.scenes.lumbini", ROOT / "apps/scenes/lumbini/seven_steps.blood", "steps_voice"),
}

# The recording starts and ends this many seconds from its first and last sound.
EDGE = 0.05
# A sample quieter than this, as a share of the loudest, is silence.
QUIET = 0.005


class Ear:
    """Finds each word of a line in a recording, for a line whose token times Kokoro does not give."""

    def __init__(self):
        bundle = torchaudio.pipelines.WAV2VEC2_ASR_BASE_960H
        self.model = bundle.get_model()
        self.labels = bundle.get_labels()
        self.rate = bundle.sample_rate

    def listen(self, sound, rate, words):
        """How sure it is, from 0 to 1, the (from, until) of each word, and what it heard by itself."""
        heard = torchaudio.functional.resample(sound, rate, self.rate)[None]
        with torch.inference_mode():
            odds = torch.log_softmax(self.model(heard)[0], dim=-1)
        letters = [[self.labels.index(c) for c in w.upper() if c in self.labels and c.isalpha()] for w in words]
        bar = self.labels.index("|")
        wanted = [t for i, w in enumerate(letters) for t in ([bar] if i else []) + w]
        path, scores = torchaudio.functional.forced_align(odds, torch.tensor([wanted]), blank=0)
        spans = torchaudio.functional.merge_tokens(path[0], scores[0].exp())
        frame = heard.shape[1] / odds.shape[1] / self.rate
        times, at, sure = [], 0, []
        for i, w in enumerate(letters):
            at += 1 if i else 0
            mine = spans[at : at + len(w)]
            at += len(w)
            times.append((mine[0].start * frame, mine[-1].end * frame))
            sure += [s.score for s in mine]
        plain = torch.unique_consecutive(odds[0].argmax(-1))
        text = "".join(self.labels[i] for i in plain if i != 0).replace("|", " ")
        return sum(sure) / len(sure), times, text


_ear = None


def recogniser() -> Ear:
    global _ear
    if _ear is None:
        _ear = Ear()
    return _ear


def characters() -> dict[str, tuple[str, str, str]]:
    """Each character in the registry, by slug: (variant, Kokoro voice, sample line)."""
    text = REGISTRY.read_text(encoding="utf-8")

    def arms(fn: str) -> dict[str, str]:
        body = re.search(rf"pub fn Who\.{fn}\(w: Who\)[^\n]*\{{(.*?)\n\}}", text, re.DOTALL)
        if not body:
            raise SystemExit(f"{REGISTRY}: no Who.{fn}")
        return dict(re.findall(r'\.(\w+) => "([^"]*)"', body.group(1)))

    slugs, voices, samples = arms("slug"), arms("voice"), arms("sample")
    return {slugs[v]: (v, voices[v], samples[v]) for v in slugs}


def speak_whole(pipeline, line, voice, speed):
    """Kokoro's sound of the whole line in one pass, the token times it reports, and the pieces the lips come from."""
    parts, tokens, pieces, at = [], [], [], 0.0
    for result in pipeline(speech.spoken(line), voice=voice, speed=speed):
        if result.audio is None:
            continue
        sound = result.audio.detach().cpu().float()
        for t in result.tokens or []:
            tokens.append((t.text, None if t.start_ts is None else at + t.start_ts, None if t.end_ts is None else at + t.end_ts))
        pieces.append((result.phonemes, result.pred_dur.tolist(), at))
        parts.append(sound)
        at += len(sound) / RATE
    return torch.cat(parts), tokens, pieces


def trim(sound):
    """The sound from EDGE before its first loud sample to EDGE after its last, and the second it starts at."""
    loud = torch.nonzero(sound.abs() > QUIET * sound.abs().max()).flatten()
    start = max(0.0, loud[0].item() / RATE - EDGE)
    end = min(len(sound) / RATE, loud[-1].item() / RATE + EDGE)
    return sound[int(start * RATE) : int(end * RATE)].clone(), start


def speak(pipeline, line, voice, mood):
    """The sound of a line, (word, from, until) for each word in seconds from its start, and its lips."""
    words = line.split()
    sound, tokens, pieces = speak_whole(pipeline, line, voice, SPEED * speech.MOODS[mood])
    times = speech.align(words, tokens)
    if times is None:
        align_words = [speech.ascii(w) for w in words]
        sure, times, text = recogniser().listen(sound, RATE, align_words)
        print(f"    no token times; listened ({sure:.2f}) heard: {text}", flush=True)
    sound, start = trim(sound)
    times = [(max(0.0, a - start), max(0.0, b - start)) for a, b in times]
    for warning in speech.gaps(words, times):
        print(f"    warning: {warning}", flush=True)
    lips = speech.lips(pieces, start, len(sound) / RATE)
    fade = int(0.015 * RATE)
    sound[-fade:] *= torch.linspace(1, 0, fade)
    sound *= min(0.09 / sound.pow(2).mean().sqrt().item(), 0.95 / sound.abs().max().item())
    return sound.numpy(), [(w, a, b) for w, (a, b) in zip(words, times)], lips


def key_of(voice, mood, line) -> str:
    return hashlib.sha256(json.dumps([VERSION, voice, SPEED, mood, speech.spoken(line)]).encode()).hexdigest()


def said_code(entry, indent) -> list[str]:
    """One aarya.rig.Said literal, with its words, as Blood lines."""
    out = [f"{indent}aarya.rig.Said {{ lips: {json.dumps(entry['lips'])}, words: ["]
    out += [
        f"{indent}    aarya.rig.Spoken {{ text: {json.dumps(w, ensure_ascii=False)}, from: {a:.3f}, until: {b:.3f} }},"
        for w, a, b in entry["words"]
    ]
    out.append(f"{indent}] }},")
    return out


def lessons(pipeline_of, names):
    for lesson, (namespace, source, name) in LESSONS.items():
        if names and lesson not in names:
            continue
        text = source.read_text(encoding="utf-8")
        # Each line may name a speaker and a mood; the narrator speaks lines that name no one, and a line with no mood is plain.
        lines = []
        for block in re.finditer(r'Line \{([^}]*)\}', text, re.DOTALL):
            body = block.group(1)
            english = re.search(r'english: "([^"]*)"', body)
            if not english:
                continue
            speaker = re.search(r'speaker: "([^"]*)"', body)
            mood = re.search(r'mood: "([^"]*)"', body)
            mood_name = mood.group(1) if mood else "plain"
            if mood_name not in speech.MOODS:
                raise SystemExit(f"{lesson}: unknown mood {mood_name!r}; use one of {', '.join(speech.MOODS)}")
            lines.append((english.group(1), speaker.group(1) if speaker else "narrator", mood_name))
        out = ROOT / "apps/web/public/voice" / UNIT / lesson
        out.mkdir(parents=True, exist_ok=True)
        # What each recording was made from, so that only changed lines are said again.
        notes = ROOT / "target/voice" / f"{lesson}.json"
        notes.parent.mkdir(parents=True, exist_ok=True)
        known = json.loads(notes.read_text()) if notes.exists() else {}
        code = [
            "/// When each English word is said, and the lips that say it. Written by scripts/voice.py; do not edit.",
            f"namespace {namespace}",
            "",
            f"pub fn {name}() -> Vec<aarya.rig.Said> {{",
            "    [",
        ]
        for n, (line, speaker, mood) in enumerate(lines, 1):
            if speaker not in cast:
                raise SystemExit(f"{lesson}: no character {speaker!r} in {REGISTRY.name}")
            voice = cast[speaker][1]
            key = key_of(voice, mood, line)
            file = out / f"{n}.mp3"
            if known.get(str(n), {}).get("key") != key or not file.exists():
                print(f"{lesson} {n} ({speaker}/{voice}/{mood}): {line}", flush=True)
                sound, words, lips = speak(pipeline_of(), line, voice, mood)
                sf.write(file, sound, RATE)
                known[str(n)] = {"key": key, "words": words, "lips": lips}
                notes.write_text(json.dumps(known))
            code += said_code(known[str(n)], "        ")
        code += ["    ]", "}", ""]
        source.with_name(f"{name}.blood").write_text("\n".join(code), encoding="utf-8", newline="\n")
        for stale in out.glob("*.mp3"):
            if not stale.stem.isdigit() or int(stale.stem) > len(lines):
                stale.unlink()


def samples(pipeline_of):
    """The voice of each character saying its sample line, as mp3 and as Blood code."""
    CHARACTERS.mkdir(parents=True, exist_ok=True)
    notes = ROOT / "target/voice/characters.json"
    notes.parent.mkdir(parents=True, exist_ok=True)
    known = json.loads(notes.read_text()) if notes.exists() else {}
    entries = {}
    for slug, (variant, voice, sample) in cast.items():
        key = key_of(voice, "plain", sample)
        file = CHARACTERS / f"{slug}.mp3"
        if known.get(slug, {}).get("key") != key or not file.exists():
            print(f"character {slug} ({voice}): {sample}", flush=True)
            sound, words, lips = speak(pipeline_of(), sample, voice, "plain")
            sf.write(file, sound, RATE)
            known[slug] = {"key": key, "words": words, "lips": lips}
            notes.write_text(json.dumps(known))
        entries[variant] = known[slug]
    for stale in CHARACTERS.glob("*.mp3"):
        if stale.stem not in cast:
            stale.unlink()
    code = [
        "/// What each character says for its sample, and the lips that say it. Written by scripts/voice.py; do not edit.",
        "namespace aarya.characters",
        "",
        "pub fn Who.said(w: Who) -> aarya.rig.Said {",
        "    match w {",
    ]
    for variant, entry in entries.items():
        arm = said_code(entry, "        ")
        arm[0] = f"        .{variant} => " + arm[0].lstrip()
        code += arm
    code += ["    }", "}", ""]
    SAMPLES.write_text("\n".join(code), encoding="utf-8", newline="\n")


cast = characters()


def main():
    holder = {}

    def pipeline_of():
        if "kokoro" not in holder:
            holder["kokoro"] = KPipeline(lang_code="a")
        return holder["kokoro"]

    names = sys.argv[1:]
    if not names or any(n in LESSONS for n in names):
        lessons(pipeline_of, names)
    if not names or "characters" in names:
        samples(pipeline_of)


if __name__ == "__main__":
    main()
