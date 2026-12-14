"""Measured word timings: script words matched to the words Whisper heard; missed words placed between neighbours."""
import os
import sys

sys.path.insert(0, os.path.abspath("."))
from src.services.word_align import align_words, norm  # noqa: E402


def test_matched_words_take_the_heard_times_and_gaps_are_filled_in_order():
    script = ["Thirty", "plus", "five,", "times", "four."]
    heard = [("thirty", 0.0, 0.4), ("plus", 0.5, 0.8), ("times", 1.6, 1.9), ("four", 2.0, 2.4)]   # "five" was not heard
    times, matched = align_words(script, heard, 2.4)
    assert times[0] == (0.0, 0.4) and times[3] == (1.6, 1.9)
    assert 0.8 <= times[2][0] < times[2][1] <= 1.6            # the missed word sits between its neighbours
    assert all(b[0] >= a[1] - 1e-9 for a, b in zip(times, times[1:]))   # never overlapping, always in order
    assert abs(matched - 0.8) < 1e-9


def test_hindi_words_compare_with_their_vowel_signs():
    assert norm("प्रकाश,") == "प्रकाश" and norm("Light!") == "light"


def test_timings_never_run_past_the_audio():
    times, _ = align_words(["a", "b", "c", "d"], [("a", 0.0, 2.9)], 3.0)
    assert times[-1][1] <= 3.0 + 1e-6
