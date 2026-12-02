# ZhuyinIME

自製注音輸入法，用來取代 Windows 內建的微軟注音。以 [PIME](https://github.com/EasyIME/PIME) 為 Windows 輸入法框架，輸入法邏輯以 Python 撰寫。

- 標準大千排列，操作方式比照微軟注音（整句輸入、自動選字）
- 記錄輸入習慣，讓選字越用越準；學習資料可在多台電腦間同步（開發中）

## 開發環境

```bash
python -m pip install --user pytest
bash scripts/setup_data.sh        # 下載詞庫並產生 zhuyinime/data/dict.bin
python -m pytest                  # 單元測試
python -m tools.accuracy          # 選字準確率（語料在 tests/corpus/）
python -m tools.ime_cli "rup wu0 wu0 fu4 "   # 模擬打字：今天天氣
```

## 專案結構

| 路徑 | 說明 |
|---|---|
| `zhuyinime/engine/` | 大千排列、注音組字、詞庫、整句轉換、組字區狀態機（session）、標點 |
| `zhuyinime/text_service.py` | PIME 轉接層（Windows 按鍵 → session；單按 Shift 切中英、Shift+Space 切全半形） |
| `zhuyinime/ime.json` | PIME 登記資料 |
| `docs/home_test.md` | 安裝 PIME 與實機測試清單 |
| `tools/build_dict.py` | 把 McBopomofo 詞庫轉成 `dict.bin`（含「這個」ㄍㄜˋ、「一／不」變調等口語異讀） |
| `tools/accuracy.py` | 選字準確率測試；語料一列一句，讀音自動標注 |
| `tools/ime_cli.py` | 命令列模擬打字 |
| `tests/` | pytest 單元測試與準確率語料 |

## 授權與致謝

- 詞庫資料來自 [McBopomofo 小麥注音](https://github.com/openvanilla/McBopomofo)（MIT License, Copyright (c) 2011-2026 Mengjuei Hsieh et al.），建置時下載，不包含在本 repo 中。
- Windows 輸入法框架使用 [PIME](https://github.com/EasyIME/PIME)（LGPL v2.1）。
