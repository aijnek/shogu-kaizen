"""申請書一式の生成テスト。

生成したxlsxを読み戻して、値の書き込み位置・数式温存・
様式1の数式が期待通りの入力を参照できる状態かを検証する。
"""

import io
from datetime import date
from decimal import Decimal

import pytest
from openpyxl import load_workbook

from app.engine.amounts import ChildrenAverages
from app.engine.types import ChildrenCounts, StaffingFlags
from app.excel.context import ExportContext, StaffRow
from app.excel.generator import compute_results, generate_workbook, workbook_bytes
from app.excel.mapping import SHEET1, SHEET2, SHEET3, SHEET5


def sample_context(**overrides) -> ExportContext:
    children = ChildrenCounts(
        age_4plus=Decimal(40), age_3=Decimal(30),
        age_1_2=Decimal(40), age_1=Decimal(30), age_0=Decimal(10),
    )
    defaults = dict(
        municipality="横浜市",
        facility_name="さくら保育園",
        facility_type="保育所",
        facility_number="1234567890123",
        founder="社会福祉法人さくら会",
        operator_name="社会福祉法人さくら会",
        representative="理事長　佐藤花子",
        capacity=100,
        region_category="16/100地域",
        opening_date=date(2010, 4, 1),
        fiscal_year=2026,
        application_date=date(2026, 7, 5),
        career_path_ok=True,
        apply_kubun2=True,
        apply_kubun3=True,
        prev_kubun2_applied=True,
        prev_kubun3_applied=True,
        months=12,
        staff_rows=[
            StaffRow(name="佐藤太郎", job="保育士", own_years=10, own_months=3, other_years=2, other_months=4, qualification_ym="2013-03"),
            StaffRow(name="鈴木一子", job="保育士", own_years=3, own_months=11, other_years=0, other_months=0),
            StaffRow(name="高橋次郎", job="調理員", own_years=1, own_months=6, other_years=3, other_months=6),
        ],
        children_main=children,
        averages=ChildrenAverages(
            standard=ChildrenCounts(age_4plus=Decimal(30), age_3=Decimal(20), age_1_2=Decimal(30), age_1=Decimal(20), age_0=Decimal(8)),
            short=ChildrenCounts(age_4plus=Decimal(10), age_3=Decimal(10), age_1_2=Decimal(10), age_1=Decimal(10), age_0=Decimal(2)),
        ),
        flags=StaffingFlags(
            kaizen_4yo=True, kaizen_3yo=True, kaizen_1yo=True,
            standard_time=True, chief=True, clerical=True,
            team_persons=Decimal(2), nutrition_a=True,
        ),
        trained_fukushunin=4,
        trained_leader=5,
        trained_encho=1,
    )
    defaults.update(overrides)
    return ExportContext(**defaults)


@pytest.fixture(scope="module")
def generated():
    ctx = sample_context()
    wb, results = generate_workbook(ctx)
    # 保存→読み戻しで検証（保存時の破損も検出）
    reloaded = load_workbook(io.BytesIO(workbook_bytes(wb)), data_only=False)
    return ctx, results, reloaded


def test_form1_basic_info(generated):
    ctx, results, wb = generated
    ws = wb[SHEET1]
    assert ws["B2"].value == "令和8年度加算率等認定申請書（処遇改善等加算）"
    assert ws["U6"].value == "令和8年7月5日"
    assert ws["U7"].value == "横浜市"
    assert ws["U8"].value == "さくら保育園"
    assert ws["U9"].value == "保育所"
    assert ws["U10"].value == "1"
    assert ws["AG10"].value == "3"
    assert ws["U11"].value == "社会福祉法人さくら会"
    assert ws["C17"].value == "適"
    assert ws["G21"].value == 100
    assert ws["Q21"].value == "100分の16地域"
    assert ws["C149"].value == "適"


def test_form1_staff_rows(generated):
    ctx, results, wb = generated
    ws = wb[SHEET1]
    assert ws["D25"].value == "佐藤太郎"
    assert ws["H25"].value == "保育士"
    assert ws["K25"].value == 10
    assert ws["O25"].value == 3
    assert ws["Q25"].value == 2
    assert ws["U25"].value == 4
    assert ws["AA25"].value == "平成25年3月"
    assert ws["D27"].value == "高橋次郎"
    # 数式列は温存
    assert str(ws["W25"].value).startswith("=IF(O25+U25>=12")
    assert str(ws["P141"].value).startswith("=ROUND(")


