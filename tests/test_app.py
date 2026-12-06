"""Tests for gym-management-ai. DB_PATH is set to a tmp file BEFORE
any request is made (the app reads DB_PATH per request, not at import)."""

import os

import pytest
from fastapi.testclient import TestClient


@pytest.fixture()
def client(tmp_path, monkeypatch):
    monkeypatch.setenv("DB_PATH", str(tmp_path / "test.db"))
    from src.main import app

    return TestClient(app)


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.json() == {"status": "ok"}


def test_root(client):
    r = client.get("/")
    assert r.status_code == 200
    assert r.json()["name"] == "gym-management-ai"


def test_create_and_get_member(client):
    r = client.post(
        "/members",
        json={"name": "Test User", "age": 25, "goal": "fitness",
              "level": "beginner", "plan": "monthly"},
    )
    assert r.status_code == 201
    member = r.json()
    assert member["name"] == "Test User"
    assert member["attendance"] == 0

    r = client.get(f"/members/{member['id']}")
    assert r.status_code == 200
    assert r.json()["name"] == "Test User"


def test_seed_members_listed(client):
    names = [m["name"] for m in client.get("/members").json()]
    assert "Arif Hossain" in names
    assert "Nusrat Jahan" in names
    assert "Tanvir Ahmed" in names


def test_checkin_increments(client):
    member = client.get("/members").json()[0]
    before = member["attendance"]
    r = client.post("/checkin", json={"member_id": member["id"]})
    assert r.status_code == 200
    assert r.json()["attendance"] == before + 1
    r = client.post("/checkin", json={"member_id": member["id"]})
    assert r.json()["attendance"] == before + 2


def test_workout_plan_for_goal(client):
    r = client.get(
        "/workout-plan",
        params={"goal": "muscle_gain", "level": "beginner", "days_per_week": 3},
    )
    assert r.status_code == 200
    data = r.json()
    assert data["goal"] == "muscle_gain"
    assert data["days_per_week"] == 3
    assert len(data["weekly_split"]) == 3
    assert data["plan"]
    exercises = data["plan"][0]["exercises"]
    assert exercises
    assert all("sets" in e and "reps" in e and "rest_seconds" in e for e in exercises)
    assert data["estimated_calories_per_session"] > 0


def test_fees_show_due_and_overdue(client):
    fees = client.get("/fees").json()
    assert len(fees) == 3
    by_name = {f["name"]: f for f in fees}
    assert by_name["Arif Hossain"]["amount_bdt"] == 1500
    assert by_name["Nusrat Jahan"]["amount_bdt"] == 4000
    assert by_name["Tanvir Ahmed"]["amount_bdt"] == 12000
    statuses = {f["status"] for f in fees}
    assert "due_soon" in statuses
    assert "overdue" in statuses

    # Paying marks the fee paid.
    overdue = by_name["Nusrat Jahan"]
    r = client.post(f"/fees/{overdue['member_id']}/pay")
    assert r.status_code == 200
    assert r.json()["status"] == "paid"


def test_invalid_goal_rejected(client):
    r = client.post(
        "/members",
        json={"name": "Bad Goal", "age": 25, "goal": "flying",
              "level": "beginner", "plan": "monthly"},
    )
    assert r.status_code == 422
    r = client.get("/workout-plan", params={"goal": "flying"})
    assert r.status_code == 422


def test_checkin_unknown_member_404(client):
    r = client.post("/checkin", json={"member_id": 9999})
    assert r.status_code == 404
