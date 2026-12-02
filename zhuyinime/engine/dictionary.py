"""主詞庫：讀音（多音節以 '-' 連接）→ [(詞, 自然對數機率), ...]，依分數由高到低。"""

import pickle

FORMAT_VERSION = 1


class Dictionary:
    def __init__(self, entries):
        self._entries = entries
        self.max_syllables = max(
            (k.count("-") + 1 for k in entries), default=1
        )

    def lookup(self, readings):
        return self._entries.get("-".join(readings), [])

    def items(self):
        return self._entries.items()

    def save(self, path):
        with open(path, "wb") as f:
            pickle.dump({"version": FORMAT_VERSION, "entries": self._entries}, f,
                        protocol=4)

    @classmethod
    def load(cls, path):
        with open(path, "rb") as f:
            data = pickle.load(f)
        if data.get("version") != FORMAT_VERSION:
            raise ValueError("dict.bin 版本不符，請重新執行 tools/build_dict.py")
        return cls(data["entries"])
