#!/usr/bin/env bash
# 下載 McBopomofo 詞庫原始檔（只取 Source/Data）並產生 zhuyinime/data/dict.bin
# 用法：在 Git Bash 於專案根目錄執行  bash scripts/setup_data.sh
set -euo pipefail
cd "$(dirname "$0")/.."

SRC=data_src/McBopomofo
if [ ! -d "$SRC/.git" ]; then
  git clone -q --depth 1 --filter=blob:none --sparse \
    https://github.com/openvanilla/McBopomofo.git "$SRC"
  git -C "$SRC" sparse-checkout set Source/Data
else
  git -C "$SRC" pull -q --depth 1
fi

PYTHONUTF8=1 python -m tools.build_dict
