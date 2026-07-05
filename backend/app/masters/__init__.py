import json
from functools import lru_cache
from pathlib import Path

MASTERS_DIR = Path(__file__).resolve().parent


@lru_cache(maxsize=1)
def koteikakaku() -> dict:
    """別表第2 保育所公定価格（構造化済みJSON）。"""
    return json.loads((MASTERS_DIR / "koteikakaku.json").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def region_map() -> dict:
    """別表第1 地域区分（市区町村→地域区分）。"""
    return json.loads((MASTERS_DIR / "region_map.json").read_text(encoding="utf-8"))


def lookup_region(prefecture: str, municipality: str) -> str:
    """市区町村から地域区分を判定。表に無ければ「その他地域」。"""
    m = region_map()
    if prefecture == "東京都" and municipality.endswith("区"):
        return "20/100地域"  # 特別区
    return m["by_prefecture"].get(prefecture, {}).get(municipality, m["default"])
