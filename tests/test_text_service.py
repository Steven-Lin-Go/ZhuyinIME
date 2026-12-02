import math
import os
import sys

import pytest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "fake_pime"))

from textService import KeyEvent  # noqa: E402  (假的 PIME 模組)

from zhuyinime import config, text_service  # noqa: E402
from zhuyinime.engine.dictionary import Dictionary  # noqa: E402
from zhuyinime.text_service import VK, ZhuyinTextService  # noqa: E402

L = math.log


@pytest.fixture
def ts(monkeypatch, tmp_path):
    monkeypatch.setattr(config, "APP_DIR", str(tmp_path))
    monkeypatch.setattr(config, "_disabled_cache", None)
    monkeypatch.setattr(text_service, "get_dictionary", lambda: Dictionary({
        "ㄐㄧㄣ": [("今", L(0.01)), ("金", L(0.008))],
        "ㄊㄧㄢ": [("天", L(0.02))],
        "ㄐㄧㄣ-ㄊㄧㄢ": [("今天", L(0.005))],
    }))
    t = ZhuyinTextService(client=None)
    t.onActivate()
    return t


VK_FOR_CHAR = {" ": 0x20, ",": 0xBC, ".": 0xBE, "/": 0xBF, ";": 0xBA, "-": 0xBD, "[": 0xDB}


def press(t, ch=None, vk=None, down=()):
    """模擬 PIME 的 filterKeyDown → onKeyDown 流程；回傳是否被輸入法處理。"""
    if vk is None:
        vk = VK_FOR_CHAR.get(ch) or ord(ch.upper())
    ev = KeyEvent(vk, ord(ch) if ch else 0, down=down)
    if not t.filterKeyDown(ev):
        return False
    assert t.onKeyDown(ev)
    return True


def release(t, vk, down=()):
    ev = KeyEvent(vk, 0, down=down)
    if not t.filterKeyUp(ev):
        return False
    return t.onKeyUp(ev)


def type_keys(t, keys):
    for ch in keys:
        assert press(t, ch), ch


def test_typing_updates_composition(ts):
    type_keys(ts, "rup wu0 ")
    assert ts.compositionString == "今天"
    assert ts.compositionCursor == 2


def test_enter_commits(ts):
    type_keys(ts, "rup wu0 ")
    assert press(ts, vk=VK["RETURN"])
    assert ts.commits == ["今天"]
    assert ts.compositionString == ""


def test_candidates_shown(ts):
    type_keys(ts, "rup ")
    press(ts, vk=VK["DOWN"])
    assert ts.showCandidates
    assert ts.candidateList == ["今", "金"]
    assert ts.selKeys == "123456789"
    press(ts, "2")
    assert not ts.showCandidates
    assert ts.compositionString == "金"


def test_idle_keys_pass_through(ts):
    assert not press(ts, vk=VK["RETURN"])
    assert not press(ts, vk=VK["BACK"])


def test_shift_tap_toggles_chinese(ts):
    assert not press(ts, vk=VK["SHIFT"], down=[VK["SHIFT"]])
    assert release(ts, VK["SHIFT"])
    assert not ts.session.chinese
    assert ts.messages[-1] == "英"
    assert not press(ts, "a")  # 英文模式放行


def test_shift_combo_does_not_toggle(ts):
    press(ts, vk=VK["SHIFT"], down=[VK["SHIFT"]])
    press(ts, "<", vk=0xBC, down=[VK["SHIFT"]])  # Shift+, 打出標點
    assert not release(ts, VK["SHIFT"])
    assert ts.session.chinese


def test_shift_space_toggles_full_width(ts):
    assert press(ts, " ", down=[VK["SHIFT"]])
    assert ts.session.full_width
    assert ts.messages[-1] == "全形"


def test_ctrl_combo_passes_through(ts):
    assert not press(ts, "c", down=[VK["CONTROL"]])


def test_numpad_digit_is_not_bopomofo(ts):
    assert not press(ts, "1", vk=VK["NUMPAD0"] + 1)


def test_disable_switch(ts, tmp_path):
    open(os.path.join(tmp_path, "DISABLE"), "w").close()
    config._disabled_cache = None
    assert not press(ts, "r")


def test_composition_terminated_clears_session(ts):
    type_keys(ts, "rup ")
    ts.onCompositionTerminated(True)
    assert not ts.session.is_composing()


def test_exception_passes_key_through(ts, monkeypatch):
    def boom(key):
        raise RuntimeError("bug")
    monkeypatch.setattr(ts.session, "wants", boom)
    assert not press(ts, "r")
