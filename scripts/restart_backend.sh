#!/usr/bin/env bash
# 重新啟動 PIME 背景程式，讓修改後的 Python 程式生效（不需要管理員權限）
# 用法：bash scripts/restart_backend.sh
# PIME 不在預設位置時：PIME_DIR="/d/PIME" bash scripts/restart_backend.sh
set -u
PIME_DIR="${PIME_DIR:-/c/Program Files (x86)/PIME}"
LAUNCHER="$PIME_DIR/PIMELauncher.exe"

if [ ! -f "$LAUNCHER" ]; then
  echo "找不到 $LAUNCHER，請設定 PIME_DIR" >&2
  exit 1
fi

"$LAUNCHER" /quit || true
sleep 2
cmd //c start "" "$(cygpath -w "$LAUNCHER")"
echo "PIME 已重新啟動"
