from sqlmodel import JSON, Column, Field, SQLModel


class StaffWage(SQLModel, table=True):
    """職員別の賃金情報（様式4別添1に対応。区分2フル申請時のみ使用）。"""

    id: int | None = Field(default=None, primary_key=True)
    staff_id: int = Field(foreign_key="staff.id")
    improve_target: bool = True  # 賃金改善の対象とするか
    # 基準年度の賃金（月別内訳。様式4別添1のK〜R列に対応する科目は
    # P5で様式実物に合わせて確定する）
    base_year_monthly: dict = Field(default_factory=dict, sa_column=Column(JSON))
    base_year_total: int = 0  # 基準年度の支払賃金総額（円）
    current_year_estimate: int = 0  # 加算当年度の賃金見込総額（円）
    # 改善見込額の内訳（円）
    improve_base_salary: int = 0  # 基本給による改善
    improve_monthly_allowance: int = 0  # 決まって毎月支払われる手当による改善
    improve_bonus: int = 0  # 賞与・一時金等による改善
