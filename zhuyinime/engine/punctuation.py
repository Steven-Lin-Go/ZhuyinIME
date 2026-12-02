"""中文模式的標點（比照微軟注音）。第一個是預設值，其餘可用 ↓ 選擇。"""

PUNCTUATION = {
    "<": "，、‧，",
    ">": "。．…",
    "?": "？",
    "!": "！",
    ":": "：",
    '"': "；",
    "'": "、",
    "[": "「『【《〈（〔｛",
    "]": "」』】》〉）〕｝",
    "{": "『",
    "}": "』",
    "(": "（",
    ")": "）",
    "_": "—…－＿",
    "~": "～",
    "@": "＠",
    "#": "＃",
    "$": "＄",
    "%": "％",
    "^": "︿",
    "&": "＆",
    "*": "＊",
    "+": "＋",
    "=": "＝",
    "\\": "＼／",
    "|": "｜",
    "`": "‵",
}

PREFIX = "_p_"


def reading_for(char):
    """標點在組字區中的「讀音」標記；不是標點則回傳 None。"""
    return PREFIX + char if char in PUNCTUATION else None


def is_punctuation_reading(reading):
    return reading.startswith(PREFIX)


def alternatives(reading):
    return list(dict.fromkeys(PUNCTUATION[reading[len(PREFIX):]]))


def to_full_width(char):
    if char == " ":
        return "　"
    if "!" <= char <= "~":
        return chr(ord(char) + 0xFEE0)
    return char
