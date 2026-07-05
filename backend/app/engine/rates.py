"""加算率 a / b / c の決定と公定価格単価（加算係数）のlookup。"""

from decimal import Decimal

from app.engine.rounding import D
from app.masters import koteikakaku
from app.masters.constants import capacity_band_key, rate_a_percent, rate_b_percent

AGE_KEYS = ["4歳以上児", "3歳児", "1,2歳児", "乳児"]
TIME_KEYS = {"標準": "保育標準時間認定", "短時間": "保育短時間認定"}


def rates_ab(average_years: int) -> tuple[int, int]:
    """平均経験年数 → (加算率a%, 加算率b%)。"""
    return rate_a_percent(average_years), rate_b_percent(average_years)


def basic_unit(region: str, capacity: int, age_key: str, time_key: str) -> dict:
    """基本分単価の項目（基本分単価・加算係数・加算率c）を引く。

    age_key: 4歳以上児 / 3歳児 / 1,2歳児 / 乳児
    time_key: 標準 / 短時間
    """
    band = capacity_band_key(capacity)
    entry = koteikakaku()["基本分単価"][region][band][age_key][TIME_KEYS[time_key]]
    return {
        "基本分単価": entry["基本分単価"],
        "加算係数": D(entry["加算係数"]),
        "加算率c": D(entry["加算率c"]),
        "定員区分": band,
    }


def haichi_kaizen_unit(region: str, kind: str) -> dict:
    """配置改善加算の単価。kind: 4歳以上児 / 3歳児 / 1歳児"""
    entry = koteikakaku()["配置改善加算"][region][f"{kind}配置改善加算"]
    return {"加算係数": D(entry["加算係数"]), "加算率c": D(entry["加算率c"])}


def team_unit(region: str, capacity: int) -> dict:
    """チーム保育推進加算の単価（加配人数を乗じる）。"""
    band = capacity_band_key(capacity)
    entry = koteikakaku()["チーム保育推進加算"][region][band]
    return {"加算係数": D(entry["加算係数"]), "加算率c": D(entry["加算率c"]), "定員区分": band}


def holiday_unit(region: str, annual_children: int) -> dict:
    """休日保育加算の単価（年間延べ利用子ども数の区分による）。"""
    bands = koteikakaku()["休日保育加算"][region]
    for key, entry in bands.items():
        low, high = _parse_holiday_band(key)
        if low <= annual_children <= high:
            return {"加算係数": D(entry["加算係数"]), "加算率c": D(entry["加算率c"]), "区分": key}
    raise KeyError(f"休日保育加算の区分が見つかりません: {annual_children}人")


def _parse_holiday_band(key: str) -> tuple[int, int]:
    """'～210人' / '211人～279人' / '1,050人～' → (low, high)"""
    normalized = key.replace(",", "").replace("人", "")
    if normalized.startswith("～"):
        return 0, int(normalized[1:])
    if normalized.endswith("～"):
        return int(normalized[:-1]), 10**9
    low, high = normalized.split("～")
    return int(low), int(high)


def flat_unit(name: str, variant: str | None = None) -> dict:
    """加算部分2の施設単位項目（主任保育士専任加算・事務職員雇上費加算・栄養管理加算等）。"""
    entry = koteikakaku()["加算部分2"][name]
    if variant is not None:
        entry = entry[variant]
    c = entry.get("加算率c")
    return {
        "加算係数": D(entry["加算係数"]),
        "加算率c": D(c) if c is not None else None,
    }


def region_keys() -> list[str]:
    return list(koteikakaku()["基本分単価"].keys())


class RateBasis:
    """UI表示用: どの表のどの値を引いたか。"""

    def __init__(self, region: str, capacity: int) -> None:
        self.region = region
        self.capacity_band = capacity_band_key(capacity)
