import pytest
from fastapi.testclient import TestClient
from main import app

client = TestClient(app)


def post(personal_code, amount, period):
    return client.post("/api/loan-decision", json={
        "personal_code": personal_code,
        "loan_amount": amount,
        "loan_period": period,
    })


# --- Debt scenario ---
def test_debt_always_declined():
    r = post("49002010965", 3000, 24)
    assert r.status_code == 200
    data = r.json()
    assert data["approved"] is False
    assert data["amount"] is None
    assert data["segment"] == "debt"


# --- Segment 1 (modifier=100) ---
def test_segment1_low_amount_low_period():
    # 100/2000 * 12 = 0.6 < 1 — cannot approve 2000 for 12 months
    # best for 12 months = 100 * 12 = 1200 < MIN → look for longer period
    # 100 * 20 = 2000 → first period that works = 20
    r = post("49002010976", 2000, 12)
    assert r.status_code == 200
    data = r.json()
    assert data["approved"] is True
    assert data["period"] == 20
    assert data["amount"] == 2000


def test_segment1_long_period_max_amount():
    # 100 * 60 = 6000 → approved, capped at 6000
    r = post("49002010976", 10000, 60)
    data = r.json()
    assert data["approved"] is True
    assert data["amount"] == 6000


# --- Segment 2 (modifier=300) ---
def test_segment2_requested_period_works():
    # 300 * 24 = 7200 → approved
    r = post("49002010987", 5000, 24)
    data = r.json()
    assert data["approved"] is True
    assert data["amount"] == 7200
    assert data["period"] == 24


def test_segment2_max_cap():
    r = post("49002010987", 9000, 60)
    data = r.json()
    assert data["amount"] == 10000  # capped at MAX


# --- Segment 3 (modifier=1000) ---
def test_segment3_always_max():
    r = post("49002010998", 2000, 12)
    data = r.json()
    assert data["approved"] is True
    assert data["amount"] == 10000


# --- Input validation ---
def test_invalid_amount_too_low():
    r = post("49002010998", 500, 24)
    assert r.status_code == 422


def test_invalid_amount_too_high():
    r = post("49002010998", 15000, 24)
    assert r.status_code == 422


def test_invalid_period_too_short():
    r = post("49002010998", 3000, 6)
    assert r.status_code == 422


def test_unknown_personal_code():
    r = post("00000000000", 3000, 24)
    assert r.status_code == 404


# --- Health check ---
def test_health():
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json()["status"] == "ok"
