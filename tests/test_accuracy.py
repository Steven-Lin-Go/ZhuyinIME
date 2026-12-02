import math

import pytest

from tools.accuracy import annotate, evaluate, parse_corpus_line
from zhuyinime.engine.dictionary import Dictionary

L = math.log


@pytest.fixture
def d():
    return Dictionary({
        "ㄐㄧㄣ": [("今", L(0.01)), ("金", L(0.008))],
        "ㄊㄧㄢ": [("天", L(0.02))],
        "ㄑㄧˋ": [("氣", L(0.01)), ("器", L(0.009))],
        "ㄐㄧㄣ-ㄊㄧㄢ": [("今天", L(0.005))],
        "ㄊㄧㄢ-ㄑㄧˋ": [("天氣", L(0.004))],
        "ㄏㄤˊ": [("行", L(0.001))],
        "ㄒㄧㄥˊ": [("行", L(0.01))],
        "ㄧㄣˊ": [("銀", L(0.001))],
        "ㄧㄣˊ-ㄏㄤˊ": [("銀行", L(0.003))],
    })


def test_annotate_uses_phrase_reading_for_polyphones(d):
    assert annotate(d, "銀行") == ["ㄧㄣˊ", "ㄏㄤˊ"]
    assert annotate(d, "行") == ["ㄒㄧㄥˊ"]


def test_annotate_sentence(d):
    assert annotate(d, "今天天氣") == ["ㄐㄧㄣ", "ㄊㄧㄢ", "ㄊㄧㄢ", "ㄑㄧˋ"]


def test_annotate_unknown_char_returns_none(d):
    assert annotate(d, "今X") is None


def test_parse_line_plain_text():
    assert parse_corpus_line("今天天氣\n") == ("今天天氣", None)


def test_parse_line_with_explicit_readings():
    assert parse_corpus_line("行\tㄏㄤˊ") == ("行", ["ㄏㄤˊ"])


def test_parse_line_skips_comments_and_blank():
    assert parse_corpus_line("# 註解") is None
    assert parse_corpus_line("   ") is None


def test_evaluate_counts_sentences_and_chars(d):
    result = evaluate(d, [("今天天氣", None), ("金", ["ㄐㄧㄣ"])])
    assert result.sentences == 2
    assert result.sentence_correct == 1  # 「金」會被轉成「今」
    assert result.chars == 5
    assert result.char_correct == 4
    assert [f.expected for f in result.failures] == ["金"]
