# /// script
# requires-python = ">=3.11,<3.13"
# dependencies = [
#   "pocket-tts",
#   "tokenizers==0.22.1", # Later ones lack a method that pocket-tts calls.
#   "torch==2.8.0",
#   "torchaudio==2.8.0",
#   "soundfile",
#   "hf_xet",
# ]
# ///
"""Speaks the English lines of the lessons with Pocket TTS, on this machine, and times every word.

    uv run scripts/voice.py [lesson ...]

Run it again whenever a lesson's English changes; it speaks only the lines that did. It writes
apps/web/public/voice/<unit>/<lesson>/<n>.mp3 and the times of the words as Blood code. The voice does not
say when each word begins, so a small speech recogniser listens to the recording and finds out. The first
run downloads both.
"""

import hashlib
import json
import re
import sys
from pathlib import Path

import soundfile as sf
import torch
import torchaudio
from pocket_tts import TTSModel

ROOT = Path(__file__).resolve().parent.parent
# One of the voices that come with Pocket TTS, each recorded from a real speaker.
VOICE = "azelma"
# How much her voice may vary: higher has more feeling.
FEELING = 1.0

UNIT = "birth-of-the-buddha"
# Lesson: the namespace its lines are in, the file that holds them in order, and the function to write.
LESSONS = {
    "five-observations": ("aarya.scenes.tusita", ROOT / "apps/scenes/tusita/five_observations.blood", "voice"),
    "mahamayas-dream": ("aarya.scenes.kapilavatthu", ROOT / "apps/scenes/kapilavatthu/dream.blood", "dream_voice"),
}

# Names as an English reader would have to see them written to say them right.
SPOKEN = {
    "Buddha": "Bud-dha",
    "Gautama": "Gowtama",
    "Setaketu": "Sayta Kaytoo",
    "Tusita": "Toosita",
    "Jambudīpa": "Jambudeepa",
    "Kapilavatthu": "Kapila Vuttoo",
    "Khattiyas": "Kuttiyas",
    "Suddhodana": "Sud-dho-dana",
    "Mahāmāyā": "Mahaa Maayaa",
}
# A line is said again, up to this many times, while the recogniser is less sure than this of what it heard.
TRIES = 3
SURE = 0.6


class Ear:
    """Finds each word of a line in a recording."""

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


def speak(voice, state, ear, line):
    """The sound of a line, its rate, and (word, from, until) for each word."""
    words = line.split()
    said = [next((w.replace(n, s) for n, s in SPOKEN.items() if n in w), w) for w in words]
    best = None
    for attempt in range(TRIES):
        torch.manual_seed(attempt)
        sound = voice.generate_audio(state, " ".join(said)).detach().cpu().float()
        sure, times, text = ear.listen(sound, voice.sample_rate, said)
        if best is None or sure > best[0]:
            best = (sure, sound, times, text)
        if sure >= SURE:
            break
    sure, sound, times, text = best
    print(f"    {sure:.2f} heard: {text}", flush=True)
    # A breath before and after, a soft end, and the same loudness for every line.
    start = max(0.0, times[0][0] - 0.15)
    end = min(len(sound) / voice.sample_rate, times[-1][1] + 0.45)
    sound = sound[int(start * voice.sample_rate) : int(end * voice.sample_rate)].clone()
    fade = int(0.1 * voice.sample_rate)
    sound[-fade:] *= torch.linspace(1, 0, fade)
    sound *= min(0.09 / sound.pow(2).mean().sqrt().item(), 0.95 / sound.abs().max().item())
    return sound.numpy(), [(w, a - start, b - start) for w, (a, b) in zip(words, times)]


def main():
    voice = state = ear = None
    for lesson, (namespace, source, name) in LESSONS.items():
        if len(sys.argv) > 1 and lesson not in sys.argv[1:]:
            continue
        lines = re.findall(r'english: "([^"]*)"', source.read_text(encoding="utf-8"))
        out = ROOT / "apps/web/public/voice" / UNIT / lesson
        out.mkdir(parents=True, exist_ok=True)
        # What each recording was made from, so that only changed lines are said again.
        notes = ROOT / "target/voice" / f"{lesson}.json"
        notes.parent.mkdir(parents=True, exist_ok=True)
        known = json.loads(notes.read_text()) if notes.exists() else {}
        code = [
            "/// When each English word is said. Written by scripts/voice.py; do not edit.",
            f"namespace {namespace}",
            "",
            f"pub fn {name}() -> Vec<Vec<aarya.rig.Spoken>> {{",
            "    [",
        ]
        for n, line in enumerate(lines, 1):
            key = hashlib.sha256(json.dumps([VOICE, FEELING, SPOKEN, line]).encode()).hexdigest()
            file = out / f"{n}.mp3"
            if known.get(str(n), {}).get("key") != key or not file.exists():
                if voice is None:
                    voice = TTSModel.load_model(temp=FEELING)
                    state = voice.get_state_for_audio_prompt(VOICE)
                    ear = Ear()
                print(f"{lesson} {n}: {line}", flush=True)
                sound, words = speak(voice, state, ear, line)
                sf.write(file, sound, voice.sample_rate)
                known[str(n)] = {"key": key, "words": words}
                notes.write_text(json.dumps(known))
            code.append("        [")
            code += [f'            aarya.rig.Spoken {{ text: "{w}", from: {a:.3f}, until: {b:.3f} }},' for w, a, b in known[str(n)]["words"]]
            code.append("        ],")
        code += ["    ]", "}", ""]
        source.with_name(f"{name}.blood").write_text("\n".join(code), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
