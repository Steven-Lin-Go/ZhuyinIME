"""測試用的假 PIME textService 模組（只模擬 ZhuyinIME 用到的部分）。"""


class KeyEvent:
    def __init__(self, keyCode, charCode=0, down=()):
        self.keyCode = keyCode
        self.charCode = charCode
        self.keyStates = [0] * 256
        for vk in down:
            self.keyStates[vk] = 1 << 7

    def isKeyDown(self, code):
        return (self.keyStates[code] & (1 << 7)) != 0

    def isPrintableChar(self):
        return self.charCode > 0x1F and self.charCode != 0x7F


class TextService:
    def __init__(self, client):
        self.client = client
        self.compositionString = ""
        self.commitString = ""
        self.compositionCursor = 0
        self.candidateList = []
        self.candidateCursor = 0
        self.showCandidates = False
        self.selKeys = ""
        self.messages = []
        self.commits = []  # 測試用：累積所有送出的文字

    def onActivate(self):
        pass

    def onDeactivate(self):
        pass

    def onCompositionTerminated(self, forced):
        self.commitString = ""
        self.compositionString = ""

    def setCompositionString(self, s):
        self.compositionString = s

    def setCompositionCursor(self, pos):
        self.compositionCursor = pos

    def setCommitString(self, s):
        self.commitString = s
        self.commits.append(s)

    def setCandidateList(self, cand):
        self.candidateList = cand

    def setCandidateCursor(self, pos):
        self.candidateCursor = pos

    def setShowCandidates(self, show):
        self.showCandidates = show

    def setSelKeys(self, keys):
        self.selKeys = keys

    def showMessage(self, message, duration=3):
        self.messages.append(message)
