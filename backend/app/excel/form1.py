"""様式1「加算率等認定申請書」の書き込み。

数式（平均経験年数P141、加算率F17/F149、加算率計AI列）はテンプレートに温存し、
入力セルのみ書き込む。加算率(c)は公定価格表（koteikakaku.json）から引いて記入する。
"""

from openpyxl.workbook import Workbook

from app.engine import rates
from app.excel.context import ExportContext
from app.excel.mapping import FORM1, SHEET1
from app.excel.writer import TemplateViolation, set_value, wareki, wareki_year, wareki_ym


def write_form1(wb: Workbook, ctx: ExportContext) -> None:
    ws = wb[SHEET1]
    m = FORM1

    set_value(ws, m["title"], f"令和{wareki_year(ctx.fiscal_year)}年度加算率等認定申請書（処遇改善等加算）")
    if ctx.application_date:
        set_value(ws, m["date"], wareki(ctx.application_date))
    set_value(ws, m["municipality"], ctx.municipality)
    set_value(ws, m["facility_name"], ctx.facility_name)
    set_value(ws, m["facility_type"], ctx.facility_type)
    _write_facility_number(ws, ctx.facility_number, m["facility_number_row"], m["facility_number_cols"])
    set_value(ws, m["founder"], ctx.founder)

    set_value(ws, m["career_path"], "適" if ctx.career_path_ok else "否")
    set_value(ws, m["capacity"], ctx.capacity)
    set_value(ws, m["region"], m["region_labels"][ctx.region_category])
    if ctx.opening_date:
        set_value(ws, m["opening_date"], wareki(ctx.opening_date))
    set_value(ws, m["kubun2_flag"], "適" if ctx.apply_kubun2 else "否")

    _write_staff_table(ws, ctx)
    _write_rate_c(ws, ctx)


def _write_facility_number(ws, number: str, row: int, cols: list[str]) -> None:
    digits = [ch for ch in number if ch.strip()]
    if len(digits) > len(cols):
        raise TemplateViolation(f"施設番号が{len(cols)}桁を超えています: {number}")
    for col, ch in zip(cols, digits):
        set_value(ws, f"{col}{row}", ch)


def _write_staff_table(ws, ctx: ExportContext) -> None:
    m = FORM1
    first, last = m["staff_first_row"], m["staff_last_row"]
    max_rows = last - first + 1
    if len(ctx.staff_rows) > max_rows:
        raise TemplateViolation(
            f"職員数が様式1の上限（{max_rows}人）を超えています: {len(ctx.staff_rows)}人"
        )
    cols = m["staff_cols"]
    for i, s in enumerate(ctx.staff_rows):
        r = first + i
        set_value(ws, f"{cols['name']}{r}", s.name)
        set_value(ws, f"{cols['job']}{r}", s.job)
        set_value(ws, f"{cols['own_years']}{r}", s.own_years)
        set_value(ws, f"{cols['own_months']}{r}", s.own_months)
        set_value(ws, f"{cols['other_years']}{r}", s.other_years)
        set_value(ws, f"{cols['other_months']}{r}", s.other_months)
        if s.qualification_ym:
            set_value(ws, f"{cols['qualification_date']}{r}", wareki_ym(s.qualification_ym))


def _write_rate_c(ws, ctx: ExportContext) -> None:
    """(4)加算率の表: 適用のある項目の行に加算率(c)を記入する。"""
    m = FORM1
    col = m["rate_c_col"]
    rows = m["hoikusho_rows"]
    region = ctx.region_category

    def put(key: str, value) -> None:
        set_value(ws, f"{col}{rows[key]}", float(value))

    # 基本分単価（8行、定員・地域区分で決まるため常に記入）
    for time_key in ("標準", "短時間"):
        for age_key in ("4歳以上児", "3歳児", "1,2歳児", "乳児"):
            unit = rates.basic_unit(region, ctx.capacity, age_key, time_key)
            put(f"basic_{time_key}_{age_key}", unit["加算率c"])

    flags = ctx.flags
    if flags.kaizen_3yo:
        put("kaizen_3yo", rates.haichi_kaizen_unit(region, "3歳児")["加算率c"])
    if flags.kaizen_4yo:
        put("kaizen_4yo", rates.haichi_kaizen_unit(region, "4歳以上児")["加算率c"])
    if flags.kaizen_1yo:
        put("kaizen_1yo", rates.haichi_kaizen_unit(region, "1歳児")["加算率c"])
    if flags.holiday and ctx.holiday_children_annual > 0:
        put("holiday", rates.holiday_unit(region, ctx.holiday_children_annual)["加算率c"])
    if flags.team_persons > 0:
        put("team", rates.team_unit(region, ctx.capacity)["加算率c"])
    if flags.chief:
        put("chief", rates.flat_unit("主任保育士専任加算")["加算率c"])
    if flags.clerical:
        put("clerical", rates.flat_unit("事務職員雇上費加算")["加算率c"])
    if flags.nutrition_a:
        put("nutrition_a", rates.flat_unit("栄養管理加算", "A")["加算率c"])

    # 分園の基本分単価
    if ctx.has_branch:
        branch_rows = m["branch_rows"]
        for time_key in ("標準", "短時間"):
            for age_key in ("4歳以上児", "3歳児", "1,2歳児", "乳児"):
                unit = rates.basic_unit(region, ctx.branch_capacity, age_key, time_key)
                set_value(
                    ws,
                    f"{col}{branch_rows[f'basic_{time_key}_{age_key}']}",
                    float(unit["加算率c"]),
                )
