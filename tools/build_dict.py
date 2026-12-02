"""把 McBopomofo（MIT 授權）的原始詞庫轉成 zhuyinime/data/dict.bin。

用法（在專案根目錄）：
    python -m tools.build_dict [McBopomofo 的 Source/Data 資料夾]
"""

import itertools
import math
import os
import sys
from collections import defaultdict

# 破音字讀音權重：heterophony1/2/3 清單中的讀音，以及其他讀音
POLYPHONE_WEIGHTS = (1.0, 0.3, 0.1, 0.02)

# 口語異讀（例如「這個」打成 ㄓㄜˋ ㄍㄜˋ）的分數扣減，讓標準讀音排前面
VARIANT_PENALTY = math.log(0.5)
MAX_VARIANTS = 8
SANDHI = {"一": ("ㄧ", "ㄧˊ", "ㄧˋ"), "不": ("ㄅㄨˋ", "ㄅㄨˊ")}

DEFAULT_SRC = os.path.join("data_src", "McBopomofo", "Source", "Data")
DEFAULT_OUT = os.path.join("zhuyinime", "data", "dict.bin")


def _lines(text):
    for line in text.splitlines():
        line = line.strip()
        if line and not line.startswith("#"):
            yield line.split()


def build_entries(base_text, mappings_text, occ_text, heterophony_texts):
    counts = {}
    for fields in _lines(occ_text):
        if len(fields) == 2:
            counts[fields[0]] = int(fields[1])
    total = sum(counts.values())

    # 破音字的讀音排名：char -> {reading: rank}
    ranks = defaultdict(dict)
    for rank, text in enumerate(heterophony_texts):
        for fields in _lines(text):
            if len(fields) >= 2:
                ranks[fields[0]].setdefault(fields[1], rank)

    # 每個詞的所有讀音（保持原始順序、去重）
    readings = defaultdict(list)
    for fields in _lines(base_text):
        char, reading = fields[0], fields[1]
        if reading not in readings[char]:
            readings[char].append(reading)
    for fields in _lines(mappings_text):
        word, reading = fields[0], "-".join(fields[1:])
        if reading not in readings[word]:
            readings[word].append(reading)

    char_readings = {
        w: rs for w, rs in readings.items() if len(w) == 1
    }

    scored = defaultdict(dict)  # reading -> {word: score}
    for word, word_readings in readings.items():
        count = counts.get(word, 0)
        n = len(word_readings)
        for reading in word_readings:
            if n == 1:
                share = count
            elif word in ranks:
                rank = ranks[word].get(reading, len(POLYPHONE_WEIGHTS) - 1)
                share = count * POLYPHONE_WEIGHTS[rank]
            else:
                share = count / n
            scored[reading][word] = math.log((share + 1) / total)

    for word, word_readings in readings.items():
        for reading in word_readings:
            score = scored[reading][word] + VARIANT_PENALTY
            for variant in _variants(word, reading, char_readings):
                if variant in word_readings:
                    continue
                if score > scored[variant].get(word, -math.inf):
                    scored[variant][word] = score

    return {
        reading: sorted(words.items(), key=lambda ws: -ws[1])
        for reading, words in scored.items()
    }


def _variants(word, reading, char_readings):
    """多字詞的口語異讀：輕聲字可用該字的本音；「一」「不」可用任何變調。"""
    syllables = reading.split("-")
    if len(syllables) < 2 or len(syllables) != len(word):
        return []
    options = []
    for char, syl in zip(word, syllables):
        alts = [syl]
        if char in SANDHI:
            alts += [s for s in SANDHI[char] if s not in alts]
        if syl.endswith("˙"):
            alts += [s for s in char_readings.get(char, []) if s not in alts]
        options.append(alts)
    result = []
    for combo in itertools.product(*options):
        if len(result) >= MAX_VARIANTS:
            break
        variant = "-".join(combo)
        if variant != reading:
            result.append(variant)
    return result


def _read(path):
    with open(path, encoding="utf-8") as f:
        return f.read()


def main(src=DEFAULT_SRC, out=DEFAULT_OUT):
    from zhuyinime.engine.dictionary import Dictionary

    entries = build_entries(
        _read(os.path.join(src, "BPMFBase.txt")),
        _read(os.path.join(src, "BPMFMappings.txt")),
        _read(os.path.join(src, "phrase.occ")),
        [_read(os.path.join(src, f"heterophony{i}.list")) for i in (1, 2, 3)],
    )
    os.makedirs(os.path.dirname(out), exist_ok=True)
    Dictionary(entries).save(out)
    print(f"{out}: {len(entries)} 個讀音, "
          f"{sum(len(v) for v in entries.values())} 筆詞條")


if __name__ == "__main__":
    main(*sys.argv[1:])
