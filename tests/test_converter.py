import math

import pytest

from zhuyinime.engine.converter import convert, Segment
from zhuyinime.engine.dictionary import Dictionary
from zhuyinime.engine.syllable import keys_to_readings

L = math.log


@pytest.fixture
def d():
    return Dictionary({
        "ㄐㄧㄣ": [("今", L(0.01)), ("金", L(0.008))],
        "ㄊㄧㄢ": [("天", L(0.02)), ("添", L(0.001))],
        "ㄑㄧˋ": [("氣", L(0.01)), ("器", L(0.009))],
        "ㄐㄧㄣ-ㄊㄧㄢ": [("今天", L(0.005))],
        "ㄊㄧㄢ-ㄑㄧˋ": [("天氣", L(0.004))],
        "ㄑㄧˋ-ㄕˋ": [("汽水", L(0.0001))],
    })


def words(segments):
    return [s.word for s in segments]


def test_empty_input(d):
    assert convert(d, []) == []


def test_single_syllable_picks_best(d):
    assert convert(d, ["ㄐㄧㄣ"]) == [Segment(0, 1, "今")]


def test_sentence_prefers_phrases(d):
    r = ["ㄐㄧㄣ", "ㄊㄧㄢ", "ㄊㄧㄢ", "ㄑㄧˋ"]
    assert words(convert(d, r)) == ["今天", "天氣"]


def test_segments_cover_all_syllables(d):
    segs = convert(d, ["ㄐㄧㄣ", "ㄊㄧㄢ", "ㄊㄧㄢ", "ㄑㄧˋ"])
    assert [(s.start, s.end) for s in segs] == [(0, 2), (2, 4)]


def test_unknown_syllable_falls_back_to_reading(d):
    assert words(convert(d, ["ㄅㄚ"])) == ["ㄅㄚ"]


def test_lock_forces_word(d):
    r = ["ㄐㄧㄣ", "ㄊㄧㄢ", "ㄊㄧㄢ", "ㄑㄧˋ"]
    segs = convert(d, r, locks=[Segment(0, 1, "金")])
    assert words(segs) == ["金", "天", "天氣"]


def test_lock_blocks_overlapping_phrases(d):
    r = ["ㄐㄧㄣ", "ㄊㄧㄢ", "ㄊㄧㄢ", "ㄑㄧˋ"]
    segs = convert(d, r, locks=[Segment(3, 4, "器")])
    assert words(segs) == ["今天", "天", "器"]


class Boost:
    """把指定詞的分數往上加，模擬使用者學習。"""

    def __init__(self, word=None, bigram=None):
        self.word, self.bigram = word, bigram

    def unigram_bonus(self, reading, word):
        return 10.0 if word == self.word else 0.0

    def bigram_bonus(self, prev, word):
        return 10.0 if (prev, word) == self.bigram else 0.0


def test_scorer_unigram_bonus(d):
    assert words(convert(d, ["ㄐㄧㄣ"], scorer=Boost(word="金"))) == ["金"]


def test_scorer_bigram_bonus(d):
    r = ["ㄐㄧㄣ", "ㄊㄧㄢ"]
    segs = convert(d, r, scorer=Boost(bigram=("金", "添")))
    assert words(segs) == ["金", "添"]


def test_keys_to_readings():
    assert keys_to_readings("rup wu0 wu0 fu4") == ["ㄐㄧㄣ", "ㄊㄧㄢ", "ㄊㄧㄢ", "ㄑㄧˋ"]


def test_keys_to_readings_ignores_trailing_incomplete():
    assert keys_to_readings("rup wu") == ["ㄐㄧㄣ"]
