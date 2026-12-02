"""PIME 轉接層：把 Windows 按鍵事件轉成 Session 的 Key，再把狀態寫回 PIME。

PIME 會以 input_methods.zhuyinime.text_service 載入本模組（見 ime.json）。
"""

from textService import TextService  # 由 PIME 提供

from . import config
from .engine.dictionary import Dictionary
from .engine.session import Key, Session

VK = {
    "BACK": 0x08, "TAB": 0x09, "RETURN": 0x0D, "SHIFT": 0x10, "CONTROL": 0x11,
    "MENU": 0x12, "ESCAPE": 0x1B, "SPACE": 0x20, "PRIOR": 0x21, "NEXT": 0x22,
    "END": 0x23, "HOME": 0x24, "LEFT": 0x25, "UP": 0x26, "RIGHT": 0x27,
    "DOWN": 0x28, "DELETE": 0x2E, "NUMPAD0": 0x60, "DIVIDE": 0x6F,
}

SPECIAL_KEYS = {
    VK["BACK"]: "Backspace", VK["TAB"]: "Tab", VK["RETURN"]: "Enter",
    VK["ESCAPE"]: "Escape", VK["PRIOR"]: "PageUp", VK["NEXT"]: "PageDown",
    VK["END"]: "End", VK["HOME"]: "Home", VK["LEFT"]: "Left", VK["UP"]: "Up",
    VK["RIGHT"]: "Right", VK["DOWN"]: "Down", VK["DELETE"]: "Delete",
}

log = config.get_logger()
_dictionary = None


def get_dictionary():
    """詞庫只載入一次，PIME 背景程式內所有應用程式共用。"""
    global _dictionary
    if _dictionary is None:
        _dictionary = Dictionary.load(config.DICT_PATH)
        log.info("詞庫載入完成：%s", config.DICT_PATH)
    return _dictionary


def to_key(ev):
    shift = ev.isKeyDown(VK["SHIFT"])
    ctrl = ev.isKeyDown(VK["CONTROL"])
    alt = ev.isKeyDown(VK["MENU"])
    code = ev.keyCode
    if code in SPECIAL_KEYS:
        return Key(SPECIAL_KEYS[code], shift=shift, ctrl=ctrl, alt=alt)
    char = chr(ev.charCode) if ev.charCode and ev.isPrintableChar() else ""
    if VK["NUMPAD0"] <= code <= VK["DIVIDE"]:
        return Key("numpad", char, shift, ctrl, alt)
    if char:
        return Key("char", char, shift, ctrl, alt)
    return None


def _is_shift_space(ev):
    return (ev.keyCode == VK["SPACE"] and ev.isKeyDown(VK["SHIFT"])
            and not ev.isKeyDown(VK["CONTROL"]) and not ev.isKeyDown(VK["MENU"]))


def _safe(default):
    """任何例外都記到 log 並放行按鍵，避免輸入法的 bug 卡住打字。"""
    def wrap(fn):
        def inner(self, *args):
            try:
                return fn(self, *args)
            except Exception:
                log.exception("%s 發生錯誤", fn.__name__)
                return default
        return inner
    return wrap


class ZhuyinTextService(TextService):
    def __init__(self, client):
        TextService.__init__(self, client)
        self.session = None
        self._shift_tap = False

    @_safe(None)
    def onActivate(self):
        TextService.onActivate(self)
        if self.session is None:
            self.session = Session(get_dictionary())
        self.setSelKeys("123456789")

    @_safe(None)
    def onDeactivate(self):
        if self.session is not None:
            self.session.clear()
            self._sync()
        TextService.onDeactivate(self)

    @_safe(False)
    def filterKeyDown(self, ev):
        if self.session is None or config.disabled():
            return False
        if ev.keyCode == VK["SHIFT"]:
            self._shift_tap = True
            return False
        self._shift_tap = False
        if _is_shift_space(ev):
            return True
        key = to_key(ev)
        return key is not None and self.session.wants(key)

    @_safe(False)
    def onKeyDown(self, ev):
        if _is_shift_space(ev):
            self.session.toggle_full_width()
            self.showMessage("全形" if self.session.full_width else "半形", 1)
            return True
        handled = self.session.handle(to_key(ev))
        self._sync()
        return handled

    @_safe(False)
    def filterKeyUp(self, ev):
        return (ev.keyCode == VK["SHIFT"] and self._shift_tap
                and self.session is not None and not config.disabled())

    @_safe(False)
    def onKeyUp(self, ev):
        if ev.keyCode != VK["SHIFT"] or not self._shift_tap:
            return False
        self._shift_tap = False
        self.session.toggle_chinese()
        self._sync()
        self.showMessage("中" if self.session.chinese else "英", 1)
        return True

    @_safe(None)
    def onCompositionTerminated(self, forced):
        TextService.onCompositionTerminated(self, forced)
        if self.session is not None:
            self.session.clear()

    def _sync(self):
        s = self.session
        commit = s.pop_commit()
        if commit:
            self.setCommitString(commit)
        self.setCompositionString(s.composition_text())
        self.setCompositionCursor(s.composition_cursor())
        if s.candidates_open:
            self.setCandidateList(s.candidate_page())
            self.setCandidateCursor(s.candidate_cursor)
            self.setShowCandidates(True)
        else:
            self.setShowCandidates(False)
