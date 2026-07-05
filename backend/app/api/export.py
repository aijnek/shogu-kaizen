from fastapi import APIRouter

router = APIRouter(prefix="/api/plans", tags=["export"])

# P3完了後に実装:
# POST /api/plans/{plan_id}/export … 様式1〜5のExcelを生成してダウンロード
