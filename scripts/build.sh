#!/bin/bash
# フロントエンドをビルドして backend/app/static に配置
set -euo pipefail
cd "$(dirname "$0")/.."
(cd frontend && npm run build)
rm -rf backend/app/static
cp -r frontend/dist backend/app/static
echo "build done -> backend/app/static"
