"""組字區狀態機：游標、候選字清單、標點、中英與全半形（比照微軟注音）。

純邏輯，不依賴 PIME；text_service.py 負責把 Windows 按鍵轉成 Key。
"""

from typing import NamedTuple

from . import punctuation
from .converter import Segment, convert
from .layout import DACHEN, key_to_symbol, symbol_category
from .syllable import Syllable

PAGE_SIZE = 9
DEFAULT_MAX_LEN = 20


class Key(NamedTuple):
    name: str  # "char"、"numpad" 或特殊鍵：Enter、Escape、Backspace、Delete、
    #            Left、Right、Up、Down、Home、End、PageUp、PageDown、Tab
    char: str = ""
    shift: bool = False
    ctrl: bool = False
    alt: bool = False


class Session:
    def __init__(self, dictionary, max_len=DEFAULT_MAX_LEN, scorer=None,
                 on_commit=None):
        self.dictionary = dictionary
        self.max_len = max_len
        self.scorer = scorer
        self.on_commit = on_commit
        self.chinese = True
        self.full_width = False
        self._commit = ""
        self.clear()

    # ---------- 狀態 ----------

    def clear(self):
        self.readings = []
        self.locks = []
        self.segments = []
        self.cursor = 0
        self.syllable = Syllable()
        self._close_candidates()

    def is_composing(self):
        return bool(self.readings) or not self.syllable.is_empty()

    def pop_commit(self):
        text, self._commit = self._commit, ""
        return text

    def _pieces(self):
        """每個讀音位置對應的顯示文字。"""
        pieces = [""] * len(self.readings)
        for seg in self.segments:
            n = seg.end - seg.start
            if len(seg.word) == n:
                pieces[seg.start:seg.end] = list(seg.word)
            else:
                pieces[seg.start] = seg.word
        return pieces

    def composition_text(self):
        pieces = self._pieces()
        return ("".join(pieces[:self.cursor]) + self.syllable.display()
                + "".join(pieces[self.cursor:]))

    def composition_cursor(self):
        return len("".join(self._pieces()[:self.cursor])) + len(self.syllable.display())

    def toggle_chinese(self):
        self._commit_all()
        self.chinese = not self.chinese

    def toggle_full_width(self):
        self.full_width = not self.full_width

    # ---------- 按鍵 ----------

    def wants(self, key):
        """是否要攔下這個按鍵（不改變狀態）。"""
        if key.ctrl or key.alt:
            return False
        if self.candidates_open or self.is_composing():
            return True
        printable = key.name in ("char", "numpad") and key.char
        if not self.chinese:
            return bool(printable) and self.full_width
        if not printable:
            return False
        if key.name == "char":
            symbol = key_to_symbol(key.char)
            if symbol is not None:
                return symbol_category(symbol) != "tone"
            if key.char == " ":
                return self.full_width
            if punctuation.reading_for(key.char):
                return True
        return self.full_width or key.char.isupper()

    def handle(self, key):
        if not self.wants(key):
            return False
        if self.candidates_open and self._handle_candidate_key(key):
            return True
        if not self.chinese:
            self._commit += punctuation.to_full_width(key.char)
            return True
        name = key.name
        if name == "char" and key.char in DACHEN or (name == "char" and key.char == " "
                                                     and not self.syllable.is_empty()):
            self._press_bopomofo(key.char)
        elif name == "char" and key.char == " ":
            if self.readings:
                self._open_candidates()
            else:
                self._commit += punctuation.to_full_width(" ")
        elif name == "char" and punctuation.reading_for(key.char):
            self._insert_punctuation(key.char)
        elif name in ("char", "numpad"):
            text = self._take_text()
            char = punctuation.to_full_width(key.char) if self.full_width else key.char
            self._commit += text + char
        elif name == "Enter":
            self._commit_all()
        elif name == "Escape":
            self.clear()
        elif name == "Backspace":
            self._backspace()
        elif name == "Delete":
            if self.syllable.is_empty() and self.cursor < len(self.readings):
                self._remove_reading(self.cursor)
        elif name in ("Left", "Right", "Home", "End"):
            self._move_cursor(name)
        elif name == "Down":
            if self.syllable.is_empty() and self.readings:
                self._open_candidates()
        return True

    # ---------- 組字 ----------

    def _press_bopomofo(self, char):
        if self.syllable.press(char) != "tone":
            return
        reading = self.syllable.reading()
        if not self.dictionary.lookup([reading]):
            self.syllable.backspace()  # 不存在的讀音：拒絕聲調
            return
        self.syllable.clear()
        self._insert_reading(reading)

    def _insert_punctuation(self, char):
        if not self.syllable.is_empty():
            self.syllable.clear()
        reading = punctuation.reading_for(char)
        self._insert_reading(reading, lock_word=punctuation.alternatives(reading)[0])

    def _insert_reading(self, reading, lock_word=None):
        at = self.cursor
        locks = []
        for lock in self.locks:
            if lock.end <= at:
                locks.append(lock)
            elif lock.start >= at:
                locks.append(Segment(lock.start + 1, lock.end + 1, lock.word))
            # 跨越插入點的鎖定失效
        if lock_word is not None:
            locks.append(Segment(at, at + 1, lock_word))
        self.locks = locks
        self.readings.insert(at, reading)
        self.cursor += 1
        self._reconvert()
        while len(self.readings) > self.max_len:
            self._commit_first_segment()

    def _remove_reading(self, at):
        del self.readings[at]
        locks = []
        for lock in self.locks:
            if lock.end <= at:
                locks.append(lock)
            elif lock.start > at:
                locks.append(Segment(lock.start - 1, lock.end - 1, lock.word))
        self.locks = locks
        if self.cursor > at:
            self.cursor -= 1
        self._reconvert()

    def _backspace(self):
        if not self.syllable.is_empty():
            self.syllable.backspace()
        elif self.cursor > 0:
            self._remove_reading(self.cursor - 1)

    def _move_cursor(self, name):
        if not self.syllable.is_empty():
            return
        n = len(self.readings)
        self.cursor = {
            "Left": max(0, self.cursor - 1),
            "Right": min(n, self.cursor + 1),
            "Home": 0,
            "End": n,
        }[name]

    def _reconvert(self):
        self.segments = convert(self.dictionary, self.readings, self.locks, self.scorer)

    # ---------- 送出 ----------

    def _take_text(self):
        """取出組字區文字（捨棄未完成的注音）並清空，必要時通知學習模組。"""
        text = "".join(seg.word for seg in self.segments)
        if self.readings and self.on_commit:
            self.on_commit(list(self.readings), list(self.segments))
        self.clear()
        return text

    def _commit_all(self):
        self._commit += self._take_text()

    def _commit_first_segment(self):
        first = self.segments[0]
        if self.on_commit:
            self.on_commit(self.readings[:first.end], [first])
        self._commit += first.word
        k = first.end
        self.readings = self.readings[k:]
        self.locks = [Segment(l.start - k, l.end - k, l.word)
                      for l in self.locks if l.start >= k]
        self.cursor = max(0, self.cursor - k)
        self._reconvert()

    # ---------- 候選字 ----------

    def _close_candidates(self):
        self.candidates_open = False
        self._candidates = []  # [Segment]
        self._page = 0
        self.candidate_cursor = 0

    def _candidate_spans(self):
        n = len(self.readings)
        longest = min(n, self.dictionary.max_syllables)
        if self.cursor == n:  # 游標在最後：列出「結束於游標」的詞
            return [(n - k, n) for k in range(longest, 0, -1)]
        return [(self.cursor, self.cursor + k)
                for k in range(min(longest, n - self.cursor), 0, -1)]

    def _open_candidates(self):
        cands = []
        for i, j in self._candidate_spans():
            span = self.readings[i:j]
            if any(punctuation.is_punctuation_reading(r) for r in span):
                if j - i == 1:
                    cands += [Segment(i, j, w) for w in punctuation.alternatives(span[0])]
                continue
            words = [w for w, _ in self.dictionary.lookup(span)]
            if not words and j - i == 1:
                words = [span[0]]
            cands += [Segment(i, j, w) for w in words]
        if cands:
            self._candidates = cands
            self._page = 0
            self.candidate_cursor = 0
            self.candidates_open = True

    def candidate_page(self):
        start = self._page * PAGE_SIZE
        return [c.word for c in self._candidates[start:start + PAGE_SIZE]]

    def _page_count(self):
        return (len(self._candidates) + PAGE_SIZE - 1) // PAGE_SIZE

    def _turn_page(self, delta):
        self._page = (self._page + delta) % self._page_count()
        self.candidate_cursor = 0

    def _select(self, index_in_page):
        i = self._page * PAGE_SIZE + index_in_page
        if not 0 <= index_in_page < PAGE_SIZE or i >= len(self._candidates):
            return
        chosen = self._candidates[i]
        self.locks = [l for l in self.locks
                      if l.end <= chosen.start or l.start >= chosen.end] + [chosen]
        self._close_candidates()
        self._reconvert()

    def _handle_candidate_key(self, key):
        """候選清單開啟時的按鍵；回傳 False 代表關閉清單後當一般按鍵處理。"""
        name, char = key.name, key.char
        size = len(self.candidate_page())
        if name == "char" and char in "123456789" and char:
            self._select(int(char) - 1)
        elif name == "Enter":
            self._select(self.candidate_cursor)
        elif name in ("Escape", "Backspace"):
            self._close_candidates()
        elif name == "Down":
            if self.candidate_cursor + 1 < size:
                self.candidate_cursor += 1
            else:
                self._turn_page(1)
        elif name == "Up":
            if self.candidate_cursor > 0:
                self.candidate_cursor -= 1
            else:
                self._turn_page(-1)
                self.candidate_cursor = len(self.candidate_page()) - 1
        elif name in ("PageDown", "Right") or (name == "char" and char == " "):
            self._turn_page(1)
        elif name in ("PageUp", "Left"):
            self._turn_page(-1)
        else:
            self._close_candidates()
            return False
        return True
