"""申請書一式の生成オーケストレーション。

エンジンで計算 → 各様式へ書き込み → テンプレート保全検証 → Workbookを返す。
"""

import io

from openpyxl.workbook import Workbook

from app.excel.context import ComputedResults, ExportContext
from app.excel.form1 import write_form1
from app.excel.form2 import write_form2
from app.excel.form3 import write_form3
from app.excel.form5 import write_form5
from app.excel.writer import formula_cells, load_template, verify_formulas_intact


def compute_results(ctx: ExportContext) -> ComputedResults:
    """エンジンでの一括計算。"""
    from app.engine.amounts import calc_kubun12_amount, calc_kubun3_amount
    from app.engine.experience import calc_experience
    from app.engine.rates import rates_ab
    from app.engine.staffing import calc_staffing
    from app.engine.types import StaffExperience

    results = ComputedResults()

    # 平均経験年数（様式1はExcel数式でも計算されるが、UI表示・検証用に計算）
    staff = [
        StaffExperience(
            name=s.name,
            is_fulltime=True,
            hire_ym="",
            prior_experience_months=(s.own_years + s.other_years) * 12 + s.own_months + s.other_months,
        )
        for s in ctx.staff_rows
    ]
    exp = calc_experience(staff, ctx.fiscal_year)
    results.average_years = exp.average_years
    results.rate_a, results.rate_b = rates_ab(exp.average_years)

    # 基礎職員数・人数A/B
    if ctx.children_main is not None:
        staffing = calc_staffing(
            ctx.children_main,
            ctx.flags,
            ctx.capacity,
            ctx.children_branch if ctx.has_branch else None,
            ctx.branch_capacity,
        )
        results.base_staff_count = staffing.combined_total
        results.persons_a_calc = staffing.persons_a_calc
        results.persons_b_calc = staffing.persons_b_calc

    # 区分2見込額
    if ctx.apply_kubun2 and ctx.averages is not None:
        kubun2 = calc_kubun12_amount(
            kubun=2,
            rate_a=results.rate_a,
            rate_b=results.rate_b,
            region=ctx.region_category,
            capacity=ctx.capacity,
            averages=ctx.averages,
            flags=ctx.flags,
            months=ctx.months,
            holiday_children_annual=ctx.holiday_children_annual,
        )
        results.kubun2_amount = kubun2.total

    # 区分3見込額
    if ctx.apply_kubun3:
        trained_a = ctx.trained_fukushunin + ctx.trained_encho
        kubun3 = calc_kubun3_amount(
            results.persons_a_calc,
            results.persons_b_calc,
            ctx.months,
            trained_a_count=trained_a,
            trained_b_count=ctx.trained_leader,
        )
        results.kubun3_amount = kubun3.total

    return results


def generate_workbook(ctx: ExportContext) -> tuple[Workbook, ComputedResults]:
    """申請書一式（様式1〜5）を生成する。"""
    results = compute_results(ctx)
    wb = load_template()
    before = formula_cells(wb)

    write_form1(wb, ctx)
    # 様式2: 区分3申請時は提出不要（キャリアパス要件はみなし適合）
    if not ctx.apply_kubun3:
        write_form2(wb, ctx)
    if ctx.apply_kubun3:
        write_form3(wb, ctx, results)
    if ctx.simplified_route:
        # 前年度に区分2/3の適用を受けている場合は誓約書（様式5）で簡素化
        write_form5(wb, ctx, results)
    elif ctx.apply_kubun2 or ctx.apply_kubun3:
        # 新規申請: 賃金改善計画書（様式4+別添1、配分がある場合は別添2）
        from app.excel.form4 import write_form4, write_form4_a1, write_form4_a2

        write_form4(wb, ctx, results)
        write_form4_a1(wb, ctx)
        if ctx.transfers:
            write_form4_a2(wb, ctx)

    verify_formulas_intact(wb, before)
    return wb, results


def workbook_bytes(wb: Workbook) -> bytes:
    buf = io.BytesIO()
    wb.save(buf)
    return buf.getvalue()


def output_filename(ctx: ExportContext) -> str:
    from app.excel.writer import wareki_year

    return f"令和{wareki_year(ctx.fiscal_year)}年度_処遇改善等加算申請_{ctx.facility_name}.xlsx"
