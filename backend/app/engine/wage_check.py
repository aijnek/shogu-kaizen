"""区分2・区分3の賃金改善要件チェック（本体通知 第2の2）。

様式4の判定セル（AJ11/AJ12/AJ18）と同じロジックを事前計算し、
UIで「提出前に○になるか」をライブ表示するために使う。
"""

from dataclasses import dataclass
from decimal import Decimal

from app.engine.rounding import D


@dataclass
class CheckResult:
    name: str
    ok: bool
    left_label: str
    left_value: int
    right_label: str
    right_value: int
    message: str


def check_kubun2_total(
    improve_total: int,  # 加算による改善見込総額（職員別合算）
    employer_burden: int,  # 法定福利費等の事業主負担増加見込総額
    estimated_amount: int,  # 区分2の加算見込額
) -> CheckResult:
    """要件(1): 加算による改善等見込総額 ≧ 加算見込額（区分2）。様式4 AJ11相当。"""
    left = improve_total + employer_burden
    ok = left >= estimated_amount
    return CheckResult(
        name="区分2: 改善等見込総額が加算見込額以上",
        ok=ok,
        left_label="改善見込総額+事業主負担増",
        left_value=left,
        right_label="区分2加算見込額",
        right_value=estimated_amount,
        message="" if ok else f"改善等見込総額が {estimated_amount - left:,} 円不足しています。職員への配分額を増やしてください。",
    )


def check_kubun3_total(
    improve_total: int,
    employer_burden: int,
    estimated_amount: int,
) -> CheckResult:
    """要件(1): 加算による改善等見込総額 ≧ 加算見込額（区分3）。様式4 AJ12相当。"""
    left = improve_total + employer_burden
    ok = left >= estimated_amount
    return CheckResult(
        name="区分3: 改善等見込総額が加算見込額以上",
        ok=ok,
        left_label="改善見込総額+事業主負担増",
        left_value=left,
        right_label="区分3加算見込額",
        right_value=estimated_amount,
        message="" if ok else f"改善等見込総額が {estimated_amount - left:,} 円不足しています。",
    )


def check_half_base_salary(
    improve_base_and_monthly: int,  # 基本給・決まって毎月支払われる手当による改善額（区分2+3）
    improve_total: int,  # 加算による改善見込額の総額（区分2+3）
) -> CheckResult:
    """要件(2): 区分2と区分3を併せた改善見込額のうち1/2以上は基本給・毎月の手当で改善。"""
    ok = improve_total == 0 or D(improve_base_and_monthly) >= D(improve_total) / 2
    shortfall = int((D(improve_total) / 2 - D(improve_base_and_monthly)).quantize(Decimal(1)))
    return CheckResult(
        name="基本給・毎月手当による改善が1/2以上",
        ok=ok,
        left_label="基本給・毎月手当による改善",
        left_value=improve_base_and_monthly,
        right_label="改善見込総額の1/2",
        right_value=int(D(improve_total) / 2),
        message="" if ok else f"基本給・毎月の手当による改善を {shortfall:,} 円以上増やす必要があります（一時金offsetは1/2まで）。",
    )


def check_base_year_level(
    current_adjusted: int,  # 加算当年度の改善額等の影響を除いた賃金見込総額（様式4 Y18）
    base_year_adjusted: int,  # 基準年度の加算額等の影響を除いた支払賃金総額（様式4 Y24）
) -> CheckResult:
    """要件(4): 加算以外の部分で賃金水準を下げていないこと。様式4 AJ18相当。"""
    ok = current_adjusted >= base_year_adjusted
    return CheckResult(
        name="基準年度の賃金水準の維持",
        ok=ok,
        left_label="当年度賃金見込総額（調整後）",
        left_value=current_adjusted,
        right_label="基準年度支払賃金総額（調整後）",
        right_value=base_year_adjusted,
        message=""
        if ok
        else "加算以外の部分で賃金水準が基準年度を下回っています。該当する特別な事情がある場合は様式7（特別事情届出書）の提出が必要です。",
    )


def employer_burden_estimate(
    prev_year_legal_welfare: int,  # 加算前年度の法定福利費等事業主負担分の総額
    prev_year_wage_total: int,  # 加算前年度の賃金総額
    improve_total: int,  # 当年度の加算による改善見込総額
) -> int:
    """法定福利費等の事業主負担増加見込総額の標準算式（本体通知 第2の2(1)）。"""
    if prev_year_wage_total <= 0:
        return 0
    return int(D(prev_year_legal_welfare) / D(prev_year_wage_total) * D(improve_total))
