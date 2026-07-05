"""端数処理の一元管理。

Excelの ROUND / ROUNDDOWN と同一挙動にするため Decimal を使う。
Python 組み込みの round() は銀行丸め（偶数丸め）で Excel と異なるため、
エンジン内では本モジュールの関数以外での丸めを禁止する。
"""

from decimal import ROUND_DOWN, ROUND_HALF_UP, Decimal

Number = int | float | str | Decimal


def D(x: Number) -> Decimal:
    """Decimal化（floatは文字列経由で正確に）。"""
    if isinstance(x, Decimal):
        return x
    return Decimal(str(x))


def excel_round(x: Number, digits: int = 0) -> Decimal:
    """Excel ROUND 互換（四捨五入）。"""
    q = Decimal(1).scaleb(-digits)
    return D(x).quantize(q, rounding=ROUND_HALF_UP)


def excel_rounddown(x: Number, digits: int = 0) -> Decimal:
    """Excel ROUNDDOWN 互換（切り捨て）。"""
    q = Decimal(1).scaleb(-digits)
    return D(x).quantize(q, rounding=ROUND_DOWN)


def floor_thousand(x: Number) -> int:
    """千円未満の端数切り捨て。"""
    return int(D(x) // 1000) * 1000


def years_with_6month_rule(total_months: Number, staff_count: int) -> int:
    """平均経験年数: 総月数÷職員数を年数化（6月以上の端数は1年、6月未満は切捨て）。"""
    if staff_count <= 0:
        return 0
    avg_months = D(total_months) / D(staff_count)
    years = int(avg_months // 12)
    remainder = avg_months - years * 12
    if remainder >= 6:
        years += 1
    return years
