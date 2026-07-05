"""計算エンジンの入出力型。

結果型は「値」に加えて「計算根拠 (basis)」を持ち、UIの計算内訳表示に使う。
"""

from dataclasses import dataclass, field
from decimal import Decimal


@dataclass
class StaffExperience:
    """職員1人の経験年数計算用入力。"""

    name: str
    is_fulltime: bool
    hire_ym: str  # 当施設の採用年月 "YYYY-MM"（空なら在籍なし扱い）
    prior_experience_months: int = 0  # 他施設等の通算経験月数


@dataclass
class ExperienceResult:
    staff_count: int  # 算定対象（常勤）職員数
    total_months: int  # 総経験月数
    average_years: int  # 平均経験年数（6月ルール適用後）
    per_staff: list[dict] = field(default_factory=list)  # 職員別内訳


@dataclass
class ChildrenCounts:
    """年齢区分別の児童数（1時点または見込平均）。"""

    age_4plus: Decimal = Decimal(0)  # 4歳以上児
    age_3: Decimal = Decimal(0)  # 3歳児
    age_1_2: Decimal = Decimal(0)  # 1,2歳児（1歳児を含む）
    age_1: Decimal = Decimal(0)  # うち1歳児
    age_0: Decimal = Decimal(0)  # 0歳児（乳児）

    @property
    def total(self) -> Decimal:
        return self.age_4plus + self.age_3 + self.age_1_2 + self.age_0


@dataclass
class StaffingFlags:
    """基礎職員数の算定に影響する加算の適用状況。"""

    kaizen_4yo: bool = False  # 4歳以上児配置改善（30→25）
    kaizen_3yo: bool = False  # 3歳児配置改善（20→15）
    kaizen_1yo: bool = False  # 1歳児配置改善（1歳児 6→5）
    standard_time: bool = True  # 保育標準時間認定の子どもがいる
    chief: bool = False  # 主任保育士専任加算
    clerical: bool = False  # 事務職員雇上費加算
    holiday: bool = False  # 休日保育加算
    team_persons: Decimal = Decimal(0)  # チーム保育推進加算の加配人数
    nutrition_a: bool = False  # 栄養管理加算A（配置）


@dataclass
class SiteStaffing:
    """本園または分園の基礎職員数の内訳。"""

    by_age: dict[str, Decimal] = field(default_factory=dict)
    subtotal: Decimal = Decimal(0)  # 年齢別小計（四捨五入後）
    additions: dict[str, Decimal] = field(default_factory=dict)
    capacity_addition: Decimal = Decimal(0)
    total: Decimal = Decimal(0)  # 職員数（四捨五入後）


@dataclass
class StaffingResult:
    main: SiteStaffing
    branch: SiteStaffing | None
    combined_total: Decimal  # 本園+分園の職員数

    persons_a_calc: int  # 人数A（算定値: 基礎職員数×1/3）
    persons_b_calc: int  # 人数B（算定値: 基礎職員数×1/5）


@dataclass
class Kubun3Amount:
    persons_a_used: int  # 実際に用いる人数A（研修修了者数でキャップ）
    persons_b_used: int
    amount_a: int  # 円（千円未満切捨後）
    amount_b: int
    total: int
    months: int


@dataclass
class Kubun2Item:
    """区分2（または区分1）見込額の内訳1行。"""

    label: str  # 例: "基本分 3歳児 標準時間"
    coefficient: Decimal  # 加算係数（単価）
    rate_points: Decimal  # 加算率×100（例: 区分2なら b+c）
    quantity: Decimal  # 見込平均利用子ども数 / 加配人数 / 1（施設単位）
    months: int
    amount: Decimal  # coefficient × rate_points × quantity × months（丸め前）


@dataclass
class KubunAmountResult:
    items: list[Kubun2Item]
    total: int  # 合算後に千円未満切捨

    @property
    def raw_total(self) -> Decimal:
        return sum((i.amount for i in self.items), Decimal(0))
