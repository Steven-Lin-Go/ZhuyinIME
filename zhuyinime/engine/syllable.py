"""單一注音音節的組字狀態（比照微軟注音：同類符號互相取代）。"""

from .layout import key_to_symbol, symbol_category

_ORDER = ("initial", "medial", "final")


class Syllable:
    def __init__(self):
        self.clear()

    def clear(self):
        self._parts = {}  # category -> symbol
        self._typed = []  # 輸入順序，用於退格
        self._tone = None  # None=未完成；""=一聲；其餘為聲調符號

    def press(self, key):
        """處理一個按鍵。

        回傳 "symbol"（加入/取代符號）、"tone"（音節完成）或 None（不處理）。
        """
        if key == " ":
            if self.is_empty():
                return None
            self._tone = ""
            return "tone"
        symbol = key_to_symbol(key)
        if symbol is None:
            return None
        cat = symbol_category(symbol)
        if cat == "tone":
            if self.is_empty():
                return None
            self._tone = symbol
            return "tone"
        if cat in self._parts:
            self._typed.remove(cat)
        self._parts[cat] = symbol
        self._typed.append(cat)
        self._tone = None
        return "symbol"

    def backspace(self):
        if self._tone is not None:
            self._tone = None
        elif self._typed:
            del self._parts[self._typed.pop()]

    def is_empty(self):
        return not self._parts

    def is_complete(self):
        return self._tone is not None and not self.is_empty()

    def display(self):
        text = "".join(self._parts.get(c, "") for c in _ORDER)
        return text + (self._tone or "")

    def reading(self):
        """完成後的讀音字串（一聲不標記）。"""
        return self.display()


def keys_to_readings(keys):
    """把一串大千按鍵（空白鍵＝一聲）轉成讀音清單；結尾未完成的音節忽略。"""
    readings = []
    s = Syllable()
    for k in keys:
        if s.press(k) == "tone":
            readings.append(s.reading())
            s.clear()
    return readings
