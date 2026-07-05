#!/bin/zsh
# 保育所 処遇改善等加算 申請支援システム 起動スクリプト（ダブルクリックで起動）
cd "$(dirname "$0")/backend"
export SHOGU_OPEN_BROWSER=true
uv run python -m app.main
