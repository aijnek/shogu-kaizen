"""様式2「キャリアパス要件届出書」の書き込み。

基本情報は様式1からの数式参照で自動反映されるため、届出日・要件チェック・署名のみ。
区分3を申請する場合は提出不要（generator側で生成有無を判断）。
"""

from openpyxl.workbook import Workbook

from app.excel.context import ExportContext
from app.excel.mapping import FORM2, SHEET2
from app.excel.writer import set_value, wareki, wareki_year


def write_form2(wb: Workbook, ctx: ExportContext) -> None:
    ws = wb[SHEET2]
    m = FORM2
    set_value(ws, m["title"], f"令和{wareki_year(ctx.fiscal_year)}年度キャリアパス要件届出書")
    if ctx.application_date:
        set_value(ws, m["date"], wareki(ctx.application_date))
        set_value(ws, m["sign_date"], wareki(ctx.application_date))
    # ①賃金体系等の要件・②資質向上の取組（該当に○）
    set_value(ws, m["requirement1"], "○")
    set_value(ws, m["requirement2"], "○")
    set_value(ws, m["operator_name"], ctx.operator_name)
    set_value(ws, m["representative"], ctx.representative)
