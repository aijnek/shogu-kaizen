"""DBのモデル → Excel生成・計算用の ExportContext への変換。"""

from datetime import date
from decimal import Decimal

from sqlmodel import Session, select

from app.engine.amounts import ChildrenAverages
from app.engine.children_estimate import MONTHS_ORDER, average_children
from app.engine.experience import months_between
from app.engine.types import ChildrenCounts, StaffingFlags
from app.excel.context import ExportContext, StaffRow
from app.models import ApplicationPlan, ChildrenEstimate, Facility, Staff


class PlanNotReady(Exception):
    """必須データが未入力で計算・生成できない。"""


def build_context(session: Session, plan: ApplicationPlan) -> ExportContext:
    facility = session.get(Facility, plan.facility_id)
    if facility is None:
        raise PlanNotReady("施設情報が登録されていません")

    staff = list(session.exec(select(Staff).where(Staff.plan_id == plan.id)).all())
    children = list(
        session.exec(
            select(ChildrenEstimate).where(
                ChildrenEstimate.plan_id == plan.id,
                ChildrenEstimate.is_actual == False,  # noqa: E712
            )
        ).all()
    )

    base = date(plan.fiscal_year, 4, 1)
    staff_rows = []
    for s in staff:
        if not s.is_fulltime:
            continue
        own = months_between(s.hire_ym, base)
        staff_rows.append(
            StaffRow(
                name=s.name,
                job=s.job_title,
                own_years=own // 12,
                own_months=own % 12,
                other_years=s.prior_experience_months // 12,
                other_months=s.prior_experience_months % 12,
                qualification_ym=s.qualification_ym,
            )
        )

    flags = StaffingFlags(
        kaizen_4yo=plan.kaizen_4yo,
        kaizen_3yo=plan.kaizen_3yo,
        kaizen_1yo=plan.kaizen_1yo,
        standard_time=plan.has_standard_time,
        chief=plan.has_chief_addition,
        clerical=plan.has_clerical_addition,
        holiday=plan.has_holiday_addition,
        team_persons=Decimal(str(plan.team_childcare_persons)),
        nutrition_a=plan.has_nutrition_a,
    )

    return ExportContext(
        municipality=facility.municipality,
        facility_name=facility.name,
        facility_type="保育所",
        facility_number=facility.facility_number,
        founder=facility.founder,
        operator_name=facility.operator_name,
        representative=facility.representative,
        capacity=facility.capacity,
        region_category=facility.region_category,
        has_branch=facility.has_branch,
        branch_capacity=facility.branch_capacity,
        fiscal_year=plan.fiscal_year,
        application_date=plan.application_date,
        career_path_ok=plan.career_path_ok,
        apply_kubun2=plan.apply_kubun2,
        apply_kubun3=plan.apply_kubun3,
        prev_kubun2_applied=plan.prev_kubun2_applied,
        prev_kubun3_applied=plan.prev_kubun3_applied,
        months=plan.improvement_months,
        holiday_children_annual=plan.holiday_children_annual,
        staff_rows=staff_rows,
        children_main=_point_counts(children, "main"),
        children_branch=_point_counts(children, "branch") if facility.has_branch else None,
        averages=_averages(children, plan.improvement_months),
        flags=flags,
        trained_fukushunin=plan.trained_fukushunin,
        trained_leader=plan.trained_leader,
        trained_encho=plan.trained_encho,
    )


_AGE_TO_ATTR = {
    "0歳": "age_0",
    "1歳": "age_1_2",  # 1,2歳児に合算（age_1 は別途）
    "2歳": "age_1_2",
    "3歳": "age_3",
    "4歳以上": "age_4plus",
}


def _point_counts(children: list[ChildrenEstimate], site: str) -> ChildrenCounts:
    """基礎職員数の算定用: 4月（年度当初）の年齢別児童数（標準+短時間合計）。"""
    counts = ChildrenCounts()
    for c in children:
        if c.site != site or c.month != 4:
            continue
        attr = _AGE_TO_ATTR.get(c.age_group)
        if attr is None:
            continue
        setattr(counts, attr, getattr(counts, attr) + Decimal(c.count))
        if c.age_group == "1歳":
            counts.age_1 += Decimal(c.count)
    return counts


def _averages(children: list[ChildrenEstimate], months: int) -> ChildrenAverages:
    """区分2見込額用: 年齢区分×標準/短時間の見込平均利用子ども数（本園+分園）。"""
    result = ChildrenAverages(standard=ChildrenCounts(), short=ChildrenCounts())
    for time_category, target in (("標準", result.standard), ("短時間", result.short)):
        for age_group, attr in (("4歳以上", "age_4plus"), ("3歳", "age_3"), ("0歳", "age_0")):
            monthly = _monthly_totals(children, time_category, [age_group])
            setattr(target, attr, average_children(monthly, months))
        # 1,2歳児は合算した月次系列から平均を取る
        monthly_12 = _monthly_totals(children, time_category, ["1歳", "2歳"])
        target.age_1_2 = average_children(monthly_12, months)
        monthly_1 = _monthly_totals(children, time_category, ["1歳"])
        target.age_1 = average_children(monthly_1, months)
    return result


def _monthly_totals(
    children: list[ChildrenEstimate], time_category: str, age_groups: list[str]
) -> list[int]:
    by_month = dict.fromkeys(MONTHS_ORDER, 0)
    for c in children:
        if c.time_category == time_category and c.age_group in age_groups:
            by_month[c.month] += c.count
    return [by_month[m] for m in MONTHS_ORDER]
