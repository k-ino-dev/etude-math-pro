import datetime
import pytest
from fastapi.testclient import TestClient

from backend.app.main import app
from backend.app.database import SessionLocal
from backend.app.seed_data import seed_database


client = TestClient(app)


@pytest.fixture(autouse=True, scope="module")
def setup_recurring_test_db():
    with SessionLocal() as db:
        seed_database(db, reset=True)
    yield


def _admin_headers():
    res = client.post("/api/auth/login", json={
        "email": "sofienlafi333@gmail.com",
        "password": "password123"
    })
    assert res.status_code == 200
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_removed_features_return_404():
    headers = _admin_headers()
    assert client.get("/api/repartition/preview?level=Bac", headers=headers).status_code == 404
    assert client.get("/api/corrections", headers=headers).status_code == 404
    assert client.get("/api/corrections/templates", headers=headers).status_code == 404


def test_full_recurring_weekly_lifecycle_and_exceptions():
    headers = _admin_headers()

    # 1. Create Group G1
    grp_res = client.post("/api/groups", headers=headers, json={
        "name": "G1 Récurrent Test",
        "level": "Bac — Mathématiques",
        "capacity": 15,
        "location": "Salle A"
    })
    assert grp_res.status_code == 200
    g1_id = grp_res.json()["id"]

    # Create Group G2 for conflict and multi-group verification
    grp2_res = client.post("/api/groups", headers=headers, json={
        "name": "G2 Récurrent Test",
        "level": "3ème — Sciences",
        "capacity": 12,
        "location": "Salle B"
    })
    assert grp2_res.status_code == 200
    g2_id = grp2_res.json()["id"]

    # 2. Create recurring weekly session: G1 — Chaque lundi — 08:00 à 10:00
    start_monday = datetime.date(2026, 11, 30)  # Monday
    rec_res = client.post("/api/sessions", headers=headers, json={
        "group_id": g1_id,
        "is_recurring": True,
        "day_of_week": 0,  # Lundi
        "start_date": start_monday.isoformat(),
        "start_time": "08:00",
        "end_time": "10:00",
        "location": "Salle A",
        "topic": "Suites numériques"
    })
    assert rec_res.status_code == 200
    created_occ = rec_res.json()
    rule_id = created_occ["recurring_id"]
    assert rule_id is not None
    assert created_occ["is_recurring"] is True

    # 3. Verify persistence in rules endpoint & multiple weeks / next month / next year
    rules = client.get(f"/api/sessions/recurring?group_id={g1_id}", headers=headers).json()
    assert len(rules) == 1
    assert rules[0]["day_of_week"] == 0
    assert rules[0]["start_time"] == "08:00"
    assert rules[0]["end_time"] == "10:00"

    check_mondays = [
        datetime.date(2026, 11, 30),  # Week 0 (this week)
        datetime.date(2026, 12, 7),   # Week +1
        datetime.date(2026, 12, 14),  # Week +2
        datetime.date(2027, 1, 4),    # Next month & next year!
        datetime.date(2027, 2, 1),    # Month +2
    ]
    for m_date in check_mondays:
        w_end = m_date + datetime.timedelta(days=6)
        sess_list = client.get(
            f"/api/sessions?group_id={g1_id}&start_date={m_date.isoformat()}&end_date={w_end.isoformat()}",
            headers=headers
        ).json()
        assert len(sess_list) == 1, f"Expected 1 occurrence for {m_date}, got {len(sess_list)}"
        assert sess_list[0]["date"] == m_date.isoformat()
        assert sess_list[0]["start_time"] == "08:00"
        assert sess_list[0]["end_time"] == "10:00"
        assert sess_list[0]["is_recurring"] is True
        assert sess_list[0]["is_exception"] is False

    # Verify Timetable Summary also projects G1 in week +1 and next year
    tt_res = client.get(
        "/api/sessions/timetable-summary?start_date=2027-01-04&end_date=2027-01-10",
        headers=headers
    )
    assert tt_res.status_code == 200
    tt_data = tt_res.json()
    g1_tt = [it for it in tt_data["schedule_items"] if it["group_id"] == g1_id]
    assert len(g1_tt) == 1
    assert g1_tt[0]["day_of_week"] == 0
    assert g1_tt[0]["start_time"] == "08:00"

    # 4. Conflict detection: G2 cannot take Lundi 09:00-11:00 (overlaps 08:00-10:00)
    conflict_res = client.post("/api/sessions", headers=headers, json={
        "group_id": g2_id,
        "is_recurring": True,
        "day_of_week": 0,
        "start_date": start_monday.isoformat(),
        "start_time": "09:00",
        "end_time": "11:00"
    })
    assert conflict_res.status_code == 409

    # Non-overlapping G2 slot (Lundi 10:00-12:00) succeeds!
    g2_res = client.post("/api/sessions", headers=headers, json={
        "group_id": g2_id,
        "is_recurring": True,
        "day_of_week": 0,
        "start_date": start_monday.isoformat(),
        "start_time": "10:00",
        "end_time": "12:00",
        "location": "Salle B"
    })
    assert g2_res.status_code == 200

    # 5. Modify SINGLE occurrence (exception): move Monday 2026-12-07 to Tuesday 2026-12-08 14:00-16:00
    exc_res = client.post("/api/sessions/occurrence/exception", headers=headers, json={
        "recurring_id": rule_id,
        "original_date": "2026-12-07",
        "date": "2026-12-08",
        "start_time": "14:00",
        "end_time": "16:00",
        "location": "Salle C",
        "scope": "single"
    })
    assert exc_res.status_code == 200
    exc_data = exc_res.json()
    assert exc_data["date"] == "2026-12-08"
    assert exc_data["is_exception"] is True
    assert exc_data["is_recurring"] is True

    # Verify week of 2026-12-07..2026-12-13: G1 ONLY on Tuesday 2026-12-08, NOT on Monday 2026-12-07 (no duplicate!)
    w_exc = client.get(
        f"/api/sessions?group_id={g1_id}&start_date=2026-12-07&end_date=2026-12-13",
        headers=headers
    ).json()
    assert len(w_exc) == 1
    assert w_exc[0]["date"] == "2026-12-08"
    assert w_exc[0]["start_time"] == "14:00"

    # Verify week +2 (2026-12-14) is STILL Monday 08:00-10:00!
    w_next = client.get(
        f"/api/sessions?group_id={g1_id}&start_date=2026-12-14&end_date=2026-12-20",
        headers=headers
    ).json()
    assert len(w_next) == 1
    assert w_next[0]["date"] == "2026-12-14"
    assert w_next[0]["start_time"] == "08:00"

    # 6. Punctual standalone session compatibility on Thursday 2026-12-17 16:00-18:00
    punct_res = client.post("/api/sessions", headers=headers, json={
        "group_id": g1_id,
        "is_recurring": False,
        "date": "2026-12-17",
        "start_time": "16:00",
        "end_time": "18:00",
        "topic": "Révision devoirs"
    })
    assert punct_res.status_code == 200
    punct_id = punct_res.json()["id"]
    assert punct_res.json()["is_recurring"] is False

    # 7. Attendance on virtual occurrence (2026-12-14) materializes WITHOUT duplicate
    att_get = client.get(f"/api/attendance/for-date/{g1_id}/2026-12-14", headers=headers)
    assert att_get.status_code == 200
    mat_session_id = att_get.json()["session_id"]
    assert mat_session_id is not None

    w_after_att = client.get(
        f"/api/sessions?group_id={g1_id}&start_date=2026-12-14&end_date=2026-12-20",
        headers=headers
    ).json()
    # Must contain 1 session on 2026-12-14 (recurring) + 1 punctual session on 2026-12-17 = 2
    assert len(w_after_att) == 2
    assert sum(1 for s in w_after_att if s["date"] == "2026-12-14") == 1

    # Clean up punctual test session
    assert client.delete(f"/api/sessions/{punct_id}", headers=headers).status_code == 200

    # 8. Delete SINGLE occurrence (2026-12-21) without deleting the rest of the series
    cancel_res = client.post("/api/sessions/occurrence/cancel", headers=headers, json={
        "recurring_id": rule_id,
        "original_date": "2026-12-21"
    })
    assert cancel_res.status_code == 200

    w_cancelled = client.get(
        f"/api/sessions?group_id={g1_id}&start_date=2026-12-21&end_date=2026-12-27",
        headers=headers
    ).json()
    assert len(w_cancelled) == 0

    w_still_there = client.get(
        f"/api/sessions?group_id={g1_id}&start_date=2026-12-28&end_date=2027-01-03",
        headers=headers
    ).json()
    assert len(w_still_there) == 1
    assert w_still_there[0]["date"] == "2026-12-28"

    # 9. Modify WHOLE SERIES permanently: change G1 to Mercredi (day_of_week=2) 15:00-17:00
    upd_series = client.put(f"/api/sessions/recurring/{rule_id}", headers=headers, json={
        "day_of_week": 2,
        "start_time": "15:00",
        "end_time": "17:00",
        "location": "Salle D"
    })
    assert upd_series.status_code == 200
    assert upd_series.json()["day_of_week"] == 2
    assert upd_series.json()["start_time"] == "15:00"

    # Verify January 2027 week shows G1 on Wednesday 2027-01-06 15:00-17:00!
    w_jan = client.get(
        f"/api/sessions?group_id={g1_id}&start_date=2027-01-04&end_date=2027-01-10",
        headers=headers
    ).json()
    assert len(w_jan) == 1
    assert w_jan[0]["date"] == "2027-01-06"
    assert w_jan[0]["start_time"] == "15:00"
    assert w_jan[0]["end_time"] == "17:00"

    # 10. Simulate app restart / fresh TestClient and verify persistence
    fresh_client = TestClient(app)
    w_jan_fresh = fresh_client.get(
        f"/api/sessions?group_id={g1_id}&start_date=2027-01-04&end_date=2027-01-10",
        headers=headers
    ).json()
    assert len(w_jan_fresh) == 1
    assert w_jan_fresh[0]["date"] == "2027-01-06"

    # 11. Delete ENTIRE recurring series
    del_series = client.delete(f"/api/sessions/recurring/{rule_id}", headers=headers)
    assert del_series.status_code == 200

    w_after_del = client.get(
        f"/api/sessions?group_id={g1_id}&start_date=2027-01-04&end_date=2027-01-10",
        headers=headers
    ).json()
    assert len(w_after_del) == 0


