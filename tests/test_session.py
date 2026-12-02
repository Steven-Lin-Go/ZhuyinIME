import math

import pytest

from zhuyinime.engine.dictionary import Dictionary
from zhuyinime.engine.session import Key, Session, PAGE_SIZE

L = math.log


@pytest.fixture
def d():
    return Dictionary({
        "ㄐㄧㄣ": [("今", L(0.01)), ("金", L(0.008)), ("斤", L(0.001))],
        "ㄊㄧㄢ": [("天", L(0.02)), ("添", L(0.001))],
        "ㄑㄧˋ": [("氣", L(0.01)), ("器", L(0.009))],
        "ㄐㄧㄣ-ㄊㄧㄢ": [("今天", L(0.005))],
        "ㄊㄧㄢ-ㄑㄧˋ": [("天氣", L(0.004))],
        "ㄕˋ": [(c, L(0.01 - i * 0.0001)) for i, c in enumerate("是事市式試室世示視勢士")],
    })


@pytest.fixture
def s(d):
    return Session(d)


def K(x, **kw):
    """單一字元 → 一般按鍵；其他 → 特殊鍵名稱（Enter、Left…）。"""
    if len(x) == 1:
        return Key("char", x, **kw)
    return Key(x, **kw)


def type_keys(s, keys):
    for k in keys:
        assert s.handle(K(k)), f"按鍵 {k!r} 沒有被處理"


# ---- 組字 ----

def test_initial_state(s):
    assert s.chinese and not s.full_width
    assert not s.is_composing()
    assert s.composition_text() == ""


def test_pending_syllable_is_displayed(s):
    type_keys(s, "ru")
    assert s.composition_text() == "ㄐㄧ"
    assert s.composition_cursor() == 2


def test_sentence_conversion(s):
    type_keys(s, "rup wu0 wu0 fu4")
    assert s.composition_text() == "今天天氣"
    assert s.composition_cursor() == 4


def test_pending_syllable_after_converted_text(s):
    type_keys(s, "rup wu")
    assert s.composition_text() == "今ㄊㄧ"


def test_invalid_syllable_is_not_accepted(s):
    type_keys(s, "18")  # ㄅㄚ 不在測試詞庫中
    assert s.handle(K("3"))
    assert s.composition_text() == "ㄅㄚ"  # 聲調被拒絕，保留注音


def test_tone_key_on_empty_input_is_not_wanted(s):
    # 大千的 3 是聲調鍵，沒有注音時不處理
    assert not s.wants(K("3"))


# ---- 送出 ----

def test_enter_commits(s):
    type_keys(s, "rup wu0 ")
    assert s.handle(K("Enter"))
    assert s.pop_commit() == "今天"
    assert not s.is_composing()
    assert s.pop_commit() == ""


def test_enter_discards_pending_syllable(s):
    type_keys(s, "rup wu")
    s.handle(K("Enter"))
    assert s.pop_commit() == "今"


def test_on_commit_callback(d):
    calls = []
    s = Session(d, on_commit=lambda readings, segments: calls.append((readings, segments)))
    type_keys(s, "rup wu0 ")
    s.handle(K("Enter"))
    (readings, segments), = calls
    assert readings == ["ㄐㄧㄣ", "ㄊㄧㄢ"]
    assert [seg.word for seg in segments] == ["今天"]


def test_auto_commit_when_too_long(d):
    s = Session(d, max_len=3)
    type_keys(s, "rup wu0 wu0 fu4")
    assert s.pop_commit() == "今天"
    assert s.composition_text() == "天氣"


# ---- 不在組字時放行 ----

@pytest.mark.parametrize("name", ["Enter", "Backspace", "Left", "Escape", "Delete"])
def test_keys_pass_through_when_idle(s, name):
    assert not s.wants(K(name))


def test_ctrl_combos_pass_through(s):
    assert not s.wants(K("c", ctrl=True))


def test_space_passes_through_when_idle(s):
    assert not s.wants(K(" "))


# ---- 編輯 ----

def test_backspace_pending_symbol(s):
    type_keys(s, "rup wu")
    s.handle(K("Backspace"))
    assert s.composition_text() == "今ㄊ"


def test_backspace_converted_char(s):
    type_keys(s, "rup wu0 ")
    s.handle(K("Backspace"))
    assert s.composition_text() == "今"


