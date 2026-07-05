"""様式Excel（195.xlsx）のセルマッピング定義。

テンプレート改定時はこのファイルの座標を更新する。
座標は結合セルの左上（アンカー）を指定すること（writer側でも検証する）。
"""

# シート名（様式4別添1は末尾に半角スペースがある点に注意）
SHEET1 = "【様式１】加算率"
SHEET2 = "【様式２】ｷｬﾘｱﾊﾟｽ要件"
SHEET3 = "【様式３】加算人数認定"
SHEET4 = "【様式４】賃金改善計画書(まとめ)"
SHEET4_A1 = "【様式４別添１】賃金改善明細書（職員別） "
SHEET4_A2 = "【様式４別添２】一覧表"
SHEET5 = "【様式５】誓約書 (ver2)"

# ---- 様式1 加算率 ----
FORM1 = {
    "title": "B2",  # 令和◯年度加算率等認定申請書（処遇改善等加算）
    "date": "U6",  # 申請日（令和◯年◯月◯日）
    "municipality": "U7",
    "facility_name": "U8",
    "facility_type": "U9",
    "facility_number_row": 10,  # U10〜AG10 に1桁ずつ（13マス）
    "facility_number_cols": ["U", "V", "W", "X", "Y", "Z", "AA", "AB", "AC", "AD", "AE", "AF", "AG"],
    "founder": "U11",
    "career_path": "C17",  # 適/否
    "capacity": "G21",  # 定員
    "region": "Q21",  # 地域区分（ドロップダウン: 100分の20地域〜その他地域）
    "opening_date": "AB21",  # 開設年月日
    "kubun2_flag": "C149",  # 適/否（賃金改善分）
    # 職員別の経験年月数表（25〜137行）
    "staff_first_row": 25,
    "staff_last_row": 137,
    "staff_cols": {
        "name": "D",  # 氏名
        "job": "H",  # 職種
        "own_years": "K",  # ア: 現施設の勤続年数（年）
        "own_months": "O",  # ア: 月
        "other_years": "Q",  # イ: 他施設の通算勤続年数（年）
        "other_months": "U",  # イ: 月
        "qualification_date": "AA",  # その職種の資格取得年月日
    },
    # (4)加算率の表: 保育所の行 → 加算率(c) を AE列に記入
    "rate_c_col": "AE",
    "hoikusho_rows": {
        "basic_標準_4歳以上児": 180,
        "basic_標準_3歳児": 181,
        "basic_標準_1,2歳児": 182,
        "basic_標準_乳児": 183,
        "basic_短時間_4歳以上児": 184,
        "basic_短時間_3歳児": 185,
        "basic_短時間_1,2歳児": 186,
        "basic_短時間_乳児": 187,
        "kaizen_3yo": 188,
        "kaizen_4yo": 189,
        "kaizen_1yo": 190,
        "holiday": 191,
        # 192: 夜間保育加算（未対応）
        "team": 193,
        # 194: 施設長を配置していない場合の減算（未対応）
        "chief": 195,
        # 196: 療育支援加算（未対応）
        "clerical": 197,
        "nutrition_a": 198,
        # 199: 栄養管理加算B（加算率cなし）
    },
    "branch_rows": {
        "basic_標準_4歳以上児": 201,
        "basic_標準_3歳児": 202,
        "basic_標準_1,2歳児": 203,
        "basic_標準_乳児": 204,
        "basic_短時間_4歳以上児": 205,
        "basic_短時間_3歳児": 206,
        "basic_短時間_1,2歳児": 207,
        "basic_短時間_乳児": 208,
    },
    # 地域区分ドロップダウンの表記（Q21用）
    "region_labels": {
        "20/100地域": "100分の20地域",
        "16/100地域": "100分の16地域",
        "15/100地域": "100分の15地域",
        "12/100地域": "100分の12地域",
        "10/100地域": "100分の10地域",
        "6/100地域": "100分の6地域",
        "3/100地域": "100分の3地域",
        "その他地域": "その他地域",
    },
}

# ---- 様式2 キャリアパス要件届出書 ----
FORM2 = {
    "title": "B2",
    "date": "V7",  # 届出日
    "requirement1": "AB16",  # ①賃金体系等の要件（ドロップダウン）
    "requirement2": "AB20",  # ②資質向上の取組（ドロップダウン）
    "sign_date": "Q27",
    "operator_name": "Y28",
    "representative": "Y29",
}

