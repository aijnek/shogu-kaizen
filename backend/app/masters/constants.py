"""年度別の制度定数。

出典:
- 加算率区分表: docs/20260409_policies_kokoseido_194.pdf（本体通知 第2の2）
- 区分3単価: docs/koteikakaku.json 加算部分2.処遇改善等加算(区分3)
- 基礎職員数の加配値: docs/20260409_policies_kokoseido_197.xlsx 保育所シート
"""

# 対象年度（令和8年度 = 2026年度）
FISCAL_YEAR = 2026

# ---- 区分1・2: 加算率区分表（職員1人当たり平均経験年数 → %） ----
# 加算率(a): 1年未満2%、以降1年ごとに+1%、10年以上で12%（上限）
RATE_A_MAX = 12
RATE_A_MIN = 2


def rate_a_percent(average_years: int) -> int:
    """区分1（基礎分）加算率(a)。average_years は6月ルール適用後の整数年。"""
    return min(RATE_A_MAX, RATE_A_MIN + average_years)


def rate_b_percent(average_years: int) -> int:
    """区分2（賃金改善分）加算率(b)。11年以上7%、それ未満6%。"""
    return 7 if average_years >= 11 else 6


# ---- 区分3: 単価（月額・法定福利費等事業主負担分を含む公定価格上の単価） ----
KUBUN3_UNIT_A = 49_060  # 副主任保育士等（人数A）
KUBUN3_UNIT_B = 6_130   # 職務分野別リーダー等（人数B）

# ---- 区分3: 基礎職員数の算定（保育所） ----
# 年齢別配置基準の除数（配置改善加算なし/あり）
STAFFING_DIVISORS = {
    "4歳以上児": {"base": 30, "improved": 25},
    "3歳児": {"base": 20, "improved": 15},
    "満3歳児": {"improved_only": 6},  # 3歳児配置改善+満3歳児対応の場合のみ
    "1,2歳児": {"base": 6},
    "1歳児": {"improved": 5},  # 1歳児配置改善加算ありの場合、1歳児のみ/5
    "0歳児": {"base": 3},
}

# 利用定員に応じた加配値
def capacity_addition(capacity: int) -> float:
    if capacity <= 20:
        return 1.5
    if capacity <= 40:
        return 1.9
    if capacity <= 90:
        return 2.5
    if capacity <= 150:
        return 2.3
    return 3.3


# 各種加算に伴う加配値
ADDITION_STANDARD_TIME = 1.4   # 保育標準時間認定の子どもがいる場合
ADDITION_CHIEF = 1.0           # 主任保育士専任加算
ADDITION_CLERICAL = 0.3        # 事務職員雇上費加算
ADDITION_HOLIDAY = 0.5         # 休日保育加算
ADDITION_NUTRITION = 0.6       # 栄養管理加算（A: 配置）
# チーム保育推進加算は加配人数（入力値）をそのまま加える

# ---- 地域区分（koteikakaku.json / region_map.json のキーと一致させる） ----
REGION_CATEGORIES = [
    "20/100地域",
    "16/100地域",
    "15/100地域",
    "12/100地域",
    "10/100地域",
    "6/100地域",
    "3/100地域",
    "その他地域",
]

# ---- 定員区分（koteikakaku.json 基本分単価のキー） ----
CAPACITY_BANDS = [
    (20, "20人"),
    (25, "21人から25人まで"),
    (30, "26人から30人まで"),
    (35, "31人から35人まで"),
    (40, "36人から40人まで"),
    (45, "41人から45人まで"),
    (50, "46人から50人まで"),
    (55, "51人から55人まで"),
    (60, "56人から60人まで"),
    (70, "61人から70人まで"),
    (80, "71人から80人まで"),
    (90, "81人から90人まで"),
    (100, "91人から100人まで"),
    (110, "101人から110人まで"),
    (120, "111人から120人まで"),
    (130, "121人から130人まで"),
    (140, "131人から140人まで"),
    (150, "141人から150人まで"),
    (160, "151人から160人まで"),
    (170, "161人から170人まで"),
]


def capacity_band_key(capacity: int) -> str:
    """利用定員 → koteikakaku.json の定員区分キー。"""
    for limit, key in CAPACITY_BANDS:
        if capacity <= limit:
            return key
    return "171人以上"
