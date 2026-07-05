"""生成ファイルがテンプレートの構造（シート・結合セル・入力規則・数式）を保つことの検証。"""

import io

from openpyxl import load_workbook

from app.excel.generator import generate_workbook, workbook_bytes
from app.excel.writer import TEMPLATE_PATH
from tests.excel.test_generator import sample_context


def _structure(wb):
    return {
        ws.title: {
            "merged": len(ws.merged_cells.ranges),
            "validations": len(ws.data_validations.dataValidation),
            "formulas": sum(1 for row in ws.iter_rows() for c in row if c.data_type == "f"),
            "conditional": len(ws.conditional_formatting._cf_rules),
        }
        for ws in wb.worksheets
    }


def test_structure_preserved():
    template = load_workbook(TEMPLATE_PATH, data_only=False)
    wb, _ = generate_workbook(sample_context())
    generated = load_workbook(io.BytesIO(workbook_bytes(wb)), data_only=False)

    t, g = _structure(template), _structure(generated)
    assert list(t.keys()) == list(g.keys()), "シート構成が変化"
    for sheet in t:
        assert t[sheet] == g[sheet], f"{sheet} の構造が変化: {t[sheet]} != {g[sheet]}"
