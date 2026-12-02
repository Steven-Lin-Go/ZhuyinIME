"""路徑、緊急停用開關與 log 設定。"""

import logging
import logging.handlers
import os
import time

APP_DIR = os.path.join(os.environ.get("APPDATA", os.path.expanduser("~")), "ZhuyinIME")
LOG_DIR = os.path.join(
    os.environ.get("LOCALAPPDATA", os.path.expanduser("~")), "ZhuyinIME", "logs")
DICT_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "dict.bin")

_disabled_cache = None  # (檢查時間, 結果)
_CHECK_INTERVAL = 1.0


def disabled():
    """%APPDATA%\\ZhuyinIME\\DISABLE 存在時，輸入法放行所有按鍵。每秒最多檢查一次。"""
    global _disabled_cache
    now = time.monotonic()
    if _disabled_cache is None or now - _disabled_cache[0] > _CHECK_INTERVAL:
        _disabled_cache = (now, os.path.exists(os.path.join(APP_DIR, "DISABLE")))
    return _disabled_cache[1]


def get_logger():
    """寫到 %LOCALAPPDATA%\\ZhuyinIME\\logs\\zhuyinime.log；
    %APPDATA%\\ZhuyinIME\\DEBUG 存在時記錄除錯訊息。"""
    log = logging.getLogger("zhuyinime")
    if not log.handlers:
        try:
            os.makedirs(LOG_DIR, exist_ok=True)
            handler = logging.handlers.RotatingFileHandler(
                os.path.join(LOG_DIR, "zhuyinime.log"),
                maxBytes=1_000_000, backupCount=3, encoding="utf-8")
            handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(message)s"))
            log.addHandler(handler)
        except OSError:
            log.addHandler(logging.NullHandler())
        log.propagate = False
        debug = os.path.exists(os.path.join(APP_DIR, "DEBUG"))
        log.setLevel(logging.DEBUG if debug else logging.INFO)
    return log
