"""命令列模擬器：輸入大千按鍵（空白鍵＝一聲），輸出讀音與整句轉換結果。

用法：python -m tools.ime_cli "rup wu0 wu0 fu4"
     python -m tools.ime_cli          ← 互動模式，每列輸入一串按鍵
"""

import os
import sys
import time

from zhuyinime.engine.converter import convert
from zhuyinime.engine.dictionary import Dictionary
from zhuyinime.engine.syllable import keys_to_readings

DEFAULT_DICT = os.path.join("zhuyinime", "data", "dict.bin")


def run(dictionary, keys):
    readings = keys_to_readings(keys)
    t = time.perf_counter()
    segments = convert(dictionary, readings)
    ms = (time.perf_counter() - t) * 1000
    print("讀音：", " ".join(readings))
    print("分詞：", " / ".join(s.word for s in segments))
    print("結果：", "".join(s.word for s in segments), f"（{ms:.1f} ms）")


def main(argv):
    t = time.perf_counter()
    dictionary = Dictionary.load(DEFAULT_DICT)
    print(f"詞庫載入 {(time.perf_counter() - t) * 1000:.0f} ms")
    if argv:
        run(dictionary, " ".join(argv) if len(argv) > 1 else argv[0])
        return
    for line in sys.stdin:
        run(dictionary, line.rstrip("\r\n"))


if __name__ == "__main__":
    main(sys.argv[1:])
