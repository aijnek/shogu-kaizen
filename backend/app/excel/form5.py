"""様式5「賃金改善の誓約書」の書き込み（前年度に区分2/3の適用を受けた施設の簡素化ルート）。

基本情報は様式3からの数式参照で自動反映される。
"""

from openpyxl.workbook import Workbook

from app.excel.context import ComputedResults, ExportContext
from app.excel.mapping import FORM5, SHEET5
from app.excel.writer import set_value, wareki, wareki_year


def write_form5(wb: Workbook, ctx: ExportContext, results: ComputedResults) -> None:
    ws = wb[SHEET5]
    m = FORM5
    set_value(ws, m["title"], f"令和{wareki_year(ctx.fiscal_year)}年度　賃金改善の誓約書")
    if ctx.apply_kubun2:
        set_value(ws, m["kubun2_amount"], results.kubun2_amount)
    if ctx.apply_kubun3:
        set_value(ws, m["kubun3_amount"], results.kubun3_amount)
    set_value(ws, m["pledge1"], "○")
    set_value(ws, m["pledge2"], "○")
    if ctx.application_date:
        set_value(ws, m["sign_date"], wareki(ctx.application_date))
    set_value(ws, m["operator_name"], ctx.operator_name)
    set_value(ws, m["representative"], ctx.representative)
