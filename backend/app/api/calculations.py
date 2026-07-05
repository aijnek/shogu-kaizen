from fastapi import APIRouter

router = APIRouter(prefix="/api/plans", tags=["calculations"])

# P2完了後に実装:
# GET /api/plans/{plan_id}/calculation … 平均経験年数・加算率・人数A/B・見込額の一括計算結果
# GET /api/plans/{plan_id}/validate  … ステップ別の業務チェック
