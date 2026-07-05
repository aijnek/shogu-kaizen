from datetime import date

from sqlmodel import Field, SQLModel


class ApplicationPlanBase(SQLModel):
    """申請プランの入出力スキーマ（APIボディ用。日付等の型変換を行う）。"""

    facility_id: int = Field(foreign_key="facility.id")
    fiscal_year: int  # 年度（西暦。2026 = 令和8年度）
    status: str = "draft"  # draft / final
    application_date: date | None = None  # 申請日

    # 申請区分の選択
    career_path_ok: bool = False  # キャリアパス要件への適合（様式1 C17「適/否」）
    apply_kubun2: bool = True  # 区分2を申請するか
    apply_kubun3: bool = False  # 区分3を申請するか
    prev_kubun2_applied: bool = False  # 前年度に区分2の適用を受けた（様式5簡素化ルート）
    prev_kubun3_applied: bool = False  # 前年度に区分3の適用を受けた

    # 賃金改善実施期間
    improvement_start_month: int = 4  # 開始月（4=4月）
    improvement_months: int = 12  # 月数（開始月〜翌3月）

    # 基礎職員数に影響する各種加算の適用状況（区分3）
    has_standard_time: bool = True  # 保育標準時間認定の子どもがいる（+1.4）
    has_chief_addition: bool = False  # 主任保育士専任加算（+1.0）
    has_clerical_addition: bool = False  # 事務職員雇上費加算（+0.3）
    has_holiday_addition: bool = False  # 休日保育加算（+0.5）
    has_nutrition_a: bool = False  # 栄養管理加算A: 配置（+0.6）
    team_childcare_persons: float = 0.0  # チーム保育推進加算の加配人数（0=なし）

    # 配置改善加算（基礎職員数の除数に影響）
    kaizen_4yo: bool = False  # 4歳以上児配置改善（30→25）
    kaizen_3yo: bool = False  # 3歳児配置改善（20→15）
    man3_taiou: bool = False  # 満3歳児対応（3歳児配置改善と併用時、満3歳児/6）
    kaizen_1yo: bool = False  # 1歳児配置改善（1歳児のみ 6→5）

    # 休日保育加算の年間延べ利用子ども数（加算率cの区分決定に使用）
    holiday_children_annual: int = 0

    # 区分3 研修修了者数（様式3の1）
    trained_fukushunin: int = 0  # ⅰ 副主任保育士等（人数A）
    trained_leader: int = 0  # ⅱ 職務分野別リーダー等（人数B）
    trained_encho: int = 0  # ⅲ 園長・主任保育士等（人数A）

    # ---- 区分2フル申請（様式4群）用 ----
    # 基準年度の施設全体の値（様式4別添1の合計行 L41/M41/N41/R41）
    base_year_kaizen_total: int = 0  # ②: 基準年度の処遇改善等加算の加算額
    base_year_kaizen_welfare: int = 0  # ③: ②に係る法定福利費分
    base_year_own_improvement: int = 0  # ④: 施設独自の改善額
    base_year_jinkenhi_kaitei: int = 0  # ⑦内訳: 基準年度の公定価格における人件費の改定部分
    current_jinkenhi_kaitei: int = 0  # ⑫: 基準翌年度から加算当年度までの人件費改定部分
    # 事業主負担増加見込総額（様式4 N15/W15）
    welfare_increase_kubun2: int = 0
    welfare_increase_kubun3: int = 0
    # 施設独自の賃金改善（様式4 (3)）
    own_improvement_description: str = ""
    own_improvement_basis: str = ""

    generated_at: date | None = None  # 最終Excel生成日


class ApplicationPlan(ApplicationPlanBase, table=True):
    """申請プラン（施設×年度の下書き単位）。"""

    id: int | None = Field(default=None, primary_key=True)
