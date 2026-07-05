from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session

from app.db import get_session
from app.engine.amounts import calc_kubun12_amount, calc_kubun3_amount
from app.engine.experience import calc_experience
from app.engine.rates import rates_ab
from app.engine.staffing import calc_staffing
from app.engine.types import StaffExperience
from app.models import ApplicationPlan
from app.services.context_builder import PlanNotReady, build_context
from app.services.validation import validate_plan

router = APIRouter(prefix="/api/plans", tags=["calculations"])


@router.get("/{plan_id}/calculation")
def get_calculation(plan_id: int, session: Session = Depends(get_session)) -> dict:
    """申請プランの全計算結果（ウィザードのライブ表示・確認画面用）。"""
    plan = session.get(ApplicationPlan, plan_id)
    if plan is None:
        raise HTTPException(404, "申請プランが見つかりません")
    try:
        ctx = build_context(session, plan)
    except PlanNotReady as e:
        raise HTTPException(422, str(e)) from e

    # 平均経験年数と加算率
    staff = [
        StaffExperience(
            name=s.name, is_fulltime=True, hire_ym="",
            prior_experience_months=(s.own_years + s.other_years) * 12 + s.own_months + s.other_months,
        )
        for s in ctx.staff_rows
    ]
    exp = calc_experience(staff, ctx.fiscal_year)
    rate_a, rate_b = rates_ab(exp.average_years)

    result: dict = {
        "experience": {
            "staff_count": exp.staff_count,
            "total_months": exp.total_months,
            "average_years": exp.average_years,
        },
        "rates": {"a": rate_a, "b": rate_b},
        "forms": _forms_to_generate(ctx),
    }

    # 基礎職員数・人数A/B
    if ctx.children_main is not None:
        staffing = calc_staffing(
            ctx.children_main, ctx.flags, ctx.capacity,
            ctx.children_branch if ctx.has_branch else None, ctx.branch_capacity,
        )
        result["staffing"] = {
            "main": _site_dict(staffing.main),
            "branch": _site_dict(staffing.branch) if staffing.branch else None,
            "combined_total": float(staffing.combined_total),
            "persons_a_calc": staffing.persons_a_calc,
            "persons_b_calc": staffing.persons_b_calc,
        }

        if ctx.apply_kubun3:
            kubun3 = calc_kubun3_amount(
                staffing.persons_a_calc,
                staffing.persons_b_calc,
                ctx.months,
                trained_a_count=ctx.trained_fukushunin + ctx.trained_encho,
                trained_b_count=ctx.trained_leader,
            )
            result["kubun3"] = {
                "persons_a_used": kubun3.persons_a_used,
                "persons_b_used": kubun3.persons_b_used,
                "amount_a": kubun3.amount_a,
                "amount_b": kubun3.amount_b,
                "total": kubun3.total,
            }

    if ctx.apply_kubun2 and ctx.averages is not None:
        kubun2 = calc_kubun12_amount(
            kubun=2, rate_a=rate_a, rate_b=rate_b,
            region=ctx.region_category, capacity=ctx.capacity,
            averages=ctx.averages, flags=ctx.flags, months=ctx.months,
            holiday_children_annual=ctx.holiday_children_annual,
        )
        result["kubun2"] = {
            "total": kubun2.total,
            "items": [
                {
                    "label": i.label,
                    "coefficient": float(i.coefficient),
                    "rate_points": float(i.rate_points),
                    "quantity": float(i.quantity),
                    "months": i.months,
                    "amount": float(i.amount),
                }
                for i in kubun2.items
            ],
        }

    return result


@router.get("/{plan_id}/validate")
def validate(plan_id: int, session: Session = Depends(get_session)) -> dict:
    plan = session.get(ApplicationPlan, plan_id)
    if plan is None:
        raise HTTPException(404, "申請プランが見つかりません")
    return {"issues": validate_plan(session, plan)}


def _forms_to_generate(ctx) -> list[str]:
    forms = ["様式1 加算率等認定申請書"]
    if not ctx.apply_kubun3:
        forms.append("様式2 キャリアパス要件届出書")
    if ctx.apply_kubun3:
        forms.append("様式3 加算算定対象人数等認定申請書")
    if ctx.prev_kubun2_applied or ctx.prev_kubun3_applied:
        forms.append("様式5 賃金改善の誓約書")
    if ctx.apply_kubun2 and not (ctx.prev_kubun2_applied or ctx.prev_kubun3_applied):
        forms.append("様式4 賃金改善計画書（現在未対応・今後対応予定）")
    return forms


def _site_dict(site) -> dict:
    return {
        "by_age": {k: float(v) for k, v in site.by_age.items()},
        "subtotal": float(site.subtotal),
        "additions": {k: float(v) for k, v in site.additions.items()},
        "capacity_addition": float(site.capacity_addition),
        "total": float(site.total),
    }
