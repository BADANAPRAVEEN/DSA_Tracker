from datetime import date, datetime, timedelta, timezone

from routers.problems import compute_streak

TODAY = date(2026, 12, 3)


def days_ago(*offsets):
    return [TODAY - timedelta(days=n) for n in offsets]


def utc_today():
    return datetime.now(timezone.utc).date()


def new_problem(client, headers):
    return client.post(
        "/problems", json={"title": "Streak test", "topic": "Graphs"}, headers=headers
    ).json()


# ---------- streak logic (no database needed) ----------

def test_streak_counts_consecutive_days_including_today():
    assert compute_streak(days_ago(0, 1, 2), TODAY) == 3


def test_streak_stays_alive_until_a_full_day_is_missed():
    assert compute_streak(days_ago(1, 2), TODAY) == 2


def test_streak_resets_after_a_gap():
    assert compute_streak(days_ago(2, 3), TODAY) == 0
    assert compute_streak(days_ago(0, 2, 3), TODAY) == 1


def test_streak_with_no_activity_is_zero():
    assert compute_streak([], TODAY) == 0


# ---------- summary endpoint ----------

def test_summary_for_a_new_user(client, user):
    res = client.get("/stats/summary", headers=user["headers"])
    assert res.status_code == 200
    body = res.json()
    assert body["total"] == 4
    assert body["solved"] == 2
    assert body["streak"] == 0
    assert body["last_14_days"] == []


def test_solving_a_problem_starts_a_streak(client, user):
    problem = new_problem(client, user["headers"])
    client.patch(f"/problems/{problem['id']}", headers=user["headers"])
    body = client.get("/stats/summary", headers=user["headers"]).json()
    assert body["solved"] == 3
    assert body["streak"] == 1
    assert body["last_14_days"] == [{"day": str(utc_today()), "count": 1}]


def test_unsolving_does_not_log_activity(client, user):
    problem = new_problem(client, user["headers"])
    client.patch(f"/problems/{problem['id']}", headers=user["headers"])
    client.patch(f"/problems/{problem['id']}", headers=user["headers"])
    body = client.get("/stats/summary", headers=user["headers"]).json()
    assert body["last_14_days"][0]["count"] == 1


def test_reviewing_counts_as_activity(client, user):
    due = client.get("/problems/due", headers=user["headers"]).json()
    client.post(
        f"/problems/{due[0]['id']}/review",
        json={"remembered": True},
        headers=user["headers"],
    )
    body = client.get("/stats/summary", headers=user["headers"]).json()
    assert body["streak"] == 1


def test_summary_requires_a_token(client):
    assert client.get("/stats/summary").status_code == 401