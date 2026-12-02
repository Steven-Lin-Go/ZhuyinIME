from zhuyinime.engine.syllable import Syllable


def typed(keys):
    s = Syllable()
    for k in keys:
        s.press(k)
    return s


def test_empty():
    s = Syllable()
    assert s.is_empty()
    assert s.display() == ""


def test_compose_symbols_in_canonical_order():
    # 不論輸入順序，顯示一律是 聲母+介音+韻母
    assert typed("ru").display() == "ㄐㄧ"
    assert typed("ur").display() == "ㄐㄧ"


def test_same_category_replaces():
    s = typed("a8")  # ㄇㄚ
    s.press("1")  # ㄅ 取代 ㄇ
    assert s.display() == "ㄅㄚ"
    s.press("9")  # ㄞ 取代 ㄚ
    assert s.display() == "ㄅㄞ"


def test_tone_key_completes_reading():
    s = typed("rup")  # ㄐㄧㄣ
    assert s.press("3") == "tone"
    assert s.reading() == "ㄐㄧㄣˇ"
    assert s.is_complete()


def test_space_is_first_tone():
    s = typed("rup")
    assert s.press(" ") == "tone"
    assert s.reading() == "ㄐㄧㄣ"
    assert s.is_complete()


def test_neutral_tone_is_suffix():
    s = typed("2k")  # ㄉㄜ
    s.press("7")
    assert s.reading() == "ㄉㄜ˙"


def test_tone_on_empty_syllable_is_ignored():
    s = Syllable()
    assert s.press("3") is None
    assert s.is_empty()


def test_backspace_removes_last_typed_symbol():
    s = typed("ru")  # 先打 ㄐ 再打 ㄧ
    s.backspace()
    assert s.display() == "ㄐ"
    s.backspace()
    assert s.is_empty()


def test_non_bopomofo_key_returns_none():
    s = Syllable()
    assert s.press("[") is None


def test_clear():
    s = typed("rup")
    s.clear()
    assert s.is_empty()
