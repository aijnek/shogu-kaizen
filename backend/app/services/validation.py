"""ステップ別の業務チェック（ウィザードの遷移時・生成前に呼ぶ）。"""

import re

from sqlmodel import Session, select

from app.models import ApplicationPlan, ChildrenEstimate, Facility, Staff, StaffWage

YM_PATTERN = re.compile(r"^\d{4}-(0[1-9]|1[0-2])$")


def validate_plan(session: Session, plan: ApplicationPlan) -> list[dict]:
    issues: list[dict] = []

    def add(step: int, field: str, message: str) -> None:
        issues.append({"step": step, "field": field, "message": message})

    facility = session.get(Facility, plan.facility_id)
    if facility is None:
        add(2, "facility", "施設情報が登録されていません")
    else:
        if not facility.name:
            add(2, "name", "施設名を入力してください")
        if not facility.municipality:
            add(2, "municipality", "市区町村を入力してください（地域区分の判定に必要です）")
        if facility.capacity <= 0:
            add(2, "capacity", "利用定員を入力してください")
        if facility.has_branch and facility.branch_capacity <= 0:
            add(2, "branch_capacity", "分園の利用定員を入力してください")
        if not facility.operator_name:
            add(2, "operator_name", "事業者名を入力してください（誓約書・届出書の署名に使います）")
        if not facility.representative:
            add(2, "representative", "代表者名を入力してください")

    staff = list(session.exec(select(Staff).where(Staff.plan_id == plan.id)).all())
    fulltime = [s for s in staff if s.is_fulltime]
    if not fulltime:
        add(4, "staff", "常勤職員を1人以上登録してください（平均経験年数の算定に必要です）")
    for s in fulltime:
        if not s.name:
            add(4, "staff.name", "氏名が空欄の職員がいます")
        if s.hire_ym and not YM_PATTERN.match(s.hire_ym):
            add(4, "staff.hire_ym", f"{s.name}: 採用年月の形式が正しくありません（例: 2020-04）")
        if not s.hire_ym and s.prior_experience_months == 0:
            add(4, "staff.hire_ym", f"{s.name}: 採用年月または他施設の経験を入力してください")

    children = list(
        session.exec(
            select(ChildrenEstimate).where(
                ChildrenEstimate.plan_id == plan.id,
                ChildrenEstimate.is_actual == False,  # noqa: E712
            )
        ).all()
    )
    april_total = sum(c.count for c in children if c.month == 4)
    if april_total <= 0:
        add(5, "children", "4月の児童数見込を入力してください（基礎職員数の算定に必要です）")

    if plan.apply_kubun3:
        if plan.trained_fukushunin + plan.trained_encho + plan.trained_leader <= 0:
            add(6, "trained", "区分3を申請する場合は研修修了者数を1人以上入力してください")

    if plan.has_holiday_addition and plan.holiday_children_annual <= 0:
        add(6, "holiday_children_annual", "休日保育加算を適用する場合は年間延べ利用子ども数を入力してください")

    # 区分2フル申請（様式4群）の場合は賃金明細が必要
    if (plan.apply_kubun2 or plan.apply_kubun3) and not (
        plan.prev_kubun2_applied or plan.prev_kubun3_applied
    ):
        wages = list(
            session.exec(
                select(StaffWage).join(Staff, Staff.id == StaffWage.staff_id).where(Staff.plan_id == plan.id)
            ).all()
        )
        if not wages:
            add(7, "wages", "賃金改善計画（職員別の賃金明細）を入力してください（新規申請では様式4別添1が必要です）")
        else:
            filled = [w for w in wages if w.base_year_total > 0 or w.current_year_total > 0]
            if not filled:
                add(7, "wages", "職員の基準年度・当年度の賃金額を入力してください")

    return issues
