from sqlmodel import Field, SQLModel


class Facility(SQLModel, table=True):
    """施設（保育所）の基本情報。"""

    id: int | None = Field(default=None, primary_key=True)
    name: str  # 施設名
    facility_number: str = ""  # 施設番号
    prefecture: str = ""  # 都道府県
    municipality: str = ""  # 市区町村（提出先・地域区分判定に使用）
    region_category: str = "その他地域"  # 地域区分（自動判定を手動上書き可）
    founder: str = ""  # 設置者
    operator_name: str = ""  # 事業者名
    representative: str = ""  # 代表者名
    capacity: int = 0  # 利用定員（本園）
    has_branch: bool = False  # 分園の有無
    branch_capacity: int = 0  # 利用定員（分園）
