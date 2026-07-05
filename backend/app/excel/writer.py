"""テンプレート保全を担保する共通書き込みユーティリティ。

- 数式セルへの上書きを禁止（テンプレートの自動計算を壊さない）
- 結合セルはアンカー（左上）のみに書き込む
- 生成後にテンプレートと数式セル集合が一致することを検証
"""

from datetime import date
from pathlib import Path

from openpyxl import Workbook, load_workbook
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.worksheet import Worksheet

TEMPLATE_PATH = Path(__file__).resolve().parent / "templates" / "195.xlsx"


class TemplateViolation(Exception):
    """テンプレートを壊す書き込みを検出した。"""


def load_template() -> Workbook:
    return load_workbook(TEMPLATE_PATH, data_only=False)


def merged_anchor(ws: Worksheet, coord: str) -> str:
    """座標が結合セル内ならアンカー（左上）座標を返す。"""
    cell = ws[coord]
    for rng in ws.merged_cells.ranges:
        if (
            rng.min_row <= cell.row <= rng.max_row
            and rng.min_col <= cell.column <= rng.max_col
        ):
            return f"{get_column_letter(rng.min_col)}{rng.min_row}"
    return coord


def set_value(ws: Worksheet, coord: str, value) -> None:
    """数式保護・結合セル解決つきの書き込み。"""
    anchor = merged_anchor(ws, coord)
    cell = ws[anchor]
    if cell.data_type == "f":
        raise TemplateViolation(f"{ws.title}!{anchor} は数式セルのため書き込めません")
    cell.value = value


def formula_cells(wb: Workbook) -> set[tuple[str, str]]:
    """（シート名, 座標）の数式セル集合。生成前後の比較検証に使う。"""
    result = set()
    for ws in wb.worksheets:
        for row in ws.iter_rows():
            for cell in row:
                if cell.data_type == "f":
                    result.add((ws.title, cell.coordinate))
    return result


def verify_formulas_intact(wb: Workbook, before: set[tuple[str, str]]) -> None:
    after = formula_cells(wb)
    if before != after:
        broken = before - after
        added = after - before
        raise TemplateViolation(
            f"数式セルが変化しました。消失: {sorted(broken)[:5]} 追加: {sorted(added)[:5]}"
        )


def wareki(d: date) -> str:
    """西暦日付 → 和暦表記（令和のみ対応）。"""
    reiwa = d.year - 2018
    year_str = "元" if reiwa == 1 else str(reiwa)
    return f"令和{year_str}年{d.month}月{d.day}日"


def wareki_year(fiscal_year: int) -> str:
    """年度（西暦）→ 令和年度表記。2026 → 令和8。"""
    reiwa = fiscal_year - 2018
    return "元" if reiwa == 1 else str(reiwa)


def wareki_ym(ym: str) -> str:
    """"YYYY-MM" → 令和◯年◯月（令和以前は西暦のまま表示）。"""
    if not ym:
        return ""
    year, month = map(int, ym.split("-"))
    if year >= 2019:
        return f"令和{year - 2018}年{month}月"
    if year >= 1989:
        return f"平成{year - 1988}年{month}月"
    return f"{year}年{month}月"
