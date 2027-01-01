"""What a lesson's voice says, and how it says it.

Every line goes through `spoken` before Kokoro speaks it, whole and in one call, so that the voice's own prosody
and punctuation make its pauses. It reads symbols, numbers and abbreviations as words and respells the names in
pronunciations.json. The words on screen are never changed here.

Kokoro reads a word written as `[word](/phonemes/)` with the phonemes given, in Kokoro's alphabet (see the
Kokoro README: `A` is the vowel of "day", `O` of "go", `W` of "now", `ɡ` is the g of "go"). Names in the
dictionary are written that way, with a plural or possessive `s` carried over.
"""

import json
import math
import re
import unicodedata
from pathlib import Path

PRONUNCIATIONS: dict[str, str] = json.loads(Path(__file__).with_name("pronunciations.json").read_text(encoding="utf-8"))

ABBREVIATIONS = {
    "mr.": "Mister",
    "mrs.": "Missus",
    "dr.": "Doctor",
    "st.": "Saint",
    "vs.": "versus",
    "etc.": "et cetera",
    "e.g.": "for example",
    "i.e.": "that is",
}

# How fast a line is said, as a multiple of the lesson's speed, by the mood the line names. Kokoro has no
# emotional voices, so speed is the only lever: slower for what is still or grieving, quicker for what is glad or urgent.
MOODS = {
    "plain": 1.0,
    "calm": 0.94,
    "tender": 0.9,
    "awed": 0.88,
    "sorrowful": 0.86,
    "joyful": 1.06,
    "urgent": 1.1,
}
# Word gaps longer than this are reported, unless the word before ends a sentence or a clause.
GAP = 0.6
PUNCTUATED_GAP = 1.0

_CURLY = str.maketrans({"“": '"', "”": '"', "‘": "'", "’": "'"})
_ABBREVIATION = re.compile(r"(?<!\w)(" + "|".join(map(re.escape, ABBREVIATIONS)) + ")", re.IGNORECASE)
_DIGITS = re.compile(r"[0-9]+")
_ONES = "zero one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen seventeen eighteen nineteen".split()
_TENS = "_ _ twenty thirty forty fifty sixty seventy eighty ninety".split()

# Longest names first, so that "Devadaha" is never read as "Deva" and then "daha". A space in a name matches any run of spaces.
_NAME = re.compile(
    r"(?<!\w)("
    + "|".join(r"\s+".join(map(re.escape, name.split())) for name in sorted(PRONUNCIATIONS, key=len, reverse=True))
    + r")((?:'s|es|s)?)(?!\w)",
    re.IGNORECASE,
)
_SPELLING = {" ".join(name.lower().split()): phonemes for name, phonemes in PRONUNCIATIONS.items()}


