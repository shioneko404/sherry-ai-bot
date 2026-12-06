#!/usr/bin/env sh
# 雪莉啟動檔（Mac / Linux）
cd "$(dirname "$0")" || exit 1
exec uv run main.py
