from decimal import Decimal

from app.engine.amounts import ChildrenAverages, calc_kubun12_amount, calc_kubun3_amount
from app.engine.children_estimate import average_children, project_next_year
from app.engine.types import ChildrenCounts, StaffingFlags


def test_kubun3_amount():
    # 人数A=10算定・研修修了5人 → 5人で算定。単価49,060×5×12月 = 2,943,600
    result = calc_kubun3_amount(10, 6, 12, trained_a_count=5, trained_b_count=5)
    assert result.persons_a_used == 5
    assert result.persons_b_used == 5
    assert result.amount_a == 2_943_000  # 2,943,600 → 千円未満切捨
    assert result.amount_b == 367_000  # 6,130×5×12 = 367,800 → 367,000
    assert result.total == 3_310_000


def test_kubun3_no_cap():
    result = calc_kubun3_amount(3, 2, 12)
    assert result.persons_a_used == 3
    assert result.persons_b_used == 2
    # 49,060×3×12 = 1,766,160 → 1,766,000 / 6,130×2×12 = 147,120 → 147,000
    assert result.total == 1_766_000 + 147_000


def test_kubun2_basic_only():
    # その他地域・定員90・3歳児30人（標準）のみ・経験年数5年（b=6, c=3.0）
    averages = ChildrenAverages(
        standard=ChildrenCounts(age_3=Decimal(30)),
        short=ChildrenCounts(),
    )
    flags = StaffingFlags(standard_time=True)
    result = calc_kubun12_amount(
        kubun=2, rate_a=7, rate_b=6, region="その他地域", capacity=90,
        averages=averages, flags=flags, months=12,
    )
    # 係数530 × (6+3.0) × 30人 × 12月 = 1,717,200 → 1,717,000
    assert len(result.items) == 1
    assert result.items[0].amount == Decimal("1717200.0")
    assert result.total == 1_717_000


def test_kubun1_uses_rate_a():
    averages = ChildrenAverages(
        standard=ChildrenCounts(age_3=Decimal(30)),
        short=ChildrenCounts(),
    )
    result = calc_kubun12_amount(
        kubun=1, rate_a=7, rate_b=6, region="その他地域", capacity=90,
        averages=averages, flags=StaffingFlags(), months=12,
    )
    # 係数530 × 7 × 30 × 12 = 1,335,600 → 1,335,000
    assert result.total == 1_335_000


def test_kubun2_with_flat_additions():
    averages = ChildrenAverages(
        standard=ChildrenCounts(age_3=Decimal(30)),
        short=ChildrenCounts(),
    )
    flags = StaffingFlags(chief=True, clerical=True)
    result = calc_kubun12_amount(
        kubun=2, rate_a=7, rate_b=6, region="その他地域", capacity=90,
        averages=averages, flags=flags, months=12,
    )
    labels = [i.label for i in result.items]
    assert "主任保育士専任加算" in labels
    assert "事務職員雇上費加算" in labels
    # 主任: 2970×(6+4.5)×1×12 = 374,220 / 事務: 490×(6+9.0)×1×12 = 88,200
    # 基本分: 1,717,200 → 合計 2,179,620 → 2,179,000
    assert result.total == 2_179_000


def test_average_children():
    assert average_children([10] * 12) == Decimal(10)
    assert average_children([10, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11, 11]) == Decimal(11)  # 10.92→11
    assert average_children([], 0) == Decimal(0)


def test_project_next_year():
    prior = [20, 20, 22, 22, 24, 24, 24, 26, 26, 26, 28, 28]
    projected = project_next_year(prior, 21)
    assert projected[0] == Decimal(21)
    # 5月: 21×(20/20)=21, 3月: 21×(28/20)=29.4
    assert projected[1] == Decimal(21)
    assert projected[11] == Decimal("29.4")
