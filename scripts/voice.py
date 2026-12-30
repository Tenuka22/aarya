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
"""Speaks the English lines of the lessons with Kokoro TTS, on this machine, and times every word.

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

sys.stdout.reconfigure(encoding="utf-8", errors="replace")
sys.stderr.reconfigure(encoding="utf-8", errors="replace")

import soundfile as sf
import torch
import torchaudio
from kokoro import KPipeline

ROOT = Path(__file__).resolve().parent.parent
# 1.0 is normal pace; a little slower gives clearer phrasing for a lesson.
SPEED = 0.92
# Each character has their own Kokoro voice. The narrator tells the story; others speak their own quotes.
VOICES = {
    "narrator": "af_heart",
    "mahamaya": "af_bella",
    "suddhodana": "am_michael",
    "setaketu": "am_adam",
    "siddhartha": "am_echo",
    "infant-siddhartha": "af_nicole",
    "deva": "am_puck",
    "devi": "af_nova",
}

UNIT = "birth-of-the-buddha"
# Lesson: the namespace its lines are in, the file that holds them in order, and the function to write.
LESSONS = {
    "five-observations": ("aarya.scenes.tusita", ROOT / "apps/scenes/tusita/five_observations.blood", "voice"),
    "mahamayas-dream": ("aarya.scenes.kapilavatthu", ROOT / "apps/scenes/kapilavatthu/dream.blood", "dream_voice"),
    "journey-to-lumbini": ("aarya.scenes.kapilavatthu", ROOT / "apps/scenes/kapilavatthu/journey.blood", "journey_voice"),
    "birth-in-the-sal-grove": ("aarya.scenes.lumbini", ROOT / "apps/scenes/lumbini/birth.blood", "birth_voice"),
    "seven-steps": ("aarya.scenes.lumbini", ROOT / "apps/scenes/lumbini/seven_steps.blood", "steps_voice"),
}

# Proper pronunciations for names/terms Kokoro's default G2P misreads.
# These are misaki (en_US) phonemes applied as lexicon overrides.
LEXICON = {
    "buddha": "bˈʊdə",
    "bodhisatta": "bˌoʊdɪsˈʌtə",
    "gautama": "ɡˈɔːtəmə",
    "setaketu": "sˌeɪtəkˈeɪtuː",
    "tusita": "tʊsˈiːtə",
    "jambudīpa": "dʒˌʌmbuːdˈiːpə",
    "jambudipa": "dʒˌʌmbuːdˈiːpə",
    "kapilavatthu": "kˌʌpɪləvˈʌtuː",
    "khattiyas": "kətˈiːəz",
    "suddhodana": "sʊdˌoʊdənə",
    "mahāmāyā": "məhˌɑːmˈɑːjɑː",
    "mahamaya": "məhˌɑːmˈɑːjɑː",
    "nirvana": "nɪɹvˈɑːnə",
    "deva": "dˈeɪvə",
    "devas": "dˈeɪvəz",
    "brahmin": "bɹˈɑːmɪn",
    "brahmins": "bɹˈɑːmɪnz",
}
# ASCII form used only for forced alignment (wav2vec2 labels are A-Z). The original word is kept in timings.
ALIGN = {
    "Jambudīpa": "Jambudipa",
    "Mahāmāyā": "Mahamaya",
}
# A line is said again, up to this many times, while the recogniser is less sure than this of what it heard.
TRIES = 3
SURE = 0.6


def apply_lexicon(pipeline):
    """Teach the G2P the proper pronunciation of names it would otherwise misread."""
    lex = getattr(pipeline.g2p, "lexicon", None)
    golds = getattr(lex, "golds", None)
    if not isinstance(golds, dict):
        return
    for word, phonemes in LEXICON.items():
        golds[word] = phonemes
        golds[word.capitalize()] = phonemes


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


def speak(pipeline, ear, line, voice):
    """The sound of a line, its rate, and (word, from, until) for each word."""
    words = line.split()
    # Align on ASCII-safe forms; keep original words for display and for lexicon-based pronunciation.
    align_words = [next((w.replace(n, s) for n, s in ALIGN.items() if n in w), w) for w in words]
    best = None
    for attempt in range(TRIES):
        torch.manual_seed(attempt)
        parts = [audio for _, _, audio in pipeline(line, voice=voice, speed=SPEED) if audio is not None]
        sound = torch.cat(parts).detach().cpu().float()
        sure, times, text = ear.listen(sound, 24000, align_words)
        if best is None or sure > best[0]:
            best = (sure, sound, times, text)
        if sure >= SURE:
            break
    sure, sound, times, text = best
    print(f"    {sure:.2f} heard: {text}", flush=True)
    # A breath before and after, a soft end, and the same loudness for every line.
    start = max(0.0, times[0][0] - 0.15)
    end = min(len(sound) / 24000, times[-1][1] + 0.45)
    sound = sound[int(start * 24000) : int(end * 24000)].clone()
    fade = int(0.1 * 24000)
    sound[-fade:] *= torch.linspace(1, 0, fade)
    sound *= min(0.09 / sound.pow(2).mean().sqrt().item(), 0.95 / sound.abs().max().item())
    return sound.numpy(), [(w, a - start, b - start) for w, (a, b) in zip(words, times)]


def main():
    pipeline = ear = None
    for lesson, (namespace, source, name) in LESSONS.items():
        if len(sys.argv) > 1 and lesson not in sys.argv[1:]:
            continue
        text = source.read_text(encoding="utf-8")
        # Each line may name a speaker; the narrator speaks lines that name no one.
        lines = []
        for block in re.finditer(r'Line \{([^}]*)\}', text, re.DOTALL):
            body = block.group(1)
            english = re.search(r'english: "([^"]*)"', body)
            if not english:
                continue
            speaker = re.search(r'speaker: "([^"]*)"', body)
            lines.append((english.group(1), speaker.group(1) if speaker else "narrator"))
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
        for n, (line, speaker) in enumerate(lines, 1):
            voice = VOICES.get(speaker, VOICES["narrator"])
            key = hashlib.sha256(json.dumps([voice, SPEED, LEXICON, line]).encode()).hexdigest()
            file = out / f"{n}.mp3"
            if known.get(str(n), {}).get("key") != key or not file.exists():
                if pipeline is None:
                    pipeline = KPipeline(lang_code="a")
                    apply_lexicon(pipeline)
                    ear = Ear()
                print(f"{lesson} {n} ({speaker}/{voice}): {line}", flush=True)
                sound, words = speak(pipeline, ear, line, voice)
                sf.write(file, sound, 24000)
                known[str(n)] = {"key": key, "words": words}
                notes.write_text(json.dumps(known))
            code.append("        [")
            code += [f'            aarya.rig.Spoken {{ text: "{w}", from: {a:.3f}, until: {b:.3f} }},' for w, a, b in known[str(n)]["words"]]
            code.append("        ],")
        code += ["    ]", "}", ""]
        source.with_name(f"{name}.blood").write_text("\n".join(code), encoding="utf-8", newline="\n")


if __name__ == "__main__":
    main()
