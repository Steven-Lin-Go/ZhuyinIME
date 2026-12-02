from zhuyinime.engine.layout import DACHEN, key_to_symbol, symbol_category


def test_row_one():
    assert [key_to_symbol(k) for k in "1234567890-"] == list("ㄅㄉˇˋㄓˊ˙ㄚㄞㄢㄦ")


def test_row_q():
    assert [key_to_symbol(k) for k in "qwertyuiop"] == list("ㄆㄊㄍㄐㄔㄗㄧㄛㄟㄣ")


def test_row_a():
    assert [key_to_symbol(k) for k in "asdfghjkl;"] == list("ㄇㄋㄎㄑㄕㄘㄨㄜㄠㄤ")


def test_row_z():
    assert [key_to_symbol(k) for k in "zxcvbnm,./"] == list("ㄈㄌㄏㄒㄖㄙㄩㄝㄡㄥ")


def test_uppercase_is_not_bopomofo():
    assert key_to_symbol("A") is None


def test_unknown_key():
    assert key_to_symbol("[") is None


def test_layout_has_41_keys():
    # 37 個注音符號 + 4 個聲調鍵（一聲用空白鍵）
    assert len(DACHEN) == 41


def test_categories():
    assert symbol_category("ㄅ") == "initial"
    assert symbol_category("ㄙ") == "initial"
    assert symbol_category("ㄧ") == "medial"
    assert symbol_category("ㄩ") == "medial"
    assert symbol_category("ㄚ") == "final"
    assert symbol_category("ㄦ") == "final"
    assert symbol_category("ˇ") == "tone"
    assert symbol_category("˙") == "tone"
