#!/bin/bash
# 初回セットアップ（開発者/導入者が1回だけ実行）
set -euo pipefail
cd "$(dirname "$0")/.."

echo "== backend (uv sync) =="
(cd backend && uv sync)

echo "== frontend (npm install + build) =="
(cd frontend && npm install && npm run build)

echo "== フロントエンドを backend/app/static に配置 =="
rm -rf backend/app/static
cp -r frontend/dist backend/app/static

echo "セットアップ完了。start.command をダブルクリックで起動できます。"
