"""各区分の加算見込額の算定。

- 区分1・区分2（本体通知 第4の1）:
  「単価（=加算係数）」×｛加算率×100｝×「見込平均利用子ども数」×「実施期間の月数」
  を認定区分・年齢区分・加算項目ごとに算定して合算（千円未満切捨）。
  区分1の加算率 = a、区分2の加算率 = b + c（cは項目ごとに異なる）。
- 区分3（本体通知 第4の4(1)）:
  単価×人数×月数（①②それぞれ千円未満切捨）。人数は研修修了者数でキャップ。
"""

from dataclasses import dataclass
from decimal import Decimal

from app.engine import rates
from app.engine.rounding import D, floor_thousand
from app.engine.types import ChildrenCounts, Kubun2Item, Kubun3Amount, KubunAmountResult, StaffingFlags
from app.masters.constants import KUBUN3_UNIT_A, KUBUN3_UNIT_B


@dataclass
class ChildrenAverages:
    """見込平均利用子ども数（年齢区分×保育必要量区分）。"""

    standard: ChildrenCounts  # 保育標準時間認定
    short: ChildrenCounts  # 保育短時間認定

    @property
    def combined(self) -> ChildrenCounts:
        s, t = self.standard, self.short
        return ChildrenCounts(
            age_4plus=s.age_4plus + t.age_4plus,
            age_3=s.age_3 + t.age_3,
            age_1_2=s.age_1_2 + t.age_1_2,
            age_1=s.age_1 + t.age_1,
            age_0=s.age_0 + t.age_0,
        )


_AGE_ATTR = {
    "4歳以上児": "age_4plus",
    "3歳児": "age_3",
    "1,2歳児": "age_1_2",
    "乳児": "age_0",
}


def calc_kubun12_amount(
    kubun: int,  # 1 or 2
    rate_a: int,
    rate_b: int,
    region: str,
    capacity: int,
    averages: ChildrenAverages,
    flags: StaffingFlags,
    months: int,
    holiday_children_annual: int = 0,
) -> KubunAmountResult:
    """区分1（rate=a）または区分2（rate=b+c）の加算見込額。"""
    items: list[Kubun2Item] = []

    def add(label: str, coefficient: Decimal, rate_c: Decimal | None, quantity: Decimal) -> None:
        if quantity <= 0 or coefficient <= 0:
            return
        if kubun == 1:
            points = D(rate_a)
        else:
            if rate_c is None:
                return  # 加算率cが設定されない項目は処遇改善の対象外
            points = D(rate_b) + rate_c
        amount = coefficient * points * quantity * months
        items.append(
            Kubun2Item(
                label=label,
                coefficient=coefficient,
                rate_points=points,
                quantity=quantity,
                months=months,
                amount=amount,
            )
        )

    # 基本分単価（年齢区分×標準/短時間）
    for age_key, attr in _AGE_ATTR.items():
        for time_key, counts in (("標準", averages.standard), ("短時間", averages.short)):
            qty = getattr(counts, attr)
            if qty <= 0:
                continue
            unit = rates.basic_unit(region, capacity, age_key, time_key)
            add(f"基本分 {age_key} {time_key}", unit["加算係数"], unit["加算率c"], qty)

    combined = averages.combined
    # 配置改善加算（対象年齢の児童数を乗じる）
    if flags.kaizen_4yo:
        unit = rates.haichi_kaizen_unit(region, "4歳以上児")
        add("4歳以上児配置改善加算", unit["加算係数"], unit["加算率c"], combined.age_4plus)
    if flags.kaizen_3yo:
        unit = rates.haichi_kaizen_unit(region, "3歳児")
        add("3歳児配置改善加算", unit["加算係数"], unit["加算率c"], combined.age_3)
    if flags.kaizen_1yo:
        unit = rates.haichi_kaizen_unit(region, "1歳児")
        add("1歳児配置改善加算", unit["加算係数"], unit["加算率c"], combined.age_1)

    # 施設単位の加算（月額固定）
    if flags.chief:
        unit = rates.flat_unit("主任保育士専任加算")
        add("主任保育士専任加算", unit["加算係数"], unit["加算率c"], D(1))
    if flags.clerical:
        unit = rates.flat_unit("事務職員雇上費加算")
        add("事務職員雇上費加算", unit["加算係数"], unit["加算率c"], D(1))
    if flags.nutrition_a:
        unit = rates.flat_unit("栄養管理加算", "A")
        add("栄養管理加算（A）", unit["加算係数"], unit["加算率c"], D(1))
    if flags.holiday and holiday_children_annual > 0:
        unit = rates.holiday_unit(region, holiday_children_annual)
        add(f"休日保育加算（{unit['区分']}）", unit["加算係数"], unit["加算率c"], D(1))
    if flags.team_persons > 0:
        unit = rates.team_unit(region, capacity)
        add("チーム保育推進加算", unit["加算係数"], unit["加算率c"], D(flags.team_persons))

    total = floor_thousand(sum((i.amount for i in items), D(0)))
    return KubunAmountResult(items=items, total=total)


def calc_kubun3_amount(
    persons_a_calc: int,
    persons_b_calc: int,
    months: int,
    trained_a_count: int | None = None,
    trained_b_count: int | None = None,
) -> Kubun3Amount:
    """区分3の加算見込額。研修修了者数が算定人数に達しない場合は修了者数で算定。"""
    a_used = persons_a_calc if trained_a_count is None else min(persons_a_calc, trained_a_count)
    b_used = persons_b_calc if trained_b_count is None else min(persons_b_calc, trained_b_count)
    amount_a = floor_thousand(KUBUN3_UNIT_A * a_used * months)
    amount_b = floor_thousand(KUBUN3_UNIT_B * b_used * months)
    return Kubun3Amount(
        persons_a_used=a_used,
        persons_b_used=b_used,
        amount_a=amount_a,
        amount_b=amount_b,
        total=amount_a + amount_b,
        months=months,
    )
