from datetime import date

from app.engine.experience import calc_experience, months_between
from app.engine.types import StaffExperience


def test_months_between():
    assert months_between("2020-04", date(2026, 4, 1)) == 72
    assert months_between("2026-04", date(2026, 4, 1)) == 0
    assert months_between("2025-10", date(2026, 4, 1)) == 6
    assert months_between("", date(2026, 4, 1)) == 0


def test_calc_experience_fulltime_only():
    staff = [
        StaffExperience(name="A", is_fulltime=True, hire_ym="2020-04", prior_experience_months=0),  # 72月
        StaffExperience(name="B", is_fulltime=True, hire_ym="2024-04", prior_experience_months=36),  # 24+36=60月
        StaffExperience(name="C", is_fulltime=False, hire_ym="2010-04", prior_experience_months=0),  # 非常勤除外
    ]
    result = calc_experience(staff, 2026)
    assert result.staff_count == 2
    assert result.total_months == 132
    # 平均66月 = 5年6ヶ月 → 6年
    assert result.average_years == 6


def test_calc_experience_rounding_down():
    staff = [
        StaffExperience(name="A", is_fulltime=True, hire_ym="2021-05", prior_experience_months=0),  # 59月
    ]
    result = calc_experience(staff, 2026)
    # 4年11ヶ月 → 6月以上の端数 → 5年
    assert result.average_years == 5
