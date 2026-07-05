"""様式4群（賃金改善計画書・別添1・別添2）の生成テスト（区分2フル申請ルート）。"""

import io

import pytest
from openpyxl import load_workbook

from app.excel.context import TransferRow, WageRow
from app.excel.generator import compute_results, generate_workbook, workbook_bytes
from app.excel.mapping import SHEET2, SHEET4, SHEET4_A1, SHEET4_A2, SHEET5
from tests.excel.test_generator import sample_context


def full_route_context():
    """新規申請（前年度適用なし）+ 区分2+3 + 配分あり。"""
    ctx = sample_context(prev_kubun2_applied=False, prev_kubun3_applied=False)
    ctx.wage_rows = [
        WageRow(
            name="佐藤太郎", job="保育士", qualification="保育士資格",
            experience_years=12, is_fulltime=True, fte=1.0,
            base_year_total=4_200_000, current_year_total=4_800_000,
            improve_base=240_000, improve_allowance=60_000, improve_bonus=100_000,
            kubun3_amount=480_000, kubun3_title="副主任保育士", kubun3_items="役職手当",
            regular_raise=50_000,
        ),
        WageRow(
            name="鈴木一子", job="保育士", qualification="保育士資格",
            experience_years=4, is_fulltime=True, fte=1.0,
            base_year_total=3_300_000, current_year_total=3_700_000,
            improve_base=180_000, improve_allowance=40_000, improve_bonus=80_000,
            regular_raise=40_000,
        ),
        WageRow(
            name="パート花子", job="調理員", qualification="その他",
            experience_years=2, is_fulltime=False, fte=0.5,
            base_year_total=1_200_000, current_year_total=1_300_000,
            improve_base=50_000, improve_allowance=0, improve_bonus=20_000,
        ),
    ]
    ctx.base_year_kaizen_total = 1_800_000
    ctx.base_year_kaizen_welfare = 270_000
    ctx.base_year_own_improvement = 0
    ctx.current_jinkenhi_kaitei = 300_000
    ctx.welfare_increase_kubun2 = 120_000
    ctx.welfare_increase_kubun3 = 70_000
    ctx.own_improvement_description = "リーダー手当の新設"
    ctx.own_improvement_basis = "月額5,000円×2名×12月"
    ctx.transfers = [
        TransferRow(prefecture="神奈川県", municipality="横浜市", facility_name="ひまわり保育園", contribution=500_000, receipt=0),
        TransferRow(prefecture="神奈川県", municipality="川崎市", facility_name="たんぽぽ保育園", contribution=0, receipt=200_000),
    ]
    return ctx


@pytest.fixture(scope="module")
def generated():
    ctx = full_route_context()
    wb, results = generate_workbook(ctx)
    reloaded = load_workbook(io.BytesIO(workbook_bytes(wb)), data_only=False)
    return ctx, results, reloaded


def test_form4_amounts(generated):
    ctx, results, wb = generated
    ws = wb[SHEET4]
    assert ws["N12"].value == results.kubun2_amount
    assert ws["W12"].value == results.kubun3_amount
    assert ws["N15"].value == 120_000
    assert ws["W15"].value == 70_000
    assert ws["J33"].value == "リーダー手当の新設"
    assert ws["N38"].value == 500_000
    assert ws["N39"].value == 200_000
    # 判定・参照数式は温存
    assert str(ws["N13"].value).startswith("=")
    assert str(ws["AJ11"].value).startswith("=IFERROR")


def test_form4_a1_staff_rows(generated):
    ctx, results, wb = generated
    ws = wb[SHEET4_A1]
    assert ws["AF1"].value == "さくら保育園"
    assert ws["B11"].value == "佐藤太郎"
    assert ws["E11"].value == "○"
    assert ws["G11"].value == "保育士資格"
    assert ws["H11"].value == 12
    assert ws["I11"].value == "常勤"
    assert ws["K11"].value == 4_200_000
    assert ws["S11"].value == 4_800_000
    assert ws["U11"].value == 240_000
    assert ws["V11"].value == 60_000
    assert ws["W11"].value == 100_000
    assert ws["X11"].value == 480_000
    assert ws["Y11"].value == "副主任保育士"
    assert ws["AA11"].value == 50_000
    # 非常勤職員
    assert ws["B13"].value == "パート花子"
    assert ws["I13"].value == "非常勤"
    assert ws["J13"].value == 0.5
    # 施設単位の値（合計行）
    assert ws["L41"].value == 1_800_000
    assert ws["M41"].value == 270_000
    assert ws["AB41"].value == 300_000
    # 合計・判定数式は温存
    assert str(ws["T41"].value).startswith("=SUM")
    assert str(ws["AD41"].value).startswith("=")
    assert str(ws["X43"].value).startswith("=")


def test_form4_a2_transfers(generated):
    ctx, results, wb = generated
    ws = wb[SHEET4_A2]
    assert ws["E2"].value == "さくら保育園"
    assert ws["D9"].value == "ひまわり保育園"
    assert ws["E9"].value == 500_000
    assert ws["D10"].value == "たんぽぽ保育園"
    assert ws["F10"].value == 200_000
    assert str(ws["E18"].value).startswith("=SUM")


def test_form5_not_written_in_full_route(generated):
    ctx, results, wb = generated
    ws = wb[SHEET5]
    assert ws["K11"].value is None  # 誓約書は簡素化ルートのみ


def test_wage_check_values():
    """区分2の改善等見込総額チェックのロジック確認（様式4のAJ11相当）。"""
    ctx = full_route_context()
    results = compute_results(ctx)
    improve_k2 = sum(w.improve_base + w.improve_allowance + w.improve_bonus for w in ctx.wage_rows)
    assert improve_k2 == 770_000
    # 区分2見込額（1,300万円超）に対して77万+12万では不足 → 様式4上で×になるケース
    assert improve_k2 + ctx.welfare_increase_kubun2 < results.kubun2_amount


def test_staff_overflow_form4a1():
    from app.excel.writer import TemplateViolation

    ctx = full_route_context()
    ctx.wage_rows = [
        WageRow(name=f"職員{i}", job="保育士", qualification="保育士資格",
                experience_years=1, is_fulltime=True, fte=1.0)
        for i in range(31)
    ]
    with pytest.raises(TemplateViolation):
        generate_workbook(ctx)