def test_form1_rate_c(generated):
    ctx, results, wb = generated
    ws = wb[SHEET1]
    # 基本分（16/100地域・定員91-100人）: 標準4歳以上児 c
    from app.engine.rates import basic_unit
    expected = float(basic_unit("16/100地域", 100, "4歳以上児", "標準")["加算率c"])
    assert ws["AE180"].value == expected
    # 主任専任 4.5 / 事務職員 9.0 / 栄養管理A 7.5
    assert ws["AE195"].value == 4.5
    assert ws["AE197"].value == 9.0
    assert ws["AE198"].value == 7.5
    # 休日保育は未適用なので空欄
    assert ws["AE191"].value is None


def test_form3_values(generated):
    ctx, results, wb = generated
    ws = wb[SHEET3]
    assert ws["U8"].value == "横浜市"
    assert ws["Q16"].value == 4
    assert ws["Q17"].value == 5
    assert ws["Q18"].value == 1
    assert ws["AA21"].value == "〇"
    assert ws["M25"].value == 100
    assert ws["F27"].value == 40
    assert ws["M27"].value == 30
    assert ws["T27"].value == 40
    assert ws["AA27"].value == 10
    assert ws["AE46"].value == "有"  # 3歳児配置改善
    assert ws["AE52"].value == "無"  # 休日保育
    assert ws["AE53"].value == "有"  # チーム保育
    # 基礎職員数 = 197.xlsxサンプルと同じ入力 → 23
    assert ws["AA98"].value == 23
    # 人数A/Bの数式は温存
    assert str(ws["AA99"].value).startswith("=IF(")


def test_form5_values(generated):
    ctx, results, wb = generated
    ws = wb[SHEET5]
    assert ws["A2"].value == "令和8年度　賃金改善の誓約書"
    assert ws["K11"].value == results.kubun2_amount
    assert ws["T11"].value == results.kubun3_amount
    assert ws["B15"].value == "○"
    assert ws["B16"].value == "○"
    assert ws["J22"].value == "令和8年7月5日"
    assert ws["R23"].value == "社会福祉法人さくら会"


def test_form2_skipped_when_kubun3(generated):
    """区分3申請時は様式2への書き込みなし（届出日が空のまま）。"""
    ctx, results, wb = generated
    ws = wb[SHEET2]
    assert ws["V7"].value == "令和　年　月　日"  # テンプレートのまま


def test_form2_written_when_no_kubun3():
    ctx = sample_context(apply_kubun3=False, prev_kubun3_applied=False)
    wb, _ = generate_workbook(ctx)
    ws = wb[SHEET2]
    assert ws["V7"].value == "令和8年7月5日"
    assert ws["AB16"].value == "○"
    assert ws["Y28"].value == "社会福祉法人さくら会"


def test_computed_results():
    ctx = sample_context()
    results = compute_results(ctx)
    # 平均経験年数: (150 + 47 + 60)ヶ月 / 3人 = 85.67ヶ月 = 7年1.67ヶ月 → 7年
    assert results.average_years == 7
    assert results.rate_a == 9
    assert results.rate_b == 6
    assert results.base_staff_count == Decimal(23)
    assert results.persons_a_calc == 8
    assert results.persons_b_calc == 5
    # 区分3: 人数A=min(8, 4+1=5)=5, 人数B=min(5,5)=5
    # (49,060×5×12=2,943,600→2,943,000) + (6,130×5×12=367,800→367,000)
    assert results.kubun3_amount == 3_310_000
    assert results.kubun2_amount > 0


def test_kubun3_amount_matches_197_min_logic():
    ctx = sample_context(trained_fukushunin=10, trained_encho=2, trained_leader=9)
    results = compute_results(ctx)
    # 算定値8/5でキャップ: 49,060×8×12 = 4,709,760→4,709,000 / 6,130×5×12=367,800→367,000
    assert results.kubun3_amount == 4_709_000 + 367_000


def test_staff_overflow_raises():
    from app.excel.writer import TemplateViolation
    many = [StaffRow(name=f"職員{i}", job="保育士", own_years=1, own_months=0, other_years=0, other_months=0) for i in range(114)]
    ctx = sample_context(staff_rows=many)
    with pytest.raises(TemplateViolation):
        generate_workbook(ctx)
