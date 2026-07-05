from sqlmodel import Field, SQLModel


class StaffWage(SQLModel, table=True):
    """職員別の賃金改善明細（様式4別添1の1行に対応。区分2フル申請時のみ使用）。

    列番号は様式4別添1のヘッダ（①〜⑬）に対応する。
    """

    id: int | None = Field(default=None, primary_key=True)
    staff_id: int = Field(foreign_key="staff.id")
    improve: bool = True  # E列: 改善実施有無（○/×）
    base_year_total: int = 0  # K列①: 基準年度の支払賃金の総額
    base_prev_remainder: int = 0  # O列⑤: 基準年度の前年度に支払うべき残額に対応した支払賃金額
    base_next_year_payment: int = 0  # P列⑥: 基準年度に支払うべき残額に対応した翌年度の賃金額
    current_year_total: int = 0  # S列⑧: 加算当年度の賃金見込総額
    improve_base: int = 0  # U列⑨a: 基本給による改善見込額
    improve_allowance: int = 0  # V列⑨b: 手当による改善見込額
    improve_bonus: int = 0  # W列⑨c: 賞与（一時金）による改善見込額
    kubun3_amount: int = 0  # X列⑩: 区分3による改善見込額
    kubun3_title: str = ""  # Y列: 職名（副主任保育士 等）
    kubun3_items: str = ""  # Z列: 改善した給与項目
    regular_raise: int = 0  # AA列⑪: 定期昇給相当額
    current_prev_remainder: int = 0  # AC列⑬: 加算当年度の前年度に支払うべき残額に対応した支払賃金額
    note: str = ""  # AE列: 備考