"""Excel生成に必要なデータ一式（DB非依存）。"""

from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from app.engine.amounts import ChildrenAverages
from app.engine.types import ChildrenCounts, StaffingFlags


@dataclass
class StaffRow:
    """様式1の職員別経験年月数表の1行。"""

    name: str
    job: str
    own_years: int
    own_months: int
    other_years: int
    other_months: int
    qualification_ym: str = ""  # YYYY-MM


@dataclass
class ExportContext:
    # 施設
    municipality: str
    facility_name: str
    facility_type: str
    facility_number: str
    founder: str
    operator_name: str
    representative: str
    capacity: int
    region_category: str  # "16/100地域" 等
    opening_date: date | None = None
    has_branch: bool = False
    branch_capacity: int = 0

    # 申請プラン
    fiscal_year: int = 2026
    application_date: date | None = None
    career_path_ok: bool = True
    apply_kubun2: bool = True
    apply_kubun3: bool = False
    prev_kubun2_applied: bool = False
    prev_kubun3_applied: bool = False
    months: int = 12
    holiday_children_annual: int = 0

    # 職員（常勤のみ、様式1掲載順）
    staff_rows: list[StaffRow] = field(default_factory=list)

    # 児童数
    children_main: ChildrenCounts | None = None  # 基礎職員数算定用（本園）
    children_branch: ChildrenCounts | None = None
    averages: ChildrenAverages | None = None  # 区分2見込額算定用（標準/短時間別）

    # 加算適用状況
    flags: StaffingFlags = field(default_factory=StaffingFlags)

    # 区分3
    trained_fukushunin: int = 0  # ⅰ 副主任保育士等
    trained_leader: int = 0  # ⅱ 職務分野別リーダー等
    trained_encho: int = 0  # ⅲ 園長・主任保育士等


@dataclass
class ComputedResults:
    """エンジン計算結果（generatorが計算して各フォームに渡す）。"""

    average_years: int = 0
    rate_a: int = 0
    rate_b: int = 0
    base_staff_count: Decimal = Decimal(0)  # 基礎職員数（本園+分園）
    persons_a_calc: int = 0
    persons_b_calc: int = 0
    kubun2_amount: int = 0
    kubun3_amount: int = 0