def test_staff_cannot_modify_recurring_schedule():
    admin_h = _admin_headers()

    # Create a staff user
    res_staff_create = client.post("/api/auth/staff", headers=admin_h, json={
        "name": "Staff Planning Test",
        "email": "staff_plan_check@mathprof.tn",
        "password": "StaffPassword123!"
    })
    assert res_staff_create.status_code == 200

    res_login = client.post("/api/auth/login", json={
        "email": "staff_plan_check@mathprof.tn",
        "password": "StaffPassword123!"
    })
    assert res_login.status_code == 200
    staff_h = {"Authorization": f"Bearer {res_login.json()['access_token']}"}

    groups = client.get("/api/groups", headers=admin_h).json()
    gid = groups[0]["id"]

    # Staff can READ timetable & sessions
    assert client.get("/api/sessions/timetable-summary", headers=staff_h).status_code == 200
    assert client.get("/api/sessions/recurring", headers=staff_h).status_code == 200

    # Staff CANNOT create/edit/delete recurring rules or sessions
    assert client.post("/api/sessions/recurring", headers=staff_h, json={
        "group_id": gid, "day_of_week": 1, "start_time": "08:00", "end_time": "10:00"
    }).status_code == 403
    assert client.post("/api/sessions/set-group-recurring", headers=staff_h, json={
        "group_id": gid, "day_of_week": 1, "start_time": "08:00", "end_time": "10:00"
    }).status_code == 403
    assert client.post("/api/sessions/occurrence/cancel", headers=staff_h, json={
        "recurring_id": 1, "original_date": "2026-12-07"
    }).status_code == 403