def test_backspace_last_char_ends_composition(s):
    type_keys(s, "rup ")
    s.handle(K("Backspace"))
    assert not s.is_composing()


def test_escape_clears_everything(s):
    type_keys(s, "rup wu0 wu")
    s.handle(K("Escape"))
    assert not s.is_composing()
    assert s.pop_commit() == ""


def test_cursor_movement_and_insert(s):
    type_keys(s, "rup fu4")  # 今氣
    s.handle(K("Left"))
    assert s.composition_cursor() == 1
    type_keys(s, "wu0 ")  # 在中間插入 ㄊㄧㄢ
    assert s.composition_text() == "今天氣"
    assert s.composition_cursor() == 2


def test_home_end(s):
    type_keys(s, "rup wu0 ")
    s.handle(K("Home"))
    assert s.composition_cursor() == 0
    s.handle(K("End"))
    assert s.composition_cursor() == 2


def test_delete_at_cursor(s):
    type_keys(s, "rup wu0 ")
    s.handle(K("Home"))
    s.handle(K("Delete"))
    assert s.composition_text() == "天"


# ---- 候選字 ----

def test_space_opens_candidates_for_phrase_ending_at_cursor(s):
    type_keys(s, "rup wu0 ")
    assert s.handle(K(" "))
    assert s.candidates_open
    assert s.candidate_page()[:3] == ["今天", "天", "添"]


def test_down_opens_candidates_for_phrase_starting_at_cursor(s):
    type_keys(s, "rup wu0 ")
    s.handle(K("Home"))
    s.handle(K("Down"))
    assert s.candidate_page()[:4] == ["今天", "今", "金", "斤"]


def test_select_candidate_with_number_locks_it(s):
    type_keys(s, "rup wu0 ")
    s.handle(K("Home"))
    s.handle(K("Down"))
    s.handle(K("3"))  # 金
    assert not s.candidates_open
    assert s.composition_text() == "金天"
    s.handle(K("End"))
    type_keys(s, "fu4")  # 鎖定的「金」重新轉換後仍保留
    assert s.composition_text() == "金天氣"


def test_candidate_cursor_and_enter(s):
    type_keys(s, "rup ")
    s.handle(K("Down"))
    s.handle(K("Down"))  # 已開啟時，↓ 移動反白
    assert s.candidate_cursor == 1
    s.handle(K("Enter"))
    assert s.composition_text() == "金"


def test_candidate_paging(s):
    type_keys(s, "g4")
    s.handle(K(" "))
    assert len(s.candidate_page()) == PAGE_SIZE
    s.handle(K(" "))  # 再按空白鍵翻頁
    assert s.candidate_page() == ["勢", "士"]
    s.handle(K("PageUp"))
    assert s.candidate_page()[0] == "是"


def test_escape_closes_candidates_only(s):
    type_keys(s, "rup ")
    s.handle(K(" "))
    s.handle(K("Escape"))
    assert not s.candidates_open
    assert s.composition_text() == "今"


# ---- 標點 ----

def test_punctuation_enters_composition(s):
    type_keys(s, "rup ")
    assert s.handle(K("<", shift=True))
    assert s.composition_text() == "今，"


def test_punctuation_when_idle(s):
    assert s.wants(K("[", ))
    s.handle(K("["))
    assert s.composition_text() == "「"


def test_punctuation_alternatives(s):
    s.handle(K("<", shift=True))
    s.handle(K("Down"))
    assert s.candidate_page()[0] == "，"
    assert len(s.candidate_page()) > 1


def test_uppercase_letter_commits_with_composition(s):
    type_keys(s, "rup ")
    assert s.handle(K("A", shift=True))
    assert s.pop_commit() == "今A"


# ---- 中英、全半形 ----

def test_english_mode_passes_keys(s):
    s.toggle_chinese()
    assert not s.chinese
    assert not s.wants(K("a"))


def test_toggle_to_english_commits_composition(s):
    type_keys(s, "rup ")
    s.toggle_chinese()
    assert s.pop_commit() == "今"


def test_full_width_in_english_mode(s):
    s.toggle_chinese()
    s.toggle_full_width()
    assert s.handle(K("a"))
    assert s.pop_commit() == "ａ"
    assert s.handle(K(" "))
    assert s.pop_commit() == "　"


def test_full_width_space_in_chinese_mode(s):
    s.toggle_full_width()
    assert s.handle(K(" "))
    assert s.pop_commit() == "　"
