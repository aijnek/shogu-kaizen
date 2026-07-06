#!/bin/zsh
# 保育所 処遇改善等加算 申請支援システム 起動スクリプト（ダブルクリックで起動）
cd "$(dirname "$0")"

# フロントエンドのソースが配信用ビルドより新しければ自動で再ビルドする
# （ビルドし忘れによる古い画面の配信を防ぐため）
if [ ! -f backend/app/static/index.html ] || [ -n "$(find frontend/src frontend/index.html frontend/package.json -newer backend/app/static/index.html 2>/dev/null)" ]; then
  echo "フロントエンドを再ビルドしています..."
  ./scripts/build.sh
fi

cd backend
export SHOGU_OPEN_BROWSER=true
uv run python -m app.main
