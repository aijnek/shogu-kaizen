from decimal import Decimal

from app.engine.rates import basic_unit, flat_unit, holiday_unit, rates_ab, team_unit


def test_rates_ab_staircase():
    assert rates_ab(0) == (2, 6)
    assert rates_ab(1) == (3, 6)
    assert rates_ab(9) == (11, 6)
    assert rates_ab(10) == (12, 6)
    assert rates_ab(11) == (12, 7)
    assert rates_ab(20) == (12, 7)


def test_basic_unit_lookup():
    unit = basic_unit("その他地域", 90, "3歳児", "標準")
    assert unit["基本分単価"] == 56080
    assert unit["加算係数"] == Decimal(530)
    assert unit["加算率c"] == Decimal("3.0")
    assert unit["定員区分"] == "81人から90人まで"


def test_capacity_band_edges():
    assert basic_unit("その他地域", 20, "乳児", "標準")["定員区分"] == "20人"
    assert basic_unit("その他地域", 21, "乳児", "標準")["定員区分"] == "21人から25人まで"
    assert basic_unit("その他地域", 171, "乳児", "標準")["定員区分"] == "171人以上"
    assert basic_unit("その他地域", 500, "乳児", "標準")["定員区分"] == "171人以上"


def test_holiday_band():
    assert holiday_unit("その他地域", 100)["区分"] == "～210人"
    assert holiday_unit("その他地域", 250)["区分"] == "211人～279人"
    assert holiday_unit("その他地域", 2000)["区分"] == "1,050人～"


def test_flat_units():
    chief = flat_unit("主任保育士専任加算")
    assert chief["加算係数"] == Decimal(2970)
    assert chief["加算率c"] == Decimal("4.5")
    nut_b = flat_unit("栄養管理加算", "B")
    assert nut_b["加算率c"] is None


def test_team_unit():
    unit = team_unit("その他地域", 90)
    assert unit["加算係数"] == Decimal(50)
    assert unit["加算率c"] == Decimal("3.2")
