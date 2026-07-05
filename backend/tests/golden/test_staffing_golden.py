"""197.xlsx「保育所」シートのサンプル値・数式との突合（ゴールデンテスト）。

197.xlsxの初期入力値:
  本園: 定員100 / 4歳以上40, 3歳30, 1,2歳40（うち1歳30）, 0歳10
  分園: 定員20 / 4歳以上5, 3歳5, 1,2歳5（うち1歳2）, 0歳5
  配置改善（4歳以上・3歳・1歳）すべて「あり」、標準時間あり、
  主任専任・事務職員・休日保育・栄養管理あり、チーム保育2人
Excelでの計算結果（数式を手動評価）:
  本園: a小計 = ROUNDDOWN(40/25,1)+ROUNDDOWN(30/15,1)+ROUNDDOWN((40-30)/6+30/5,1)+ROUNDDOWN(10/3,1)
             = 1.6+2.0+7.6+3.3 = 14.5 → ROUND → 15 (Excelでは14.5→15)
  加配: 1.4+1+0.3+0.5+2+0.6 = 5.8、定員100 → 2.3
  本園計 = ROUND(15+5.8+2.3,0) = ROUND(23.1,0) = 23
  分園: a小計 = ROUNDDOWN(5/25,1)+ROUNDDOWN(5/15,1)+ROUNDDOWN((5-2)/6+2/5,1)+ROUNDDOWN(5/3,1)
             = 0.2+0.3+0.9+1.6 = 3.0 → 3
  分園計 = ROUND(3+1.4+1.5,0) = ROUND(5.9,0) = 6
  人数A = ROUND((23+6)/3,0) = ROUND(9.67,0) = 10
  人数B = ROUND((23+6)/5,0) = ROUND(5.8,0) = 6
  参考見込額（月額）: 実人数A=5 < 算定10 → 49060×5, 実人数B=5 < 6 → 6130×5
"""

from decimal import Decimal

from app.engine.staffing import calc_staffing
from app.engine.types import ChildrenCounts, StaffingFlags


def sample_197():
    main = ChildrenCounts(
        age_4plus=Decimal(40), age_3=Decimal(30),
        age_1_2=Decimal(40), age_1=Decimal(30), age_0=Decimal(10),
    )
    branch = ChildrenCounts(
        age_4plus=Decimal(5), age_3=Decimal(5),
        age_1_2=Decimal(5), age_1=Decimal(2), age_0=Decimal(5),
    )
    flags = StaffingFlags(
        kaizen_4yo=True, kaizen_3yo=True, kaizen_1yo=True,
        standard_time=True, chief=True, clerical=True, holiday=True,
        team_persons=Decimal(2), nutrition_a=True,
    )
    return main, branch, flags


def test_197_sample_main_breakdown():
    main, branch, flags = sample_197()
    result = calc_staffing(main, flags, 100, branch, 20)
    assert result.main.by_age["4歳以上児"] == Decimal("1.6")
    assert result.main.by_age["3歳児"] == Decimal("2.0")
    assert result.main.by_age["1,2歳児"] == Decimal("7.6")
    assert result.main.by_age["0歳児"] == Decimal("3.3")
    assert result.main.subtotal == Decimal("15")  # 14.5 → 15
    assert result.main.capacity_addition == Decimal("2.3")
    assert result.main.total == Decimal("23")


def test_197_sample_branch_breakdown():
    main, branch, flags = sample_197()
    result = calc_staffing(main, flags, 100, branch, 20)
    assert result.branch is not None
    assert result.branch.by_age["4歳以上児"] == Decimal("0.2")
    assert result.branch.by_age["3歳児"] == Decimal("0.3")
    assert result.branch.by_age["1,2歳児"] == Decimal("0.9")
    assert result.branch.by_age["0歳児"] == Decimal("1.6")
    assert result.branch.subtotal == Decimal("3")
    assert result.branch.capacity_addition == Decimal("1.5")  # 分園は≤40で1.5
    assert result.branch.total == Decimal("6")


def test_197_sample_persons():
    main, branch, flags = sample_197()
    result = calc_staffing(main, flags, 100, branch, 20)
    assert result.combined_total == Decimal("29")
    assert result.persons_a_calc == 10
    assert result.persons_b_calc == 6


def test_persons_min_one():
    tiny = ChildrenCounts(age_1_2=Decimal(3), age_1=Decimal(1), age_0=Decimal(1))
    flags = StaffingFlags(standard_time=False)
    result = calc_staffing(tiny, flags, 20)
    # a小計 = ROUNDDOWN(3/6,1)+ROUNDDOWN(1/3,1) = 0.5+0.3 = 0.8 → ROUND → 1
    # 合計 = ROUND(1+1.5,0) = ROUND(2.5,0) = 3 → wait: 1+1.5=2.5 → 3
    assert result.main.total == Decimal("3")
    # 人数A = ROUND(3/3,0)=1, 人数B = ROUND(3/5,0)=1（0.6→1）
    assert result.persons_a_calc == 1
    assert result.persons_b_calc == 1


def test_197_cached_values_main_only():
    """197.xlsx保存時のExcel計算済みキャッシュ値との突合（分園なし＝E7空欄の状態）。

    キャッシュ値: H28=15, H36=23.1, H37=23, G40=7.666…→H40=8, G41=4.6→H41=5,
    実人数A=B=5 → H44=245,300 / H45=30,650（月額・丸めなし参考値）
    """
    main, _, flags = sample_197()
    result = calc_staffing(main, flags, 100)  # 分園なし
    assert result.main.subtotal == Decimal("15")
    assert result.main.total == Decimal("23")
    assert result.combined_total == Decimal("23")
    assert result.persons_a_calc == 8  # ROUND(23/3,0)
    assert result.persons_b_calc == 5  # ROUND(23/5,0)
    # 実人数5人でキャップ → 月額参考値（Excel H44/H45と一致）
    from app.masters.constants import KUBUN3_UNIT_A, KUBUN3_UNIT_B
    assert KUBUN3_UNIT_A * min(result.persons_a_calc, 5) == 245_300
    assert KUBUN3_UNIT_B * min(result.persons_b_calc, 5) == 30_650


def test_persons_zero_becomes_one():
    from app.engine.staffing import _persons
    assert _persons(Decimal(1), 3) == 1  # 0.33→0→1
    assert _persons(Decimal(2), 5) == 1  # 0.4→0→1
    assert _persons(Decimal(8), 5) == 2  # 1.6→2