def number_words(n: int) -> str:
    if n < 20:
        return _ONES[n]
    if n < 100:
        return _TENS[n // 10] + ("" if n % 10 == 0 else " " + _ONES[n % 10])
    if n < 1000:
        return _ONES[n // 100] + " hundred" + ("" if n % 100 == 0 else " " + number_words(n % 100))
    if n < 1_000_000:
        return number_words(n // 1000) + " thousand" + ("" if n % 1000 == 0 else " " + number_words(n % 1000))
    return " ".join(_ONES[int(d)] for d in str(n))


def ascii(word: str) -> str:
    """The word without its accents, for the speech recogniser that fallback timing listens to."""
    return unicodedata.normalize("NFKD", word).encode("ascii", "ignore").decode()


def _plural(phonemes: str) -> str:
    """How an s after a name is said: after a hiss "iz", after a hard consonant "s", else "z"."""
    if phonemes[-1] in "szʃʒʧʤ":
        return "ᵻz"
    if phonemes[-1] in "ptkfθ":
        return "s"
    return "z"


def _respell(match: re.Match[str]) -> str:
    name, ending = match.group(1), match.group(2)
    phonemes = _SPELLING[" ".join(name.lower().split())]
    if ending:
        phonemes += _plural(phonemes)
    return f"[{name}{ending}](/{phonemes}/)"


def _clean(text: str) -> str:
    """Keeps letters, numbers and the marks a voice pauses at; every other symbol or emoji becomes a space."""
    out = []
    for c in text:
        keep = unicodedata.category(c)[0] in "LMN" or c.isspace() or c in ".,;:?!'\"…-"
        out.append(c if keep else " ")
    return "".join(out)


def normalise(text: str) -> str:
    """The line as words to say: no symbols, numbers as words, abbreviations spelled out."""
    text = text.translate(_CURLY)
    text = re.sub(r"\.{3,}", "…", text)
    text = re.sub(r"\s*[—–]\s*", ", ", text)
    text = _ABBREVIATION.sub(lambda m: ABBREVIATIONS[m.group(1).lower()], text)
    text = text.replace("&", " and ").replace("%", " percent")
    text = _DIGITS.sub(lambda m: number_words(int(m.group())), text)
    return " ".join(_clean(text).split())


def spoken(line: str) -> str:
    """The whole line as Kokoro reads it: names respelled, everything else left to the voice."""
    return _NAME.sub(_respell, normalise(line))


def _letters(text: str) -> str:
    return "".join(c for c in text.lower() if c.isalnum())


def align(words: list[str], tokens: list[tuple[str, float | None, float | None]]) -> list[tuple[float, float]] | None:
    """When each displayed word is said, from the voice's own token times (text, from, until) in seconds.

    A word is the run of tokens whose letters spell it. Tokens with no letters, such as punctuation, take no time.
    None when the tokens do not spell the words or a spoken token has no time, so the words must be listened for.
    """
    spoken_tokens = [t for t in tokens if _letters(t[0])]
    times: list[tuple[float, float]] = []
    at = 0
    last = 0.0
    for word in words:
        key = _letters(normalise(word))
        if not key:
            times.append((last, last))
            continue
        got = ""
        start = end = None
        while len(got) < len(key):
            if at >= len(spoken_tokens):
                return None
            text, a, b = spoken_tokens[at]
            at += 1
            if a is None or b is None or not key.startswith(got + _letters(text)):
                return None
            if start is None:
                start = a
            got += _letters(text)
            end = b
        times.append((start, end))
        last = end
    return times if at == len(spoken_tokens) else None


def gaps(words: list[str], times: list[tuple[float, float]]) -> list[str]:
    """Warnings for each silence between two words that is longer than a voice should leave there."""
    out = []
    for i in range(len(words) - 1):
        gap = times[i + 1][0] - times[i][1]
        punctuated = words[i].rstrip("\"'”’)")[-1:] in ".,;:?!…"
        if gap > (PUNCTUATED_GAP if punctuated else GAP):
            out.append(f"{gap:.2f}s gap after '{words[i]}' before '{words[i + 1]}'")
    return out



# Lips: one letter per 1/50 s, read from Kokoro's own durations. Kokoro gives a frame count (40 per second) for
# each phoneme character, spaces included, plus one frame for the start and one for the end. Kokoro's
# `join_timestamps` places every word 3 frames before its sound, and the same shift is used here.
LIPS_RATE = 50
FRAME = 1 / 40
JOIN_SHIFT = 3 * FRAME
SPACE_PAUSE = 0.06
MIN_PLOSIVE = 3

_SOUND = {
    "p": "p", "b": "p", "m": "p",
    "f": "f", "v": "f",
    "t": "t", "d": "t", "n": "t", "l": "t", "θ": "t", "ð": "t", "ɾ": "t", "ɫ": "t",
    "s": "s", "z": "s",
    "ʃ": "c", "ʒ": "c", "ʧ": "c", "ʤ": "c",
    "k": "k", "g": "k", "ɡ": "k", "ŋ": "k", "h": "k",
    "r": "r", "ɹ": "r", "ɻ": "r",
    "w": "w", "u": "w", "ʊ": "w",
    "o": "o", "ɔ": "o",
    "a": "a", "ɑ": "a", "æ": "a", "ʌ": "a",
    "e": "e", "ə": "e", "ɛ": "e", "ɜ": "e", "ɚ": "e", "ɝ": "e", "ᵻ": "e",
    "i": "i", "ɪ": "i", "j": "i",
}
_DIPHTHONG = {"A": "ei", "I": "ai", "O": "ow", "W": "aw", "Y": "oi"}
_MARKS = set("ˈˌːʰʲ")


def _segments(ps: str, durations: list[int]) -> list[tuple[float, float, str]]:
    """(start, end, letter) in seconds from the start of one Kokoro result, joined as Kokoro joins words."""
    if len(durations) != len(ps) + 2:
        raise ValueError(f"Kokoro gave {len(durations)} durations for {len(ps)} phonemes: {ps!r}")
    segs: list[tuple[float, float, str]] = []
    at = durations[0] * FRAME
    for k, ch in enumerate(ps):
        start = at
        end = at = start + durations[k + 1] * FRAME
        if ch in _DIPHTHONG:
            mid = (start + end) / 2
            first, second = _DIPHTHONG[ch]
            segs += [(start, mid, _SOUND[first]), (mid, end, _SOUND[second])]
        elif ch in _MARKS:
            segs.append((start, end, ""))
        elif ch in _SOUND:
            segs.append((start, end, _SOUND[ch]))
        elif ch == " " and end - start < SPACE_PAUSE and segs:
            segs.append((start, end, segs[-1][2]))
        else:
            segs.append((start, end, "x"))
    # Marks have no mouth: they lengthen the sound before them, or the one after them at the start.
    out: list[tuple[float, float, str]] = []
    for s, e, letter in segs:
        if letter:
            out.append((s, e, letter))
        elif out:
            out[-1] = (out[-1][0], e, out[-1][2])
        else:
            out.append((s, e, "x"))
    return out


def lips(pieces: list[tuple[str, list[int], float]], start: float, seconds: float) -> str:
    """The lip letters of a trimmed line, one per 1/50 s, `ceil(seconds * 50)` long.

    `pieces` are the Kokoro results as (phonemes, pred_dur, at): `at` is where that result's sound begins in the
    whole recording, and `start` is where the trimmed line begins in that recording.
    """
    count = math.ceil(seconds * LIPS_RATE)
    slots = ["x"] * count
    for ps, durations, at in pieces:
        for s, e, letter in _segments(ps, durations):
            lo = at + s - JOIN_SHIFT - start
            hi = at + e - JOIN_SHIFT - start
            for i in range(max(0, math.ceil(lo * LIPS_RATE - 0.5)), min(count, math.ceil(hi * LIPS_RATE - 0.5))):
                slots[i] = letter
    # Every closure (m, b, p) holds at least MIN_PLOSIVE slots, taken from the sounds beside it.
    i = 0
    while i < count:
        if slots[i] != "p":
            i += 1
            continue
        j = i
        while j < count and slots[j] == "p":
            j += 1
        while j - i < MIN_PLOSIVE:
            if i > 0:
                i -= 1
                slots[i] = "p"
            elif j < count:
                slots[j] = "p"
                j += 1
            else:
                break
        i = j
    return "".join(slots)
