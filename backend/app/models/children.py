from sqlmodel import Field, SQLModel


class ChildrenEstimate(SQLModel, table=True):
    """児童数見込（各月初日の利用子ども数）。

    年齢区分は細かく保持し、集計時に制度上の区分（4歳以上/3歳/1,2歳/0歳）へ合算する。
    month は年度内の月（4,5,...,12,1,2,3）。
    """

    id: int | None = Field(default=None, primary_key=True)
    plan_id: int = Field(foreign_key="applicationplan.id")
    site: str = "main"  # main（本園）/ branch（分園）
    age_group: str  # "0歳" / "1歳" / "2歳" / "3歳" / "満3歳" / "4歳以上"
    time_category: str = "標準"  # "標準" / "短時間"（保育標準時間/短時間認定）
    month: int  # 4..12, 1..3
    count: int = 0
    is_actual: bool = False  # True=前年度実績（伸び率法の入力）、False=当年度見込
