from fastapi.testclient import TestClient

from app.main import app
from app.masters import koteikakaku, lookup_region


def test_health():
    with TestClient(app) as client:
        assert client.get("/api/health").json() == {"status": "ok"}


def test_region_lookup():
    assert lookup_region("神奈川県", "横浜市") == "16/100地域"
    assert lookup_region("東京都", "千代田区") == "20/100地域"
    assert lookup_region("沖縄県", "存在しない市") == "その他地域"


def test_koteikakaku_loaded():
    data = koteikakaku()
    entry = data["基本分単価"]["その他地域"]["81人から90人まで"]["3歳児"]["保育標準時間認定"]
    assert entry["基本分単価"] == 56080
    assert entry["加算率c"] == 3.0


def test_region_lookup_api():
    with TestClient(app) as client:
        res = client.get(
            "/api/masters/region-lookup",
            params={"prefecture": "愛知県", "municipality": "名古屋市"},
        )
        assert res.json()["region_category"] == "15/100地域"
