"""標準大千注音鍵盤排列。"""

DACHEN = {
    "1": "ㄅ", "2": "ㄉ", "3": "ˇ", "4": "ˋ", "5": "ㄓ", "6": "ˊ", "7": "˙",
    "8": "ㄚ", "9": "ㄞ", "0": "ㄢ", "-": "ㄦ",
    "q": "ㄆ", "w": "ㄊ", "e": "ㄍ", "r": "ㄐ", "t": "ㄔ", "y": "ㄗ", "u": "ㄧ",
    "i": "ㄛ", "o": "ㄟ", "p": "ㄣ",
    "a": "ㄇ", "s": "ㄋ", "d": "ㄎ", "f": "ㄑ", "g": "ㄕ", "h": "ㄘ", "j": "ㄨ",
    "k": "ㄜ", "l": "ㄠ", ";": "ㄤ",
    "z": "ㄈ", "x": "ㄌ", "c": "ㄏ", "v": "ㄒ", "b": "ㄖ", "n": "ㄙ", "m": "ㄩ",
    ",": "ㄝ", ".": "ㄡ", "/": "ㄥ",
}

INITIALS = set("ㄅㄆㄇㄈㄉㄊㄋㄌㄍㄎㄏㄐㄑㄒㄓㄔㄕㄖㄗㄘㄙ")
MEDIALS = set("ㄧㄨㄩ")
FINALS = set("ㄚㄛㄜㄝㄞㄟㄠㄡㄢㄣㄤㄥㄦ")
TONES = set("ˊˇˋ˙")


def key_to_symbol(key):
    """回傳按鍵對應的注音符號；不是注音鍵則回傳 None。"""
    return DACHEN.get(key)


def symbol_category(symbol):
    if symbol in INITIALS:
        return "initial"
    if symbol in MEDIALS:
        return "medial"
    if symbol in FINALS:
        return "final"
    if symbol in TONES:
        return "tone"
    return None
