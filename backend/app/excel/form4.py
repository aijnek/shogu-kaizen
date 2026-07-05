"""様式4「賃金改善計画書（まとめ）」+ 別添1・別添2 の書き込み。

まとめの改善総額・基準年度比較・判定（○×）はすべて別添1参照の数式なので温存し、
見込額・事業主負担・施設独自改善・配分のみ書き込む。
"""

from openpyxl.workbook import Workbook

from app.excel.context import ComputedResults, ExportContext
from app.excel.mapping import FORM4, FORM4_A1, FORM4_A2, SHEET4, SHEET4_A1, SHEET4_A2
from app.excel.writer import TemplateViolation, set_value, wareki_year


def write_form4(wb: Workbook, ctx: ExportContext, results: ComputedResults) -> None:
    ws = wb[SHEET4]
    m = FORM4
    set_value(ws, m["title"], f"令和{wareki_year(ctx.fiscal_year)}年度賃金改善計画書（処遇改善等加算）")
    if ctx.apply_kubun2:
        set_value(ws, m["kubun2_amount"], results.kubun2_amount)
        set_value(ws, m["welfare_kubun2"], ctx.welfare_increase_kubun2)
    if ctx.apply_kubun3:
        set_value(ws, m["kubun3_amount"], results.kubun3_amount)
        set_value(ws, m["welfare_kubun3"], ctx.welfare_increase_kubun3)
    if ctx.own_improvement_description:
        set_value(ws, m["own_improvement_description"], ctx.own_improvement_description)
    if ctx.own_improvement_basis:
        set_value(ws, m["own_improvement_basis"], ctx.own_improvement_basis)
    if ctx.transfers:
        set_value(ws, m["transfer_out"], sum(t.contribution for t in ctx.transfers))
        set_value(ws, m["transfer_in"], sum(t.receipt for t in ctx.transfers))


def write_form4_a1(wb: Workbook, ctx: ExportContext) -> None:
    ws = wb[SHEET4_A1]
    m = FORM4_A1
    set_value(ws, m["facility_name"], ctx.facility_name)

    first, last = m["staff_first_row"], m["staff_last_row"]
    max_rows = last - first + 1
    if len(ctx.wage_rows) > max_rows:
        raise TemplateViolation(
            f"職員数が様式4別添1の上限（{max_rows}人）を超えています: {len(ctx.wage_rows)}人"
        )

    cols = m["staff_cols"]
    for i, w in enumerate(ctx.wage_rows):
        r = first + i

        def put(key: str, value) -> None:
            set_value(ws, f"{cols[key]}{r}", value)

        put("name", w.name)
        put("improve", "○" if w.improve else "×")
        put("job", w.job)
        if w.qualification:
            put(
                "qualification",
                w.qualification if w.qualification in m["qualification_options"] else "その他",
            )
        put("experience_years", w.experience_years)
        put("employment", "常勤" if w.is_fulltime else "非常勤")
        put("fte", w.fte if not w.is_fulltime else 1.0)
        put("base_year_total", w.base_year_total)
        if w.base_prev_remainder:
            put("base_prev_remainder", w.base_prev_remainder)
        if w.base_next_year_payment:
            put("base_next_year_payment", w.base_next_year_payment)
        put("current_year_total", w.current_year_total)
        put("improve_base", w.improve_base)
        put("improve_allowance", w.improve_allowance)
        put("improve_bonus", w.improve_bonus)
        if w.kubun3_amount:
            put("kubun3_amount", w.kubun3_amount)
            put("kubun3_title", w.kubun3_title)
            put("kubun3_items", w.kubun3_items)
        if w.regular_raise:
            put("regular_raise", w.regular_raise)
        if w.current_prev_remainder:
            put("current_prev_remainder", w.current_prev_remainder)
        if w.note:
            put("note", w.note)

    # 施設単位の値（合計行41の入力セル）
    set_value(ws, m["base_year_kaizen_total"], ctx.base_year_kaizen_total)
    set_value(ws, m["base_year_kaizen_welfare"], ctx.base_year_kaizen_welfare)
    set_value(ws, m["base_year_own_improvement"], ctx.base_year_own_improvement)
    if ctx.base_year_jinkenhi_kaitei:
        set_value(ws, m["base_year_jinkenhi_kaitei"], ctx.base_year_jinkenhi_kaitei)
    set_value(ws, m["current_jinkenhi_kaitei"], ctx.current_jinkenhi_kaitei)


def write_form4_a2(wb: Workbook, ctx: ExportContext) -> None:
    ws = wb[SHEET4_A2]
    m = FORM4_A2
    set_value(ws, m["facility_name"], ctx.facility_name)
    max_rows = m["last_row"] - m["first_row"] + 1
    if len(ctx.transfers) > max_rows:
        raise TemplateViolation(
            f"配分先の施設数が様式4別添2の上限（{max_rows}件）を超えています: {len(ctx.transfers)}件"
        )
    cols = m["cols"]
    for i, t in enumerate(ctx.transfers):
        r = m["first_row"] + i
        set_value(ws, f"{cols['number']}{r}", i + 1)
        set_value(ws, f"{cols['prefecture']}{r}", t.prefecture)
        set_value(ws, f"{cols['municipality']}{r}", t.municipality)
        set_value(ws, f"{cols['facility_name']}{r}", t.facility_name)
        if t.contribution:
            set_value(ws, f"{cols['contribution']}{r}", t.contribution)
        if t.receipt:
            set_value(ws, f"{cols['receipt']}{r}", t.receipt)
