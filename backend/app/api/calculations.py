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

    # 賃金改善要件チェック（区分2フル申請ルートのみ。様式4の○×判定の事前計算）
    if not ctx.simplified_route and (ctx.apply_kubun2 or ctx.apply_kubun3) and ctx.wage_rows:
        result["wage_checks"] = _wage_checks(ctx, result)

    return result


def _wage_checks(ctx, result: dict) -> list[dict]:
    from app.engine.wage_check import (
        check_base_year_level,
        check_half_base_salary,
        check_kubun2_total,
        check_kubun3_total,
    )

    rows = ctx.wage_rows
    improve_k2 = sum(w.improve_base + w.improve_allowance + w.improve_bonus for w in rows)
    improve_k3 = sum(w.kubun3_amount for w in rows)
    checks = []
    if ctx.apply_kubun2 and "kubun2" in result:
        checks.append(
            check_kubun2_total(improve_k2, ctx.welfare_increase_kubun2, result["kubun2"]["total"])
        )
    if ctx.apply_kubun3 and "kubun3" in result:
        checks.append(
            check_kubun3_total(improve_k3, ctx.welfare_increase_kubun3, result["kubun3"]["total"])
        )
    base_and_monthly = sum(w.improve_base + w.improve_allowance for w in rows) + improve_k3
    checks.append(check_half_base_salary(base_and_monthly, improve_k2 + improve_k3))

    # 様式4別添1の AD41 ≧ Q41 に相当
    current_adjusted = (
        sum(w.current_year_total for w in rows)
        - improve_k2
        - improve_k3
        - sum(w.regular_raise for w in rows)
        - ctx.current_jinkenhi_kaitei
        - sum(w.current_prev_remainder for w in rows)
    )
    base_adjusted = (
        sum(w.base_year_total for w in rows)
        - (ctx.base_year_kaizen_total - ctx.base_year_kaizen_welfare)
        - ctx.base_year_own_improvement
        - sum(w.base_prev_remainder for w in rows)
        + sum(w.base_next_year_payment for w in rows)
    )
    checks.append(check_base_year_level(current_adjusted, base_adjusted))

    return [
        {
            "name": c.name,
            "ok": c.ok,
            "left_label": c.left_label,
            "left_value": c.left_value,
            "right_label": c.right_label,
            "right_value": c.right_value,
            "message": c.message,
        }
        for c in checks
    ]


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
    if ctx.simplified_route:
        forms.append("様式5 賃金改善の誓約書")
    elif ctx.apply_kubun2 or ctx.apply_kubun3:
        forms.append("様式4 賃金改善計画書")
        forms.append("様式4別添1 賃金改善明細書（職員別）")
        if ctx.transfers:
            forms.append("様式4別添2 拠出・受入一覧表")
    return forms


def _site_dict(site) -> dict:
    return {
        "by_age": {k: float(v) for k, v in site.by_age.items()},
        "subtotal": float(site.subtotal),
        "additions": {k: float(v) for k, v in site.additions.items()},
        "capacity_addition": float(site.capacity_addition),
        "total": float(site.total),
    }
