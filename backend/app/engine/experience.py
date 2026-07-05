"""平均経験年数の算定（本体通知 第4の2 加算率区分表の注記）。

- 対象: 常勤職員（就業規則上の常勤 or 1日6時間以上かつ月20日以上勤務）
- 勤続年月数は当施設と他の対象施設・事業所の通算
- 基準日: 加算当年度の4月1日
- 総月数 ÷ 職員総数 → 年数化（6月以上切上げ / 6月未満切捨て）
"""

from datetime import date

from app.engine.rounding import years_with_6month_rule
from app.engine.types import ExperienceResult, StaffExperience


def months_between(start_ym: str, base: date) -> int:
    """採用年月（YYYY-MM）から基準日までの経過月数（採用月起算の満月数）。"""
    if not start_ym:
        return 0
    year, month = map(int, start_ym.split("-"))
    months = (base.year - year) * 12 + (base.month - month)
    return max(0, months)


def calc_experience(staff: list[StaffExperience], fiscal_year: int) -> ExperienceResult:
    """平均経験年数を算定する。fiscal_year=2026 → 基準日 2026-04-01。"""
    base = date(fiscal_year, 4, 1)
    per_staff = []
    total_months = 0
    count = 0
    for s in staff:
        if not s.is_fulltime:
            continue
        own = months_between(s.hire_ym, base)
        months = own + max(0, s.prior_experience_months)
        per_staff.append(
            {
                "name": s.name,
                "own_months": own,
                "prior_months": s.prior_experience_months,
                "total_months": months,
            }
        )
        total_months += months
        count += 1
    return ExperienceResult(
        staff_count=count,
        total_months=total_months,
        average_years=years_with_6month_rule(total_months, count),
        per_staff=per_staff,
    )
