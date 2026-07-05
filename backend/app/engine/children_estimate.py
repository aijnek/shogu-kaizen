"""見込平均利用子ども数の算定と、前年度実績からの見込算出（伸び率法、196.xlsx準拠）。"""

from decimal import Decimal

from app.engine.rounding import D, excel_round

MONTHS_ORDER = [4, 5, 6, 7, 8, 9, 10, 11, 12, 1, 2, 3]


def average_children(monthly_counts: list[int | float | Decimal], months: int | None = None) -> Decimal:
    """見込平均利用子ども数 = Σ各月初日の利用子ども数見込 ÷ 実施期間の月数。

    196.xlsx の平均児童数（ROUND(SUM/12,0)）に合わせ整数に丸めて返す。
    """
    n = months if months is not None else len(monthly_counts)
    if n == 0:
        return D(0)
    total = sum((D(c) for c in monthly_counts), D(0))
    return excel_round(total / D(n), 0)


def project_next_year(prior_year_monthly: list[int], current_april: int) -> list[Decimal]:
    """翌年度の月別見込児童数を伸び率法で算出（196.xlsx（２）準拠）。

    - 伸び率（前年度）: 各月実績 ÷ 前年度4月実績
    - 見込各月: 当年度4月実績 × 伸び率（4月は実績値そのまま）
    - 月別見込は丸めない（平均算出時に丸める）

    196.xlsxでは「見込みによりがたい場合は直接入力」なので結果は編集可能な初期値。
    """
    if len(prior_year_monthly) != 12:
        raise ValueError("前年度実績は12か月分（4月〜3月）が必要です")
    result: list[Decimal] = [D(current_april)]
    base = D(prior_year_monthly[0])
    for count in prior_year_monthly[1:]:
        if base == 0:
            result.append(D(0))  # IFERROR相当（伸び率が計算できない月は空欄→0扱い）
        else:
            result.append(D(current_april) * D(count) / base)
    return result
