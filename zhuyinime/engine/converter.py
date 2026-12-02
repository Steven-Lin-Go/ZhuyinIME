"""整句轉換：在讀音 lattice 上用 beam search（Viterbi 的推廣）找出最佳分詞。

分數 = Σ 主詞庫 log 機率 + scorer.unigram_bonus + scorer.bigram_bonus。
"""

from typing import NamedTuple

BEAM = 8  # 每個位置保留幾種「最後一個詞」的最佳路徑（供 bigram 使用）
MAX_CANDIDATES_PER_SPAN = 50
UNKNOWN_SCORE = -50.0


class Segment(NamedTuple):
    start: int
    end: int
    word: str


def _span_candidates(dictionary, readings, locks, i, j):
    for lock in locks:
        if lock.start < j and i < lock.end:  # 與鎖定區段重疊
            if (lock.start, lock.end) != (i, j):
                return []
            scores = dict(dictionary.lookup(readings[i:j]))
            return [(lock.word, scores.get(lock.word, 0.0))]
    cands = dictionary.lookup(readings[i:j])[:MAX_CANDIDATES_PER_SPAN]
    if not cands and j - i == 1:
        return [(readings[i], UNKNOWN_SCORE)]
    return cands


def convert(dictionary, readings, locks=(), scorer=None):
    n = len(readings)
    if n == 0:
        return []
    # states[i]: {最後一個詞: (分數, [Segment, ...])}
    states = [dict() for _ in range(n + 1)]
    states[0][None] = (0.0, [])
    for i in range(n):
        if not states[i]:
            continue
        for j in range(i + 1, min(n, i + dictionary.max_syllables) + 1):
            cands = _span_candidates(dictionary, readings, locks, i, j)
            if not cands:
                continue
            key = "-".join(readings[i:j])
            for word, base in cands:
                uni = scorer.unigram_bonus(key, word) if scorer else 0.0
                for prev, (score, path) in states[i].items():
                    s = score + base + uni
                    if scorer and prev is not None:
                        s += scorer.bigram_bonus(prev, word)
                    best = states[j].get(word)
                    if best is None or s > best[0]:
                        states[j][word] = (s, path + [Segment(i, j, word)])
            if len(states[j]) > BEAM:
                top = sorted(states[j].items(), key=lambda kv: -kv[1][0])[:BEAM]
                states[j] = dict(top)
    final = max(states[n].values(), key=lambda v: v[0])
    return final[1]
