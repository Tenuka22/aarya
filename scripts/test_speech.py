"""Tests for speech.py: run with `python -m unittest discover -s scripts`."""

import unittest

import speech


def respelled(line: str) -> str:
    return speech.spoken(line)


class Names(unittest.TestCase):
    def test_whole_words_only(self):
        self.assertEqual(respelled("A buddhist monk"), "A buddhist monk")

    def test_case_insensitive(self):
        self.assertIn("[buddha](/bˈʊdə/)", respelled("the buddha sat"))

    def test_possessive_keeps_its_s(self):
        self.assertIn("[Suddhodana's](/sˌʊdˈOdənəz/)", respelled("Suddhodana's son"))

    def test_plural_after_voiced_and_hard_sounds(self):
        self.assertIn("[Buddhas](/bˈʊdəz/)", respelled("Buddhas are born"))
        self.assertIn("[devas](/dˈAvəz/)", respelled("the devas"))

    def test_longest_name_first(self):
        text = respelled("born in Devadaha")
        self.assertIn("[Devadaha](/dˌɛvədˈɑhə/)", text)
        self.assertNotIn("[Deva]", text)

    def test_multi_word_name_across_spaces(self):
        self.assertIn("[Maha Maya](/mˌɑhəmˈɑjə/)", respelled("Queen  Maha   Maya rests"))


class WholeLine(unittest.TestCase):
    def test_line_keeps_its_punctuation_for_the_voice(self):
        self.assertEqual(respelled("Yes, no; maybe. Why? Go!"), "Yes, no; maybe. Why? Go!")

    def test_dashes_become_commas_and_ellipsis_is_one_mark(self):
        self.assertEqual(respelled("Wait... and go — now"), "Wait… and go, now")

    def test_no_pause_table_is_left(self):
        self.assertFalse(hasattr(speech, "PAUSE"))
        self.assertFalse(hasattr(speech, "clauses"))

    def test_moods_have_a_plain_pace(self):
        self.assertEqual(speech.MOODS["plain"], 1.0)
        self.assertTrue(all(0.5 < m < 1.3 for m in speech.MOODS.values()))


class Normalise(unittest.TestCase):
    def test_numbers_abbreviations_and_symbols(self):
        self.assertEqual(
            speech.normalise("Mr. Smith has 21 cats & 50% fun 🙂 (see #3)"),
            "Mister Smith has twenty one cats and fifty percent fun see three",
        )

    def test_curly_quotes_and_apostrophes_match_names(self):
        self.assertIn("[Siddhartha's](/sɪdˈɑɹtəz/)", respelled("Siddhartha’s"))


class Timing(unittest.TestCase):
    def test_words_take_the_times_of_their_tokens(self):
        tokens = [("Hello", 0.0, 0.3), (",", 0.3, 0.3), ("world", 0.5, 0.9)]
        self.assertEqual(speech.align(["Hello,", "world"], tokens), [(0.0, 0.3), (0.5, 0.9)])

    def test_a_word_split_into_tokens_spans_them(self):
        tokens = [("Sid", 0.0, 0.2), ("dhartha", 0.2, 0.6)]
        self.assertEqual(speech.align(["Siddhartha"], tokens), [(0.0, 0.6)])

    def test_tokens_that_do_not_spell_the_words_are_refused(self):
        self.assertIsNone(speech.align(["cat"], [("dog", 0.0, 0.3)]))

    def test_a_spoken_token_without_a_time_is_refused(self):
        self.assertIsNone(speech.align(["cat"], [("cat", None, None)]))

    def test_leftover_spoken_tokens_are_refused(self):
        self.assertIsNone(speech.align(["cat"], [("cat", 0.0, 0.3), ("dog", 0.3, 0.6)]))

    def test_long_silence_after_a_word_is_reported(self):
        self.assertEqual(len(speech.gaps(["one", "two"], [(0.0, 0.1), (1.0, 1.2)])), 1)

    def test_silence_after_a_clause_may_be_longer(self):
        self.assertEqual(speech.gaps(["one,", "two"], [(0.0, 0.1), (0.9, 1.2)]), [])


class Display(unittest.TestCase):
    def test_ascii_form_for_the_recogniser(self):
        self.assertEqual(speech.ascii("Mahāmāyā"), "Mahamaya")
        self.assertEqual(speech.ascii("Jambudīpa"), "Jambudipa")


class Lips(unittest.TestCase):
    def test_a_closure_holds_at_least_three_letters(self):
        # A very short m between two vowels still closes the lips for 60 ms.
        letters = speech.lips([("ʌmʌ", [2, 4, 1, 4, 2], 0.0)], 0.0, 0.3)
        self.assertGreaterEqual(letters.count("p"), 3)
        self.assertIn("p" * 3, letters)

    def test_a_diphthong_is_two_sounds_in_order(self):
        letters = speech.lips([("A", [2, 8, 2], 0.0)], 0.0, 0.25)
        first = letters.index("i")
        self.assertIn("e", letters[:first])
        self.assertTrue(set(letters[first:]) <= {"i", "x"})

    def test_the_join_shift_moves_sounds_before_the_start(self):
        # Kokoro places a word 3 frames before its sound: the first letter is at 0.075 s, not at the BOS.
        letters = speech.lips([("p", [4, 8, 4], 0.0)], 0.0, 0.3)
        self.assertEqual(letters.index("p"), 1)

    def test_the_line_is_as_long_as_the_trimmed_sound(self):
        letters = speech.lips([("mʌm", [2, 4, 4, 4, 2], 0.0)], 0.0, 0.3)
        self.assertEqual(len(letters), 15)

    def test_a_result_after_the_first_is_placed_by_its_offset(self):
        letters = speech.lips([("p", [4, 8, 4], 0.0), ("p", [4, 8, 4], 0.5)], 0.0, 0.8)
        self.assertEqual(letters[26], "p")

    def test_missing_durations_fail_loudly(self):
        with self.assertRaises(ValueError):
            speech.lips([("pa", [1, 2], 0.0)], 0.0, 0.1)


if __name__ == "__main__":
    unittest.main()
