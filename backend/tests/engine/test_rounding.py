from decimal import Decimal

from app.engine.rounding import excel_round, excel_rounddown, floor_thousand, years_with_6month_rule


def test_excel_round_half_up():
    # Python組み込みroundは銀行丸め（round(0.5)=0）だがExcelは0.5→1
    assert excel_round("0.5", 0) == Decimal("1")
    assert excel_round("1.5", 0) == Decimal("2")
    assert excel_round("2.5", 0) == Decimal("3")
    assert excel_round("1.25", 1) == Decimal("1.3")
    assert excel_round("1.24", 1) == Decimal("1.2")


def test_excel_rounddown():
    assert excel_rounddown("1.99", 1) == Decimal("1.9")
    assert excel_rounddown("1.99", 0) == Decimal("1")
    assert excel_rounddown(Decimal(40) / Decimal(30), 1) == Decimal("1.3")


def test_floor_thousand():
    assert floor_thousand(1_234_567) == 1_234_000
    assert floor_thousand(999) == 0
    assert floor_thousand(1000) == 1000
    assert floor_thousand(Decimal("2000.9")) == 2000


def test_years_with_6month_rule():
    # 平均5年6ヶ月ちょうど → 6年
    assert years_with_6month_rule(66, 1) == 6
    # 平均5年5ヶ月 → 5年
    assert years_with_6month_rule(65, 1) == 5
    # 平均 71.5ヶ月 = 5年11.5ヶ月 → 6年
    assert years_with_6month_rule(143, 2) == 6
    # 職員0人
    assert years_with_6month_rule(100, 0) == 0
