"""区分3: 基礎職員数と加算算定対象人数（人数A・人数B）の算定。

計算式は docs/20260409_policies_kokoseido_197.xlsx「保育所」シートのExcel数式を
忠実に再現する（本体通知 第4の3(1)に整合）。
"""

from decimal import Decimal

from app.engine.rounding import D, excel_round, excel_rounddown
from app.engine.types import ChildrenCounts, SiteStaffing, StaffingFlags, StaffingResult
from app.masters.constants import (
    ADDITION_CHIEF,
    ADDITION_CLERICAL,
    ADDITION_HOLIDAY,
    ADDITION_NUTRITION,
    ADDITION_STANDARD_TIME,
)


def _age_staffing(children: ChildrenCounts, flags: StaffingFlags) -> dict[str, Decimal]:
    """年齢別配置基準による職員数（各値は ROUNDDOWN(x, 1)）。"""
    by_age: dict[str, Decimal] = {}
    # 4歳以上児: /30（配置改善ありは/25）
    div4 = 25 if flags.kaizen_4yo else 30
    by_age["4歳以上児"] = excel_rounddown(children.age_4plus / D(div4), 1)
    # 3歳児: /20（配置改善ありは/15）
    div3 = 15 if flags.kaizen_3yo else 20
    by_age["3歳児"] = excel_rounddown(children.age_3 / D(div3), 1)
    # 1,2歳児: /6（1歳児配置改善ありは 1歳児のみ/5。ROUNDDOWNは合算後に1回）
    if flags.kaizen_1yo:
        raw = (children.age_1_2 - children.age_1) / D(6) + children.age_1 / D(5)
    else:
        raw = children.age_1_2 / D(6)
    by_age["1,2歳児"] = excel_rounddown(raw, 1)
    # 0歳児: /3
    by_age["0歳児"] = excel_rounddown(children.age_0 / D(3), 1)
    return by_age


def _capacity_addition_main(capacity: int) -> Decimal:
    if capacity <= 20:
        return D("1.5")
    if capacity <= 40:
        return D("1.9")
    if capacity <= 90:
        return D("2.5")
    if capacity <= 150:
        return D("2.3")
    return D("3.3")


def _capacity_addition_branch(capacity: int) -> Decimal:
    """分園の定員基準は本園と異なる（197.xlsx L35）。"""
    if capacity <= 40:
        return D("1.5")
    if capacity <= 90:
        return D("2.5")
    if capacity <= 150:
        return D("2.3")
    return D("3.3")


def _site_staffing(
    children: ChildrenCounts,
    flags: StaffingFlags,
    capacity: int,
    is_branch: bool,
    branch_standard_time: bool = True,
) -> SiteStaffing:
    by_age = _age_staffing(children, flags)
    subtotal = excel_round(sum(by_age.values(), D(0)), 0)

    additions: dict[str, Decimal] = {}
    if is_branch:
        # 分園は 小計 + 保育標準時間 + 定員基準のみ（c〜gは本園分で計上）
        if branch_standard_time:
            additions["保育標準時間認定"] = D(str(ADDITION_STANDARD_TIME))
        capacity_add = _capacity_addition_branch(capacity)
    else:
        if flags.standard_time:
            additions["保育標準時間認定"] = D(str(ADDITION_STANDARD_TIME))
        if flags.chief:
            additions["主任保育士専任加算"] = D(str(ADDITION_CHIEF))
        if flags.clerical:
            additions["事務職員雇上費加算"] = D(str(ADDITION_CLERICAL))
        if flags.holiday:
            additions["休日保育加算"] = D(str(ADDITION_HOLIDAY))
        if flags.team_persons > 0:
            additions["チーム保育推進加算"] = D(flags.team_persons)
        if flags.nutrition_a:
            additions["栄養管理加算"] = D(str(ADDITION_NUTRITION))
        capacity_add = _capacity_addition_main(capacity)

    total = excel_round(subtotal + sum(additions.values(), D(0)) + capacity_add, 0)
    return SiteStaffing(
        by_age=by_age,
        subtotal=subtotal,
        additions=additions,
        capacity_addition=capacity_add,
        total=total,
    )


def calc_staffing(
    main_children: ChildrenCounts,
    flags: StaffingFlags,
    main_capacity: int,
    branch_children: ChildrenCounts | None = None,
    branch_capacity: int = 0,
    branch_standard_time: bool = True,
) -> StaffingResult:
    """基礎職員数と人数A/B（算定値）を計算する。"""
    main = _site_staffing(main_children, flags, main_capacity, is_branch=False)
    branch = None
    combined = main.total
    if branch_children is not None:
        branch = _site_staffing(
            branch_children, flags, branch_capacity, is_branch=True,
            branch_standard_time=branch_standard_time,
        )
        combined = main.total + branch.total

    persons_a = _persons(combined, 3)
    persons_b = _persons(combined, 5)
    return StaffingResult(
        main=main,
        branch=branch,
        combined_total=combined,
        persons_a_calc=persons_a,
        persons_b_calc=persons_b,
    )


def _persons(staffing_total: Decimal, divisor: int) -> int:
    """人数A/B: 1人未満四捨五入。四捨五入して0になる場合は1。"""
    rounded = int(excel_round(staffing_total / D(divisor), 0))
    return 1 if rounded == 0 else rounded
