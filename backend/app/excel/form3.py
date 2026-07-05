"""様式3「加算算定対象人数等認定申請書（区分3）」の書き込み。

基礎職員数（⑤）はエンジン計算値を記入する。
人数A/B（⑥）はテンプレートの数式（AA99/AA100）に任せる。
"""

from openpyxl.workbook import Workbook

from app.excel.context import ComputedResults, ExportContext
from app.excel.mapping import FORM3, SHEET3
from app.excel.writer import set_value, wareki, wareki_year


def write_form3(wb: Workbook, ctx: ExportContext, results: ComputedResults) -> None:
    ws = wb[SHEET3]
    m = FORM3
    set_value(
        ws, m["title"],
        f"令和{wareki_year(ctx.fiscal_year)}年度　加算算定対象人数等認定申請書（区分３（質の向上分））",
    )
    if ctx.application_date:
        set_value(ws, m["date"], wareki(ctx.application_date))
    set_value(ws, m["municipality"], ctx.municipality)
    set_value(ws, m["facility_name"], ctx.facility_name)
    set_value(ws, m["facility_type"], ctx.facility_type)
    _write_facility_number(ws, ctx, m)
    set_value(ws, m["founder"], ctx.founder)

    # 1. 研修修了者数
    set_value(ws, m["trained_a_fukushunin"], ctx.trained_fukushunin)
    set_value(ws, m["trained_b_leader"], ctx.trained_leader)
    set_value(ws, m["trained_a_encho"], ctx.trained_encho)

    # 賃金体系の整備・周知の誓約（○）
    set_value(ws, m["pledge"], "〇")

    # 2. 加算算定対象人数
    total_children = None
    if ctx.children_main is not None:
        c = ctx.children_main
        if ctx.children_branch is not None:
            b = ctx.children_branch
            counts = {
                "children_4plus": c.age_4plus + b.age_4plus,
                "children_3": c.age_3 + b.age_3,
                "children_1_2": c.age_1_2 + b.age_1_2,
                "children_0": c.age_0 + b.age_0,
            }
        else:
            counts = {
                "children_4plus": c.age_4plus,
                "children_3": c.age_3,
                "children_1_2": c.age_1_2,
                "children_0": c.age_0,
            }
        for key, value in counts.items():
            set_value(ws, m[key], int(value))
        total_children = sum(counts.values())

    set_value(ws, m["capacity"], ctx.capacity + (ctx.branch_capacity if ctx.has_branch else 0))

    # 3. 各種加算の適用状況（保育所ブロック: 有/無）
    flags = ctx.flags
    selections = {
        "kaizen_3yo": flags.kaizen_3yo,
        "kaizen_4yo": flags.kaizen_4yo,
        "kaizen_1yo": flags.kaizen_1yo,
        "standard_time": flags.standard_time,
        "chief": flags.chief,
        "clerical": flags.clerical,
        "holiday": flags.holiday,
        "team": flags.team_persons > 0,
        "nutrition_a": flags.nutrition_a,
    }
    col = m["additions_col"]
    for key, row in m["additions_rows"].items():
        set_value(ws, f"{col}{row}", "有" if selections[key] else "無")

    # 5. 基礎職員数（エンジン計算値）
    set_value(ws, m["base_staff_count"], int(results.base_staff_count))


def _write_facility_number(ws, ctx: ExportContext, m: dict) -> None:
    digits = [ch for ch in ctx.facility_number if ch.strip()]
    for col, ch in zip(m["facility_number_cols"], digits):
        set_value(ws, f"{col}{m['facility_number_row']}", ch)
