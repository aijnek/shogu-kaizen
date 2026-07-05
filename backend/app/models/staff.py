from sqlmodel import JSON, Column, Field, SQLModel


class Staff(SQLModel, table=True):
    """職員名簿（申請プラン単位で保持）。"""

    id: int | None = Field(default=None, primary_key=True)
    plan_id: int = Field(foreign_key="applicationplan.id")
    name: str
    job_title: str = ""  # 職種（保育士/看護師/調理員/事務職員 等）
    qualification: str = ""  # 資格
    is_fulltime: bool = True  # 常勤か（平均経験年数の対象判定）
    fte: float = 1.0  # 常勤換算値
    hire_ym: str = ""  # 当施設の採用年月（YYYY-MM）
    prior_experience_months: int = 0  # 他施設等での通算経験月数
    qualification_ym: str = ""  # 資格取得年月（YYYY-MM、様式1のO/P列）
    monthly_work_days: list[int] = Field(default_factory=lambda: [0] * 12, sa_column=Column(JSON))
    # 区分3の役職: "" / "副主任等" / "職務分野別リーダー等"
    kubun3_role: str = ""
