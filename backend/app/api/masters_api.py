from fastapi import APIRouter

from app.masters import lookup_region, region_map
from app.masters.constants import REGION_CATEGORIES

router = APIRouter(prefix="/api/masters", tags=["masters"])


@router.get("/regions")
def regions() -> dict:
    """地域区分の選択肢一覧。"""
    return {"categories": REGION_CATEGORIES}


@router.get("/prefectures")
def prefectures() -> list[str]:
    """地域区分表に掲載のある都道府県一覧（それ以外は「その他地域」）。"""
    return sorted(region_map()["by_prefecture"].keys())


@router.get("/municipalities")
def municipalities(prefecture: str) -> list[str]:
    return sorted(region_map()["by_prefecture"].get(prefecture, {}).keys())


@router.get("/region-lookup")
def region_lookup(prefecture: str, municipality: str) -> dict:
    category = lookup_region(prefecture, municipality)
    return {
        "region_category": category,
        "source": "別表第1（令和6年4月1日時点）",
    }
