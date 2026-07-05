"""API経由のE2Eテスト: 施設登録→プラン→職員→児童数→計算→Excel出力。"""

import io

import pytest
from fastapi.testclient import TestClient
from openpyxl import load_workbook
from sqlmodel import StaticPool, create_engine

import app.db as db_module
from app.main import app


@pytest.fixture()
def client(monkeypatch):
    # テスト用にインメモリDBへ差し替え
    engine = create_engine(
        "sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool
    )
    monkeypatch.setattr(db_module, "engine", engine)
    with TestClient(app) as c:
        yield c


def test_full_flow(client):
    # 施設
    res = client.post("/api/facilities", json={
        "name": "さくら保育園",
        "facility_number": "1234567890123",
        "prefecture": "神奈川県",
        "municipality": "横浜市",
        "region_category": "16/100地域",
        "founder": "社会福祉法人さくら会",
        "operator_name": "社会福祉法人さくら会",
        "representative": "理事長　佐藤花子",
        "capacity": 100,
    })
    assert res.status_code == 200, res.text
    facility_id = res.json()["id"]

    # プラン（前年度適用済み=様式5ルート、区分3申請）
    res = client.post("/api/plans", json={
        "facility_id": facility_id,
        "fiscal_year": 2026,
        "application_date": "2026-07-05",
        "career_path_ok": True,
        "apply_kubun2": True,
        "apply_kubun3": True,
        "prev_kubun2_applied": True,
        "prev_kubun3_applied": True,
        "has_standard_time": True,
        "has_chief_addition": True,
        "kaizen_3yo": True,
        "kaizen_4yo": True,
        "kaizen_1yo": True,
        "team_childcare_persons": 2,
        "has_clerical_addition": True,
        "has_nutrition_a": True,
        "trained_fukushunin": 4,
        "trained_leader": 5,
        "trained_encho": 1,
    })
    assert res.status_code == 200, res.text
    plan_id = res.json()["id"]

    # 職員
    res = client.put(f"/api/plans/{plan_id}/staff", json=[
        {"name": "佐藤太郎", "job_title": "保育士", "is_fulltime": True, "hire_ym": "2016-01", "prior_experience_months": 28, "qualification_ym": "2013-03"},
        {"name": "鈴木一子", "job_title": "保育士", "is_fulltime": True, "hire_ym": "2022-05", "prior_experience_months": 0},
        {"name": "パート花子", "job_title": "保育士", "is_fulltime": False, "hire_ym": "2020-04", "prior_experience_months": 0},
    ])
    assert res.status_code == 200, res.text

    # 児童数見込（4月分のみ簡易入力: 標準時間）
    estimates = []
    for age, count in (("4歳以上", 40), ("3歳", 30), ("2歳", 10), ("1歳", 30), ("0歳", 10)):
        for month in [4, 5, 6, 7, 8, 9, 10, 11, 12, 1, 2, 3]:
            estimates.append({
                "site": "main", "age_group": age, "time_category": "標準",
                "month": month, "count": count, "is_actual": False,
            })
    res = client.put(f"/api/plans/{plan_id}/children", json=estimates)
    assert res.status_code == 200, res.text

    # 計算
    res = client.get(f"/api/plans/{plan_id}/calculation")
    assert res.status_code == 200, res.text
    calc = res.json()
    assert calc["experience"]["staff_count"] == 2  # 常勤のみ
    assert calc["staffing"]["combined_total"] == 23.0
    assert calc["staffing"]["persons_a_calc"] == 8
    assert calc["kubun3"]["persons_a_used"] == 5
    assert calc["kubun3"]["total"] == 3_310_000
    assert calc["kubun2"]["total"] > 0
    assert any("様式5" in f for f in calc["forms"])

    # 検証（ブロッキングな不備なし）
    res = client.get(f"/api/plans/{plan_id}/validate")
    issues = res.json()["issues"]
    assert [i for i in issues if i["field"] != "kubun2_route"] == []

    # Excel出力
    res = client.post(f"/api/plans/{plan_id}/export")
    assert res.status_code == 200, res.text
    wb = load_workbook(io.BytesIO(res.content))
    ws = wb["【様式１】加算率"]
    assert ws["U8"].value == "さくら保育園"
    ws5 = wb["【様式５】誓約書 (ver2)"]
    assert ws5["T11"].value == 3_310_000


def test_validation_catches_missing_data(client):
    res = client.post("/api/facilities", json={"name": "", "capacity": 0})
    facility_id = res.json()["id"]
    res = client.post("/api/plans", json={"facility_id": facility_id, "fiscal_year": 2026})
    plan_id = res.json()["id"]

    res = client.get(f"/api/plans/{plan_id}/validate")
    fields = {i["field"] for i in res.json()["issues"]}
    assert "name" in fields
    assert "staff" in fields
    assert "children" in fields

    # 不備がある状態での出力は422
    res = client.post(f"/api/plans/{plan_id}/export")
    assert res.status_code == 422
