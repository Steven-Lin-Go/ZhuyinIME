import math

import pytest

from tools.build_dict import build_entries, POLYPHONE_WEIGHTS, VARIANT_PENALTY
from zhuyinime.engine.dictionary import Dictionary


BASE = """\
今 ㄐㄧㄣ jin rup big5
天 ㄊㄧㄢ tian wu0 big5
的 ㄉㄜ˙ de5 2k7 big5
的 ㄉㄧˋ di4 2u4 big5
地 ㄉㄧˋ di4 2u4 big5
罕 ㄏㄢˇ han3 c03 utf8
"""
MAPPINGS = """\
今天 ㄐㄧㄣ ㄊㄧㄢ
一丁不識 ㄧ ㄉㄧㄥ ㄅㄨˊ ㄕˋ
一丁不識 ㄧ ㄉㄧㄥ ㄅㄨˋ ㄕˋ
"""
OCC = """\
今 50
天 100
今天 200
的 600
地 100
一丁不識 50
"""
H1 = "的 ㄉㄜ˙\n"


@pytest.fixture
def entries():
    return build_entries(BASE, MAPPINGS, OCC, [H1, "", ""])


def total():
    return 50 + 100 + 200 + 600 + 100 + 50


def test_phrase_score_is_log_probability(entries):
    (word, score), = entries["ㄐㄧㄣ-ㄊㄧㄢ"]
    assert word == "今天"
    assert score == pytest.approx(math.log(201 / total()))


def test_single_char(entries):
    assert entries["ㄐㄧㄣ"] == [("今", pytest.approx(math.log(51 / total())))]


def test_primary_heterophony_reading_gets_full_count(entries):
    assert entries["ㄉㄜ˙"][0][1] == pytest.approx(math.log(601 / total()))


def test_secondary_reading_is_discounted(entries):
    words = dict(entries["ㄉㄧˋ"])
    other = POLYPHONE_WEIGHTS[-1]
    assert words["的"] == pytest.approx(math.log((600 * other + 1) / total()))
    # 「地」的本音要排在「的」的破音前面
    assert entries["ㄉㄧˋ"][0][0] == "地"


def test_multiple_phrase_readings_split_count(entries):
    a = dict(entries["ㄧ-ㄉㄧㄥ-ㄅㄨˊ-ㄕˋ"])["一丁不識"]
    b = dict(entries["ㄧ-ㄉㄧㄥ-ㄅㄨˋ-ㄕˋ"])["一丁不識"]
    assert a == b == pytest.approx(math.log((25 + 1) / total()))


def test_unseen_word_gets_floor_score(entries):
    assert entries["ㄏㄢˇ"] == [("罕", pytest.approx(math.log(1 / total())))]


def test_candidates_sorted_by_score(entries):
    scores = [s for _, s in entries["ㄉㄧˋ"]]
    assert scores == sorted(scores, reverse=True)


VARIANT_BASE = """\
這 ㄓㄜˋ zhe4 5k4 big5
個 ㄍㄜˋ ge4 ek4 big5
個 ㄍㄜ˙ ge5 ek7 big5
一 ㄧ yi1 u big5
不 ㄅㄨˋ bu4 1j4 big5
是 ㄕˋ shi4 g4 big5
"""
VARIANT_MAPPINGS = """\
這個 ㄓㄜˋ ㄍㄜ˙
一下 ㄧ ㄒㄧㄚˋ
不是 ㄅㄨˊ ㄕˋ
"""
VARIANT_OCC = "這個 100\n一下 100\n不是 100\n"


@pytest.fixture
def variants():
    return build_entries(VARIANT_BASE, VARIANT_MAPPINGS, VARIANT_OCC, ["", "", ""])


def test_neutral_tone_in_phrase_accepts_char_reading(variants):
    canonical = dict(variants["ㄓㄜˋ-ㄍㄜ˙"])["這個"]
    variant = dict(variants["ㄓㄜˋ-ㄍㄜˋ"])["這個"]
    assert variant == pytest.approx(canonical + VARIANT_PENALTY)


def test_yi_and_bu_accept_all_sandhi_tones(variants):
    for r in ("ㄧ", "ㄧˊ", "ㄧˋ"):
        assert "一下" in dict(variants[f"{r}-ㄒㄧㄚˋ"])
    for r in ("ㄅㄨˊ", "ㄅㄨˋ"):
        assert "不是" in dict(variants[f"{r}-ㄕˋ"])


def test_single_char_readings_have_no_variants(variants):
    assert "ㄧˊ" not in variants
    assert "ㄕ˙" not in variants


def test_dictionary_roundtrip(entries, tmp_path):
    path = tmp_path / "dict.bin"
    Dictionary(entries).save(path)
    d = Dictionary.load(path)
    assert d.lookup(["ㄐㄧㄣ", "ㄊㄧㄢ"]) == entries["ㄐㄧㄣ-ㄊㄧㄢ"]
    assert d.lookup(["ㄅㄚ"]) == []
    assert d.max_syllables == 4
