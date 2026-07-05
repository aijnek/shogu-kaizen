from app.engine.wage_check import (
    check_base_year_level,
    check_half_base_salary,
    check_kubun2_total,
    employer_burden_estimate,
)


def test_kubun2_total_ok():
    result = check_kubun2_total(improve_total=2_000_000, employer_burden=300_000, estimated_amount=2_179_000)
    assert result.ok


def test_kubun2_total_ng_shows_shortfall():
    result = check_kubun2_total(improve_total=1_500_000, employer_burden=200_000, estimated_amount=2_179_000)
    assert not result.ok
    assert "479,000" in result.message


def test_half_base_salary():
    assert check_half_base_salary(500_000, 1_000_000).ok
    assert check_half_base_salary(499_999, 1_000_000).ok is False
    assert check_half_base_salary(0, 0).ok  # 改善なしなら判定不要


def test_base_year_level():
    assert check_base_year_level(10_000_000, 9_999_999).ok
    ng = check_base_year_level(9_000_000, 9_999_999)
    assert not ng.ok
    assert "様式7" in ng.message


def test_employer_burden_estimate():
    # 前年度法定福利費1,500万 / 賃金総額1億 → 15% → 改善200万 × 15% = 30万
    assert employer_burden_estimate(15_000_000, 100_000_000, 2_000_000) == 300_000
    assert employer_burden_estimate(0, 0, 2_000_000) == 0
