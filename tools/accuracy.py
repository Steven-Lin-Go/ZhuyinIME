"""選字準確率測試。

語料檔（tests/corpus/*.txt）一列一句：
    今天天氣很好              ← 讀音由詞庫自動標注
    行\tㄏㄤˊ                 ← 也可以用 Tab 後面接空白分隔的讀音，手動指定
    # 開頭是註解

用法：python -m tools.accuracy [語料資料夾或檔案 ...]
"""

import glob
import os
import sys
from collections import defaultdict
from typing import List, NamedTuple, Optional

from zhuyinime.engine.converter import convert

DEFAULT_DICT = os.path.join("zhuyinime", "data", "dict.bin")
DEFAULT_CORPUS = os.path.join("tests", "corpus")


class Failure(NamedTuple):
    expected: str
    actual: str
    readings: List[str]


class Result(NamedTuple):
    sentences: int
    sentence_correct: int
    chars: int
    char_correct: int
    failures: List[Failure]
    skipped: List[str]


_reverse_cache = {}


def _reverse_index(dictionary):
    """詞 → (最佳讀音清單, 分數)。"""
    idx = _reverse_cache.get(id(dictionary))
    if idx is None:
        idx = {}
        for reading, cands in dictionary.items():
            for word, score in cands:
                if word not in idx or score > idx[word][1]:
                    idx[word] = (reading.split("-"), score)
        _reverse_cache[id(dictionary)] = idx
    return idx


def annotate(dictionary, text) -> Optional[List[str]]:
    """把文字切成詞庫中的詞（分數總和最大），回傳讀音；有詞庫沒有的字則回傳 None。"""
    idx = _reverse_index(dictionary)
    n = len(text)
    best = [None] * (n + 1)  # (分數, 讀音清單)
    best[0] = (0.0, [])
    for i in range(n):
        if best[i] is None:
            continue
        for j in range(i + 1, min(n, i + dictionary.max_syllables) + 1):
            hit = idx.get(text[i:j])
            if hit is None or len(hit[0]) != j - i:
                continue
            s = best[i][0] + hit[1]
            if best[j] is None or s > best[j][0]:
                best[j] = (s, best[i][1] + hit[0])
    return best[n][1] if best[n] else None


def parse_corpus_line(line):
    line = line.rstrip("\r\n")
    if not line.strip() or line.lstrip().startswith("#"):
        return None
    if "\t" in line:
        text, readings = line.split("\t", 1)
        return text.strip(), readings.split()
    return line.strip(), None


def evaluate(dictionary, samples, scorer=None) -> Result:
    sent_ok = chars = char_ok = 0
    failures, skipped = [], []
    total = 0
    for text, readings in samples:
        if readings is None:
            readings = annotate(dictionary, text)
        if readings is None or len(readings) != len(text):
            skipped.append(text)
            continue
        total += 1
        actual = "".join(s.word for s in convert(dictionary, readings, scorer=scorer))
        chars += len(text)
        char_ok += sum(a == b for a, b in zip(actual, text))
        if actual == text:
            sent_ok += 1
        else:
            failures.append(Failure(text, actual, readings))
    return Result(total, sent_ok, chars, char_ok, failures, skipped)


def load_samples(paths):
    files = []
    for p in paths:
        files += sorted(glob.glob(os.path.join(p, "*.txt"))) if os.path.isdir(p) else [p]
    samples = []
    for f in files:
        with open(f, encoding="utf-8") as fh:
            samples += [s for s in map(parse_corpus_line, fh) if s]
    return samples


def main(argv):
    from zhuyinime.engine.dictionary import Dictionary

    dictionary = Dictionary.load(DEFAULT_DICT)
    r = evaluate(dictionary, load_samples(argv or [DEFAULT_CORPUS]))
    for f in r.failures:
        print(f"✗ 預期 {f.expected}\n  實際 {f.actual}\n  讀音 {' '.join(f.readings)}")
    for s in r.skipped:
        print(f"- 略過（無法標注讀音）：{s}")
    if r.sentences:
        print(f"\n整句正確率：{r.sentence_correct}/{r.sentences} = "
              f"{r.sentence_correct / r.sentences:.1%}")
        print(f"單字正確率：{r.char_correct}/{r.chars} = {r.char_correct / r.chars:.1%}")


if __name__ == "__main__":
    main(sys.argv[1:])
