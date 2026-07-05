# 433.pdf（別表第1 地域区分）から市区町村→地域区分マスタ region_map.json を生成する。
# 実行: uv run --with pypdf python scripts/extract_masters.py  （リポジトリルートで）
import json
import re
from pathlib import Path

from pypdf import PdfReader

ROOT = Path(__file__).resolve().parent.parent
PDF = ROOT / "docs" / "20260409_policies_kokoseido_law_law_433.pdf"
OUT = ROOT / "backend" / "app" / "masters" / "region_map.json"

PREFECTURES = [
    "北海道", "青森県", "岩手県", "宮城県", "秋田県", "山形県", "福島県",
    "茨城県", "栃木県", "群馬県", "埼玉県", "千葉県", "東京都", "神奈川県",
    "新潟県", "富山県", "石川県", "福井県", "山梨県", "長野県", "岐阜県",
    "静岡県", "愛知県", "三重県", "滋賀県", "京都府", "大阪府", "兵庫県",
    "奈良県", "和歌山県", "鳥取県", "島根県", "岡山県", "広島県", "山口県",
    "徳島県", "香川県", "愛媛県", "高知県", "福岡県", "佐賀県", "長崎県",
    "熊本県", "大分県", "宮崎県", "鹿児島県", "沖縄県",
]

# 長い方から先にマッチさせる（百分の十 が 百分の十六 に先勝ちしないように）
CATEGORIES = [
    ("百分の二十", "20/100地域"),
    ("百分の十六", "16/100地域"),
    ("百分の十五", "15/100地域"),
    ("百分の十二", "12/100地域"),
    ("百分の十", "10/100地域"),
    ("百分の六", "6/100地域"),
    ("百分の三", "3/100地域"),
]


def extract_stream() -> str:
    reader = PdfReader(PDF)
    chars: list[str] = []
    for page in reader.pages:
        text = page.extract_text() or ""
        for line in text.splitlines():
            line = line.strip()
            if line:
                chars.append(line)
    stream = "".join(chars)
    # 表頭・凡例の除去対象になる語はパース時に読み飛ばすのでここでは結合のみ
    return stream


def parse(stream: str) -> dict:
    # 冒頭の表題「別表第一地域区分都道府県地域」以降を対象にする
    start = stream.find("百分の二十")
    if start == -1:
        raise RuntimeError("百分の二十 が見つかりません（PDF抽出形式が想定と異なる）")
    body = stream[start:]
    # 最終行の「その他地域」（＝表に無い地域すべて）以降は説明文なので切り落とす
    other = body.find("その他地域")
    if other != -1:
        body = body[:other]

    result: dict[str, dict[str, list[str]]] = {}
    category = None
    prefecture = None
    buf = ""
    i = 0

    def flush_buf():
        nonlocal buf
        if buf and category and prefecture:
            for name in buf.split("、"):
                name = name.strip()
                # 列見出しの「地域」が末尾に付着することがあるので剥がす
                if name.endswith("地域") and len(name) > 2:
                    name = name[:-2]
                if name and name != "地域":
                    result.setdefault(category, {}).setdefault(prefecture, []).append(name)
        buf = ""

    while i < len(body):
        # 備考に達したら終了（「この表の…」等の説明文）
        if body.startswith("備考", i) or body.startswith("注この表", i):
            break
        matched = False
        for token, label in CATEGORIES:
            if body.startswith(token, i):
                flush_buf()
                category = label
                prefecture = None
                i += len(token)
                matched = True
                break
        if matched:
            continue
        for pref in PREFECTURES:
            if body.startswith(pref, i):
                flush_buf()
                prefecture = pref
                i += len(pref)
                matched = True
                break
        if matched:
            continue
        # 列見出しの「地域」「都道府県」「地域区分」が紛れ込むので読み飛ばす
        if body.startswith("都道府県", i):
            i += 4
            continue
        if body.startswith("地域区分", i):
            i += 4
            continue
        if body.startswith("地域", i) and not buf.endswith("、") and buf == "":
            i += 2
            continue
        buf += body[i]
        i += 1
    flush_buf()
    return result


def main() -> None:
    stream = extract_stream()
    parsed = parse(stream)

    # municipality -> category の逆引きマップ（都道府県別）
    lookup: dict[str, dict[str, str]] = {}
    n = 0
    for category, prefs in parsed.items():
        for pref, cities in prefs.items():
            for city in cities:
                lookup.setdefault(pref, {})[city] = category
                n += 1

    out = {
        "note": "別表第1（令和6年4月1日時点の市区町村区域）に基づく地域区分。ここに無い市区町村は『その他地域』。",
        "default": "その他地域",
        "by_prefecture": {pref: dict(sorted(cities.items())) for pref, cities in sorted(lookup.items())},
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"wrote {OUT} ({n} municipalities, {len(lookup)} prefectures)")

    # 検算用サンプル
    for pref, city, expect in [
        ("東京都", "特別区", "20/100地域"),
        ("神奈川県", "横浜市", "16/100地域"),
        ("愛知県", "名古屋市", "15/100地域"),
        ("埼玉県", "さいたま市", "15/100地域"),
        ("大阪府", "大阪市", "16/100地域"),
    ]:
        got = lookup.get(pref, {}).get(city)
        mark = "OK" if got == expect else "MISMATCH"
        print(f"  [{mark}] {pref} {city}: {got} (expect {expect})")


if __name__ == "__main__":
    main()
