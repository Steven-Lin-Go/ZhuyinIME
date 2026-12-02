# 家裡電腦：安裝與實機測試

## 第一次設定（Git Bash；第 5 步用 CMD）

1. `git clone https://github.com/Steven-Lin-Go/ZhuyinIME.git`，然後 `cd ZhuyinIME`
2. `python -m pip install --user pytest`（Python 3.10 以上）
3. `bash scripts/setup_data.sh`：下載詞庫並產生 `zhuyinime/data/dict.bin`
4. `python -m pytest -q`：應該全部通過
5. 安裝 [PIME](https://github.com/EasyIME/PIME/releases)，再用「以系統管理員身分執行」開啟 CMD：
   ```
   mklink /J "C:\Program Files (x86)\PIME\python\input_methods\zhuyinime" "<專案路徑>\zhuyinime"
   ```
6. 重新啟動 PIME 背景程式：`bash scripts/restart_backend.sh`（或登出再登入）
7. 設定 › 時間與語言 › 語言與地區 › 中文（繁體） › 語言選項 › 新增鍵盤 › 選「ZhuyinIME 注音」
   - 清單裡沒有的話，可能要重新執行一次 PIME 安裝程式，讓它註冊新的輸入法
8. **保留微軟注音**，有問題時按 Win + Space 切回去

## 之後每次更新

```bash
git pull
bash scripts/restart_backend.sh
```

## 測試清單（先在記事本測試）

| # | 操作 | 預期結果 |
|---|---|---|
| 1 | `rup wu0 wu0 fu4 cp3 cl3 ` | 組字區顯示「今天天氣很好」，有底線 |
| 2 | 按 Enter | 文字送出，底線消失 |
| 3 | `rup wu0 ` 後按 ↓ | 跳出候選字：今天、天、添… |
| 4 | 按數字鍵選字 | 換成選的字，候選窗關閉 |
| 5 | 打幾個字後按 ← → Home End | 游標在組字區內移動 |
| 6 | 游標移到中間再打注音 | 從游標位置插入 |
| 7 | Backspace / Delete | 刪注音或刪字 |
| 8 | Esc | 清空整個組字區 |
| 9 | Shift+, Shift+. `[` `]` | ， 。 「 」 |
| 10 | 單按 Shift | 提示「英」，再按一次回到「中」 |
| 11 | Shift+Space | 提示「全形」/「半形」 |
| 12 | 打 21 個字以上 | 最前面的詞自動送出 |
| 13 | 沒有組字時按 Enter、Backspace、方向鍵 | 跟沒有輸入法時一樣 |

接著在 Word、Edge、VS Code、Windows Terminal、LINE，以及「以系統管理員身分執行」的記事本中，各試一次 1–4 項。

## 出問題時

| 狀況 | 處理方式 |
|---|---|
| 打字沒反應、卡住 | 按 Win + Space 切回微軟注音，再執行 `bash scripts/restart_backend.sh` |
| 想暫時停用 | 在 `%APPDATA%\ZhuyinIME\` 建立一個名為 `DISABLE` 的空檔案（刪掉就恢復） |
| 需要回報錯誤 | 把 `%LOCALAPPDATA%\ZhuyinIME\logs\zhuyinime.log` 給 Claude；需要更詳細的記錄時，在 `%APPDATA%\ZhuyinIME\` 建立 `DEBUG` 空檔案 |
| 看 PIME 本身的記錄 | `"C:\Program Files (x86)\PIME\PIMELauncher.exe" /log-file C:\temp\pime.log`（先用 `/quit` 結束） |
