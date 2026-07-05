from sqlmodel import Field, SQLModel


class Staff(SQLModel, table=True):
    """職員名簿（申請プラン単位で保持）。

    様式1の職員別経験年月数表に対応。常勤職員のみが平均経験年数の
    算定対象・様式1掲載対象となる。
    """

    id: int | None = Field(default=None, primary_key=True)
    plan_id: int = Field(foreign_key="applicationplan.id")
    name: str
    job_title: str = ""  # 職種（保育士/看護師/調理員/事務職員 等）
    is_fulltime: bool = True  # 常勤か（平均経験年数の対象判定）
    hire_ym: str = ""  # 当施設の採用年月（YYYY-MM）→ ア:現施設の勤続年月数
    prior_experience_months: int = 0  # 他施設等での通算経験月数 → イ
    qualification_ym: str = ""  # その職種の資格取得年月（YYYY-MM）
