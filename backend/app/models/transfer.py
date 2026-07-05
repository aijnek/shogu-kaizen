from sqlmodel import Field, SQLModel


class OtherFacilityTransfer(SQLModel, table=True):
    """同一事業者内の他施設との加算額配分（様式4別添2）。"""

    id: int | None = Field(default=None, primary_key=True)
    plan_id: int = Field(foreign_key="applicationplan.id")
    prefecture: str = ""  # 相手施設の都道府県
    municipality: str = ""  # 相手施設の市町村
    facility_name: str  # 相手施設・事業所名
    contribution_amount: int = 0  # 拠出見込額（円）
    receipt_amount: int = 0  # 受入見込額（円）