# ---- 様式3 加算算定対象人数等認定申請書（区分3） ----
FORM3 = {
    "title": "B3",
    "date": "V7",
    "municipality": "U8",
    "facility_name": "U9",
    "facility_type": "U10",
    "facility_number_row": 11,  # U11〜AG11
    "facility_number_cols": ["U", "V", "W", "X", "Y", "Z", "AA", "AB", "AC", "AD", "AE", "AF", "AG"],
    "founder": "U12",
    "trained_a_fukushunin": "Q16",  # ⅰ 副主任保育士等
    "trained_b_leader": "Q17",  # ⅱ 職務分野別リーダー等
    "trained_a_encho": "Q18",  # ⅲ 園長・主任保育士等
    "pledge": "AA21",  # 賃金体系・周知の○
    "capacity": "M25",  # ①利用定員
    "children_4plus": "F27",
    "children_3": "M27",
    "children_1_2": "T27",
    "children_0": "AA27",
    # ③各種加算の適用状況（保育所ブロック）: 有/無（AE:AGの結合セル、アンカーはAE）
    "additions_col": "AE",
    "additions_rows": {
        "kaizen_3yo": 46,
        "kaizen_4yo": 47,
        "kaizen_1yo": 48,
        "standard_time": 49,
        "chief": 50,
        "clerical": 51,
        "holiday": 52,
        "team": 53,
        "nutrition_a": 54,
    },
    "base_staff_count": "AA98",  # ⑤加算算定対象人数の基礎となる職員数
    # ⑥人数A/B（AA99/AA100）は数式なので書き込まない
}

# ---- 様式4 賃金改善計画書（まとめ） ----
FORM4 = {
    "title": "B2",
    "kubun2_amount": "N12",  # ①区分2加算見込額
    "kubun3_amount": "W12",  # ①区分3加算見込額
    "welfare_kubun2": "N15",  # 事業主負担増加見込総額（区分2）
    "welfare_kubun3": "W15",  # 同（区分3）
    "own_improvement_description": "J33",
    "own_improvement_basis": "J34",
    "transfer_out": "N38",  # ①他施設・事業所への拠出見込額（合計）
    "transfer_in": "N39",  # ②他施設・事業所からの受入見込額（合計）
}

# ---- 様式4別添1 賃金改善明細書（職員別） ----
FORM4_A1 = {
    "facility_name": "AF1",  # AE1「施設・事業所名」の右（AF1:AG3結合）
    "staff_first_row": 11,
    "staff_last_row": 40,
    "staff_cols": {
        "name": "B",  # 職員名（B:D結合）
        "improve": "E",  # ○/×
        "job": "F",
        "qualification": "G",  # ドロップダウン: 保育士資格/幼稚園教諭免許/看護師資格/栄養士資格/その他
        "experience_years": "H",
        "employment": "I",  # 常勤/非常勤
        "fte": "J",  # 常勤換算値
        "base_year_total": "K",  # ①
        "base_prev_remainder": "O",  # ⑤
        "base_next_year_payment": "P",  # ⑥
        "current_year_total": "S",  # ⑧
        "improve_base": "U",  # ⑨a
        "improve_allowance": "V",  # ⑨b
        "improve_bonus": "W",  # ⑨c
        "kubun3_amount": "X",  # ⑩
        "kubun3_title": "Y",
        "kubun3_items": "Z",
        "regular_raise": "AA",  # ⑪
        "current_prev_remainder": "AC",  # ⑬
        "note": "AE",
    },
    # 施設単位の入力（合計行41）
    "base_year_kaizen_total": "L41",  # ②
    "base_year_kaizen_welfare": "M41",  # ③
    "base_year_own_improvement": "N41",  # ④
    "base_year_jinkenhi_kaitei": "R41",  # ⑦の内訳
    "current_jinkenhi_kaitei": "AB41",  # ⑫
    "qualification_options": ["保育士資格", "幼稚園教諭免許", "看護師資格", "栄養士資格", "その他"],
}

# ---- 様式4別添2 拠出見込額・受入見込額一覧表 ----
FORM4_A2 = {
    "facility_name": "E2",
    "first_row": 9,  # 8行目は記入例
    "last_row": 17,
    "cols": {
        "number": "A",
        "prefecture": "B",
        "municipality": "C",
        "facility_name": "D",
        "contribution": "E",  # 拠出額
        "receipt": "F",  # 受入額
    },
}

# ---- 様式5 賃金改善の誓約書 ----
FORM5 = {
    "title": "A2",
    "kubun2_amount": "K11",  # 区分2加算見込額
    "kubun3_amount": "T11",  # 区分3加算見込額
    "pledge1": "B15",  # ○: 加算額を賃金の改善に充てます
    "pledge2": "B16",  # ○: 加算以外の部分で賃金水準を下げません
    "sign_date": "J22",
    "operator_name": "R23",
    "representative": "R24",
}
