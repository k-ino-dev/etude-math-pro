from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session
from sqlalchemy import or_
from typing import List, Optional, Tuple, Dict, Any
import datetime
from ..database import get_db
from ..models import Session as DBSession, RecurringSchedule, Group, Student, Attendance, User
from ..schemas import (
    SessionCreate, SessionUpdate, SessionOut,
    RecurringScheduleCreate, RecurringScheduleUpdate, RecurringScheduleOut,
    GroupScheduleSet
)
from .auth import get_current_user, require_admin, get_tenant_admin_id, log_audit

router = APIRouter(prefix="/api/sessions", tags=["sessions"])

DAY_NAMES_FR = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]
DAY_NAMES_SHORT_FR = ["Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim"]
DAY_NAMES_AR = ["الإثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"]


def check_time_overlap(start1: str, end1: str, start2: str, end2: str) -> bool:
    """Return True if time intervals [start1, end1] and [start2, end2] overlap."""
    return (start1 < end2) and (end1 > start2)


def validate_time_range(start_time: str, end_time: str) -> None:
    if not start_time or not end_time or start_time >= end_time:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="L'heure de fin doit être postérieure à l'heure de début."
        )


def sync_group_schedule_summary(group_id: int, db: Session) -> None:
    """Synchronize Group.schedule / day_of_week / start_time / end_time with active recurring rules."""
    group = db.query(Group).filter(Group.id == group_id).first()
    if not group:
        return
    rules = (
        db.query(RecurringSchedule)
        .filter(RecurringSchedule.group_id == group_id, RecurringSchedule.is_active == True)
        .order_by(RecurringSchedule.day_of_week.asc(), RecurringSchedule.start_time.asc())
        .all()
    )
    if not rules:
        group.day_of_week = None
        group.start_time = None
        group.end_time = None
        group.schedule = None
    else:
        first = rules[0]
        group.day_of_week = first.day_of_week
        group.start_time = first.start_time
        group.end_time = first.end_time
        if len(rules) == 1:
            day_name = DAY_NAMES_FR[first.day_of_week] if 0 <= first.day_of_week < 7 else ""
            group.schedule = f"{day_name} {first.start_time} - {first.end_time}"
        else:
            parts = []
            for r in rules:
                d_short = DAY_NAMES_SHORT_FR[r.day_of_week] if 0 <= r.day_of_week < 7 else ""
                parts.append(f"{d_short} {r.start_time}-{r.end_time}")
            group.schedule = " • ".join(parts)
    db.commit()


def build_recurring_out(rule: RecurringSchedule, db: Session) -> dict:
    group = rule.group
    student_count = db.query(Student).filter(Student.group_id == rule.group_id, Student.is_active == True).count()
    return {
        "id": rule.id,
        "group_id": rule.group_id,
        "group_name": group.name if group else "",
        "group_color": group.color if (group and group.color) else "#4f46e5",
        "level": group.level if group else "",
        "day_of_week": rule.day_of_week,
        "start_time": rule.start_time,
        "end_time": rule.end_time,
        "location": rule.location or (group.location if group else "Salle 1"),
        "topic": rule.topic,
        "start_date": rule.start_date,
        "end_date": rule.end_date,
        "student_count": student_count,
        "is_active": rule.is_active,
        "created_at": rule.created_at
    }


def build_session_out(
    session: DBSession,
    db: Session,
    student_count_cache: Optional[Dict[int, int]] = None
) -> dict:
    if student_count_cache is not None and session.group_id in student_count_cache:
        student_count = student_count_cache[session.group_id]
    else:
        student_count = db.query(Student).filter(Student.group_id == session.group_id, Student.is_active == True).count()
        if student_count_cache is not None:
            student_count_cache[session.group_id] = student_count

    attended_count = db.query(Attendance).filter(
        Attendance.session_id == session.id,
        Attendance.status.in_(["present", "late"])
    ).count()
    is_completed = db.query(Attendance).filter(Attendance.session_id == session.id).count() > 0

    group = session.group
    return {
        "id": session.id,
        "recurring_id": session.recurring_id,
        "original_date": session.original_date,
        "group_id": session.group_id,
        "group_name": group.name if group else "",
        "group_color": group.color if (group and group.color) else "#4f46e5",
        "level": group.level if group else "",
        "date": session.date,
        "start_time": session.start_time,
        "end_time": session.end_time,
        "topic": session.topic,
        "location": session.location or (group.location if group else "Salle 1"),
        "notes": session.notes,
        "status": session.status or "scheduled",
        "student_count": student_count,
        "attended_count": attended_count,
        "is_completed": is_completed,
        "has_conflict": False,
        "conflict_details": None,
        "is_recurring": session.recurring_id is not None,
        "is_exception": bool(session.is_exception),
        "is_virtual": False,
        "created_at": session.created_at
    }


def build_virtual_occurrence_out(
    rule: RecurringSchedule,
    occ_date: datetime.date,
    db: Session,
    student_count_cache: Optional[Dict[int, int]] = None
) -> dict:
    group = rule.group
    if student_count_cache is not None and rule.group_id in student_count_cache:
        student_count = student_count_cache[rule.group_id]
    else:
        student_count = db.query(Student).filter(Student.group_id == rule.group_id, Student.is_active == True).count()
        if student_count_cache is not None:
            student_count_cache[rule.group_id] = student_count

    return {
        "id": None,
        "recurring_id": rule.id,
        "original_date": occ_date,
        "group_id": rule.group_id,
        "group_name": group.name if group else "",
        "group_color": group.color if (group and group.color) else "#4f46e5",
        "level": group.level if group else "",
        "date": occ_date,
        "start_time": rule.start_time,
        "end_time": rule.end_time,
        "topic": rule.topic,
        "location": rule.location or (group.location if group else "Salle 1"),
        "notes": None,
        "status": "scheduled",
        "student_count": student_count,
        "attended_count": 0,
        "is_completed": False,
        "has_conflict": False,
        "conflict_details": None,
        "is_recurring": True,
        "is_exception": False,
        "is_virtual": True,
        "created_at": rule.created_at
    }


def annotate_conflicts(items: List[dict]) -> List[dict]:
    """Annotate overlapping non-cancelled sessions on the same date."""
    by_date: Dict[datetime.date, List[dict]] = {}
    for item in items:
        if item.get("status") == "cancelled":
            continue
        by_date.setdefault(item["date"], []).append(item)

    for _, day_items in by_date.items():
        n = len(day_items)
        for i in range(n):
            for j in range(i + 1, n):
                a = day_items[i]
                b = day_items[j]
                if check_time_overlap(a["start_time"], a["end_time"], b["start_time"], b["end_time"]):
                    a["has_conflict"] = True
                    b["has_conflict"] = True
                    msg_a = f"Chevauchement avec {b['group_name']} ({b['start_time']} - {b['end_time']})"
                    msg_b = f"Chevauchement avec {a['group_name']} ({a['start_time']} - {a['end_time']})"
                    a["conflict_details"] = f"{a['conflict_details']} ; {msg_a}" if a.get("conflict_details") else msg_a
                    b["conflict_details"] = f"{b['conflict_details']} ; {msg_b}" if b.get("conflict_details") else msg_b
    return items


def get_effective_sessions_in_range(
    db: Session,
    tenant_id: int,
    d_start: datetime.date,
    d_end: datetime.date,
    group_id: Optional[int] = None,
    include_cancelled: bool = False
) -> List[dict]:
    """
    Compute the exact list of sessions in [d_start, d_end]:
    1. Fetch materialized sessions whose `date` OR `original_date` lies in [d_start, d_end].
    2. Track all overridden `(recurring_id, original_date)` occurrences (including moved or cancelled ones).
    3. Project active `RecurringSchedule` rules into [d_start, d_end] on matching weekdays (step +7d),
       skipping any overridden or already-materialized slots so duplicates never occur.
    4. Merge, sort chronologically, and annotate pairwise conflicts.
    """
    student_count_cache: Dict[int, int] = {}

    db_query = db.query(DBSession).filter(
        DBSession.user_id == tenant_id,
        or_(
            (DBSession.date >= d_start) & (DBSession.date <= d_end),
            (DBSession.original_date != None) & (DBSession.original_date >= d_start) & (DBSession.original_date <= d_end)
        )
    )
    if group_id and group_id > 0:
        db_query = db_query.filter(DBSession.group_id == group_id)

    db_rows = db_query.all()

    overridden_occ_keys = set()
    materialized_slot_keys = set()
    results: List[dict] = []

    for row in db_rows:
        if row.recurring_id is not None and row.original_date is not None:
            overridden_occ_keys.add((row.recurring_id, row.original_date))
        materialized_slot_keys.add((row.group_id, row.date, row.start_time))

        if d_start <= row.date <= d_end:
            if row.status == "cancelled" and not include_cancelled:
                continue
            results.append(build_session_out(row, db, student_count_cache))

    # Project recurring rules on demand
    rule_query = db.query(RecurringSchedule).filter(
        RecurringSchedule.user_id == tenant_id,
        RecurringSchedule.is_active == True,
        RecurringSchedule.start_date <= d_end,
        or_(RecurringSchedule.end_date == None, RecurringSchedule.end_date >= d_start)
    )
    if group_id and group_id > 0:
        rule_query = rule_query.filter(RecurringSchedule.group_id == group_id)

    rules = rule_query.all()
    for rule in rules:
        eff_start = max(d_start, rule.start_date)
        eff_end = min(d_end, rule.end_date) if rule.end_date else d_end
        if eff_start > eff_end:
            continue

        days_ahead = (rule.day_of_week - eff_start.weekday()) % 7
        occ_date = eff_start + datetime.timedelta(days=days_ahead)
        while occ_date <= eff_end:
            if (rule.id, occ_date) not in overridden_occ_keys and (rule.group_id, occ_date, rule.start_time) not in materialized_slot_keys:
                results.append(build_virtual_occurrence_out(rule, occ_date, db, student_count_cache))
            occ_date += datetime.timedelta(days=7)

    results.sort(key=lambda x: (x["date"], x["start_time"], x["group_id"]))
    return annotate_conflicts(results)


def detect_single_occurrence_conflict(
    db: Session,
    tenant_id: int,
    target_date: datetime.date,
    start_time: str,
    end_time: str,
    group_id: int,
    exclude_session_id: Optional[int] = None,
    exclude_recurring_key: Optional[Tuple[int, datetime.date]] = None
) -> Tuple[bool, Optional[str]]:
    """Check conflict on target_date against all effective (materialized + recurring) sessions."""
    effective = get_effective_sessions_in_range(db, tenant_id, target_date, target_date)
    for item in effective:
        if item.get("status") == "cancelled":
            continue
        if exclude_session_id and item.get("id") == exclude_session_id:
            continue
        if exclude_recurring_key and item.get("recurring_id") == exclude_recurring_key[0] and item.get("original_date") == exclude_recurring_key[1]:
            continue
        if check_time_overlap(start_time, end_time, item["start_time"], item["end_time"]):
            return True, f"Chevauchement d'horaire avec {item['group_name']} ({item['start_time']} - {item['end_time']})"
    return False, None


def detect_recurring_rule_conflict(
    db: Session,
    tenant_id: int,
    group_id: int,
    day_of_week: int,
    start_time: str,
    end_time: str,
    start_date: datetime.date,
    end_date: Optional[datetime.date] = None,
    exclude_rule_id: Optional[int] = None
) -> Tuple[bool, Optional[str]]:
    """Check conflict against other recurring rules on same weekday and upcoming punctual sessions."""
    other_rules = db.query(RecurringSchedule).filter(
        RecurringSchedule.user_id == tenant_id,
        RecurringSchedule.is_active == True,
        RecurringSchedule.day_of_week == day_of_week
    )
    if exclude_rule_id:
        other_rules = other_rules.filter(RecurringSchedule.id != exclude_rule_id)

    for r in other_rules.all():
        # Check if effective date spans overlap
        if r.end_date and r.end_date < start_date:
            continue
        if end_date and r.start_date > end_date:
            continue
        if check_time_overlap(start_time, end_time, r.start_time, r.end_time):
            grp_name = r.group.name if r.group else "un autre groupe"
            day_label = DAY_NAMES_FR[day_of_week] if 0 <= day_of_week < 7 else ""
            if r.group_id == group_id and r.start_time == start_time and r.end_time == end_time:
                return True, f"Une récurrence identique existe déjà pour {grp_name} ({day_label} {r.start_time} - {r.end_time})"
            return True, f"Chevauchement récurrent avec {grp_name} ({day_label} {r.start_time} - {r.end_time})"

    # Also check upcoming standalone punctual sessions (next 12 weeks) on that weekday
    horizon = start_date + datetime.timedelta(days=84)
    punctual = db.query(DBSession).filter(
        DBSession.user_id == tenant_id,
        DBSession.date >= start_date,
        DBSession.date <= horizon,
        DBSession.status != "cancelled",
        or_(DBSession.recurring_id == None, DBSession.recurring_id != exclude_rule_id) if exclude_rule_id else True
    ).all()
    for p in punctual:
        if p.date.weekday() == day_of_week and check_time_overlap(start_time, end_time, p.start_time, p.end_time):
            grp_name = p.group.name if p.group else "un autre groupe"
            return True, f"Chevauchement avec la séance du {p.date} ({grp_name} {p.start_time} - {p.end_time})"

    return False, None


# ── RECURRING RULES ENDPOINTS ──

@router.get("/recurring", response_model=List[RecurringScheduleOut])
def list_recurring_schedules(
    group_id: Optional[int] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    tenant_id = get_tenant_admin_id(current_user)
    query = db.query(RecurringSchedule).filter(
        RecurringSchedule.user_id == tenant_id,
        RecurringSchedule.is_active == True
    )
    if group_id and group_id > 0:
        query = query.filter(RecurringSchedule.group_id == group_id)
    rules = query.order_by(RecurringSchedule.day_of_week.asc(), RecurringSchedule.start_time.asc()).all()
    return [build_recurring_out(r, db) for r in rules]


@router.post("/recurring", response_model=RecurringScheduleOut)
def create_recurring_schedule(
    data: RecurringScheduleCreate,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    tenant_id = get_tenant_admin_id(admin_user)
    group = db.query(Group).filter(Group.id == data.group_id, Group.user_id == tenant_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Groupe non trouvé")

    if not (0 <= data.day_of_week <= 6):
        raise HTTPException(status_code=400, detail="Jour de la semaine invalide (0=Lundi à 6=Dimanche)")
    validate_time_range(data.start_time, data.end_time)

    today = datetime.date.today()
    curr_mon = today - datetime.timedelta(days=today.weekday())
    start_date = data.start_date or curr_mon

    has_conflict, conflict_msg = detect_recurring_rule_conflict(
        db=db,
        tenant_id=tenant_id,
        group_id=group.id,
        day_of_week=data.day_of_week,
        start_time=data.start_time,
        end_time=data.end_time,
        start_date=start_date,
        end_date=data.end_date
    )
    if has_conflict and not data.force:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"message": conflict_msg, "conflict_details": conflict_msg}
        )

    rule = RecurringSchedule(
        user_id=tenant_id,
        group_id=group.id,
        day_of_week=data.day_of_week,
        start_time=data.start_time,
        end_time=data.end_time,
        location=data.location or group.location or "Salle 1",
        topic=data.topic,
        start_date=start_date,
        end_date=data.end_date,
        is_active=True
    )
    db.add(rule)
    db.commit()
    db.refresh(rule)

    sync_group_schedule_summary(group.id, db)

    log_audit(
        db=db,
        user=admin_user,
        action="RECURRING_SCHEDULE_CREATED",
        entity_type="recurring_schedule",
        entity_id=rule.id,
        new_value={
            "group_id": rule.group_id,
            "day_of_week": rule.day_of_week,
            "start_time": rule.start_time,
            "end_time": rule.end_time,
            "start_date": str(rule.start_date)
        }
    )
    return build_recurring_out(rule, db)


@router.put("/recurring/{rule_id}", response_model=RecurringScheduleOut)
@router.patch("/recurring/{rule_id}", response_model=RecurringScheduleOut)
def update_recurring_schedule(
    rule_id: int,
    data: RecurringScheduleUpdate,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Update an entire recurring weekly series."""
    tenant_id = get_tenant_admin_id(admin_user)
    rule = db.query(RecurringSchedule).filter(
        RecurringSchedule.id == rule_id,
        RecurringSchedule.user_id == tenant_id
    ).first()
    if not rule:
        raise HTTPException(status_code=404, detail="Règle de récurrence non trouvée")

    new_group_id = data.group_id if data.group_id is not None else rule.group_id
    if new_group_id != rule.group_id:
        grp = db.query(Group).filter(Group.id == new_group_id, Group.user_id == tenant_id).first()
        if not grp:
            raise HTTPException(status_code=404, detail="Groupe non trouvé")

    new_day = data.day_of_week if data.day_of_week is not None else rule.day_of_week
    if not (0 <= new_day <= 6):
        raise HTTPException(status_code=400, detail="Jour de la semaine invalide")
    new_start = data.start_time or rule.start_time
    new_end = data.end_time or rule.end_time
    validate_time_range(new_start, new_end)
    new_start_date = data.start_date or rule.start_date
    new_end_date = data.end_date if data.end_date is not None else rule.end_date

    has_conflict, conflict_msg = detect_recurring_rule_conflict(
        db=db,
        tenant_id=tenant_id,
        group_id=new_group_id,
        day_of_week=new_day,
        start_time=new_start,
        end_time=new_end,
        start_date=new_start_date,
        end_date=new_end_date,
        exclude_rule_id=rule.id
    )
    if has_conflict and not data.force:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"message": conflict_msg, "conflict_details": conflict_msg}
        )

    old_group_id = rule.group_id
    old_val = {
        "group_id": rule.group_id,
        "day_of_week": rule.day_of_week,
        "start_time": rule.start_time,
        "end_time": rule.end_time,
        "location": rule.location
    }

    rule.group_id = new_group_id
    rule.day_of_week = new_day
    rule.start_time = new_start
    rule.end_time = new_end
    if data.location is not None:
        rule.location = data.location
    if data.topic is not None:
        rule.topic = data.topic
    if data.start_date is not None:
        rule.start_date = data.start_date
    if data.end_date is not None:
        rule.end_date = data.end_date
    if data.is_active is not None:
        rule.is_active = data.is_active

    # Remove future non-exception, un-attended materialized rows linked to this rule
    # so virtual occurrences cleanly project with the updated series schedule
    today = datetime.date.today()
    future_linked = db.query(DBSession).filter(
        DBSession.recurring_id == rule.id,
        DBSession.date >= today,
        DBSession.is_exception == False
    ).all()
    for fl in future_linked:
        has_att = db.query(Attendance).filter(Attendance.session_id == fl.id).count() > 0
        if not has_att:
            db.delete(fl)

    db.commit()
    db.refresh(rule)

    sync_group_schedule_summary(old_group_id, db)
    if new_group_id != old_group_id:
        sync_group_schedule_summary(new_group_id, db)

    log_audit(
        db=db,
        user=admin_user,
        action="RECURRING_SCHEDULE_UPDATED",
        entity_type="recurring_schedule",
        entity_id=rule.id,
        old_value=old_val,
        new_value={
            "group_id": rule.group_id,
            "day_of_week": rule.day_of_week,
            "start_time": rule.start_time,
            "end_time": rule.end_time,
            "location": rule.location
        }
    )
    return build_recurring_out(rule, db)


@router.delete("/recurring/{rule_id}")
def delete_recurring_schedule(
    rule_id: int,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Delete an entire recurring weekly series while preserving past attendance history."""
    tenant_id = get_tenant_admin_id(admin_user)
    rule = db.query(RecurringSchedule).filter(
        RecurringSchedule.id == rule_id,
        RecurringSchedule.user_id == tenant_id
    ).first()
    if not rule:
        raise HTTPException(status_code=404, detail="Règle de récurrence non trouvée")

    group_id = rule.group_id
    old_val = {
        "group_id": rule.group_id,
        "day_of_week": rule.day_of_week,
        "start_time": rule.start_time,
        "end_time": rule.end_time
    }

    # Preserve past/attended sessions; clean up future un-attended materialized/cancelled rows
    today = datetime.date.today()
    linked_sessions = db.query(DBSession).filter(DBSession.recurring_id == rule.id).all()
    for ls in linked_sessions:
        has_att = db.query(Attendance).filter(Attendance.session_id == ls.id).count() > 0
        if not has_att and (ls.date >= today or ls.status == "cancelled"):
            db.delete(ls)
        else:
            ls.recurring_id = None

    db.delete(rule)
    db.commit()

    sync_group_schedule_summary(group_id, db)

    log_audit(
        db=db,
        user=admin_user,
        action="RECURRING_SCHEDULE_DELETED",
        entity_type="recurring_schedule",
        entity_id=rule_id,
        old_value=old_val
    )
    return {"success": True, "message": "Série récurrente supprimée avec succès."}


# ── TIMETABLE & SESSIONS LISTING ──

@router.get("/timetable-summary")
def get_timetable_summary(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    tenant_id = get_tenant_admin_id(current_user)
    today = datetime.date.today()

    if start_date:
        try:
            d_start = datetime.datetime.strptime(start_date, "%Y-%m-%d").date()
        except Exception:
            d_start = today - datetime.timedelta(days=today.weekday())
    else:
        d_start = today - datetime.timedelta(days=today.weekday())

    if end_date:
        try:
            d_end = datetime.datetime.strptime(end_date, "%Y-%m-%d").date()
        except Exception:
            d_end = d_start + datetime.timedelta(days=6)
    else:
        d_end = d_start + datetime.timedelta(days=6)

    effective_sessions = get_effective_sessions_in_range(db, tenant_id, d_start, d_end)
    active_rules = db.query(RecurringSchedule).filter(
        RecurringSchedule.user_id == tenant_id,
        RecurringSchedule.is_active == True
    ).order_by(RecurringSchedule.day_of_week.asc(), RecurringSchedule.start_time.asc()).all()

    items = []
    total_weekly_minutes = 0
    group_capacities = {g.id: g.capacity for g in db.query(Group).filter(Group.user_id == tenant_id).all()}

    for s in effective_sessions:
        try:
            h1, m1 = map(int, s["start_time"].split(":"))
            h2, m2 = map(int, s["end_time"].split(":"))
            dur_min = (h2 * 60 + m2) - (h1 * 60 + m1)
            if dur_min <= 0:
                dur_min = 120
        except Exception:
            dur_min = 120

        total_weekly_minutes += dur_min
        day_idx = s["date"].weekday()

        items.append({
            "session_id": s["id"],
            "recurring_id": s["recurring_id"],
            "original_date": str(s["original_date"]) if s.get("original_date") else None,
            "group_id": s["group_id"],
            "group_name": s["group_name"],
            "level": s["level"],
            "date": s["date"],
            "day_of_week": day_idx,
            "day_name_fr": DAY_NAMES_FR[day_idx] if 0 <= day_idx < 7 else "",
            "day_name_ar": DAY_NAMES_AR[day_idx] if 0 <= day_idx < 7 else "",
            "start_time": s["start_time"],
            "end_time": s["end_time"],
            "duration_minutes": dur_min,
            "location": s["location"] or "Salle 1",
            "topic": s.get("topic"),
            "color": s["group_color"] or "#4f46e5",
            "student_count": s["student_count"],
            "capacity": group_capacities.get(s["group_id"], 15),
            "is_recurring": s["is_recurring"],
            "is_exception": s["is_exception"],
            "is_virtual": s["is_virtual"],
            "has_conflict": s["has_conflict"],
            "conflict_details": s["conflict_details"]
        })

    total_hours = round(total_weekly_minutes / 60, 1)

    days_breakdown = []
    for day_idx in range(7):
        day_items = [it for it in items if it["day_of_week"] == day_idx]
        day_mins = sum(it["duration_minutes"] for it in day_items)
        day_hrs = round(day_mins / 60, 1)
        if day_mins == 0:
            formatted_hrs = "0h"
        elif day_mins % 60 == 0:
            formatted_hrs = f"{day_mins // 60}h"
        else:
            formatted_hrs = f"{day_mins // 60}h{day_mins % 60:02d}"

        days_breakdown.append({
            "day_of_week": day_idx,
            "day_name_fr": DAY_NAMES_FR[day_idx],
            "day_name_ar": DAY_NAMES_AR[day_idx],
            "sessions_count": len(day_items),
            "total_minutes": day_mins,
            "total_hours": day_hrs,
            "total_hours_formatted": formatted_hrs,
            "sessions": day_items
        })

    all_groups_count = db.query(Group).filter(Group.user_id == tenant_id).count()

    return {
        "week_start": d_start.isoformat(),
        "week_end": d_end.isoformat(),
        "total_groups": all_groups_count,
        "active_scheduled_groups": len(items),
        "recurring_rules_count": len(active_rules),
        "total_weekly_hours": total_hours,
        "total_weekly_minutes": total_weekly_minutes,
        "schedule_items": items,
        "days_breakdown": days_breakdown,
        "recurring_rules": [build_recurring_out(r, db) for r in active_rules]
    }


@router.get("", response_model=List[SessionOut])
def list_sessions(
    start_date: Optional[str] = None,
    end_date: Optional[str] = None,
    group_id: Optional[int] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    tenant_id = get_tenant_admin_id(current_user)
    today = datetime.date.today()

    if start_date:
        try:
            d_start = datetime.datetime.strptime(start_date, "%Y-%m-%d").date()
        except Exception:
            d_start = today - datetime.timedelta(days=today.weekday())
    else:
        d_start = today - datetime.timedelta(days=today.weekday())

    if end_date:
        try:
            d_end = datetime.datetime.strptime(end_date, "%Y-%m-%d").date()
        except Exception:
            d_end = d_start + datetime.timedelta(days=6)
    else:
        d_end = d_start + datetime.timedelta(days=6)

    return get_effective_sessions_in_range(db, tenant_id, d_start, d_end, group_id=group_id)


@router.post("", response_model=SessionOut)
@router.post("/resolve", response_model=SessionOut)
def create_session(
    data: SessionCreate,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    Create either:
    - A weekly recurring schedule rule (`is_recurring=True` or `make_recurring=True`), returning its first occurrence; OR
    - A single punctual session (when `is_recurring=False`).
    Also supports materializing a virtual recurring occurrence when called via `/resolve`.
    """
    tenant_id = get_tenant_admin_id(admin_user)
    group = db.query(Group).filter(Group.id == data.group_id, Group.user_id == tenant_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Groupe non trouvé")

    start_time = data.start_time or "08:00"
    end_time = data.end_time or "10:00"
    validate_time_range(start_time, end_time)
    location = data.location or group.location or "Salle 1"

    is_recurring = bool(data.is_recurring or data.make_recurring)
    if is_recurring:
        today = datetime.date.today()
        base_date = data.date or today
        day_of_week = data.day_of_week if data.day_of_week is not None else base_date.weekday()
        if not (0 <= day_of_week <= 6):
            raise HTTPException(status_code=400, detail="Jour de la semaine invalide (0=Lundi à 6=Dimanche)")

        # Anchor start_date on the chosen day within base_date's week (or explicit data.start_date)
        if data.start_date:
            eff_start_date = data.start_date
        else:
            base_mon = base_date - datetime.timedelta(days=base_date.weekday())
            eff_start_date = base_mon + datetime.timedelta(days=day_of_week)

        has_conflict, conflict_msg = detect_recurring_rule_conflict(
            db=db,
            tenant_id=tenant_id,
            group_id=group.id,
            day_of_week=day_of_week,
            start_time=start_time,
            end_time=end_time,
            start_date=eff_start_date
        )
        if has_conflict and not data.force:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"message": conflict_msg, "conflict_details": conflict_msg}
            )

        rule = RecurringSchedule(
            user_id=tenant_id,
            group_id=group.id,
            day_of_week=day_of_week,
            start_time=start_time,
            end_time=end_time,
            location=location,
            topic=data.topic,
            start_date=eff_start_date,
            is_active=True
        )
        db.add(rule)
        db.commit()
        db.refresh(rule)

        sync_group_schedule_summary(group.id, db)

        log_audit(
            db=db,
            user=admin_user,
            action="RECURRING_SCHEDULE_CREATED",
            entity_type="recurring_schedule",
            entity_id=rule.id,
            new_value={
                "group_id": rule.group_id,
                "day_of_week": rule.day_of_week,
                "start_time": rule.start_time,
                "end_time": rule.end_time,
                "start_date": str(rule.start_date)
            }
        )

        return build_virtual_occurrence_out(rule, eff_start_date, db)

    # Punctual single session (or /resolve materialization)
    target_date = data.date or datetime.date.today()

    # Check if an existing session for this group+date+time already exists (idempotent resolve)
    existing_same = db.query(DBSession).filter(
        DBSession.user_id == tenant_id,
        DBSession.group_id == group.id,
        DBSession.date == target_date,
        DBSession.start_time == start_time,
        DBSession.status != "cancelled"
    ).first()
    if existing_same:
        return build_session_out(existing_same, db)

    # Check if matching active recurring rule covers this exact date (for /resolve materialization)
    matching_rule = db.query(RecurringSchedule).filter(
        RecurringSchedule.user_id == tenant_id,
        RecurringSchedule.group_id == group.id,
        RecurringSchedule.day_of_week == target_date.weekday(),
        RecurringSchedule.start_time == start_time,
        RecurringSchedule.is_active == True,
        RecurringSchedule.start_date <= target_date,
        or_(RecurringSchedule.end_date == None, RecurringSchedule.end_date >= target_date)
    ).first()

    exclude_rec_key = (matching_rule.id, target_date) if matching_rule else None

    has_conflict, conflict_msg = detect_single_occurrence_conflict(
        db=db,
        tenant_id=tenant_id,
        target_date=target_date,
        start_time=start_time,
        end_time=end_time,
        group_id=group.id,
        exclude_recurring_key=exclude_rec_key
    )
    if has_conflict and not data.force:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"message": conflict_msg, "conflict_details": conflict_msg}
        )

    sess = DBSession(
        user_id=tenant_id,
        group_id=group.id,
        recurring_id=matching_rule.id if matching_rule else None,
        original_date=target_date if matching_rule else None,
        is_exception=False,
        date=target_date,
        start_time=start_time,
        end_time=end_time,
        topic=data.topic,
        location=location,
        notes=data.notes,
        status=data.status or "scheduled"
    )
    db.add(sess)
    db.commit()
    db.refresh(sess)

    log_audit(
        db=db,
        user=admin_user,
        action="SESSION_CREATED",
        entity_type="session",
        entity_id=sess.id,
        new_value={"date": str(sess.date), "group_id": sess.group_id, "start_time": sess.start_time, "end_time": sess.end_time}
    )

    return build_session_out(sess, db)


@router.post("/set-group-recurring")
@router.post("/schedule")
def set_group_recurring_slot(
    data: GroupScheduleSet,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Create a recurring weekly schedule rule for a group from Timetable / Group modal."""
    tenant_id = get_tenant_admin_id(admin_user)
    group = db.query(Group).filter(Group.id == data.group_id, Group.user_id == tenant_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Groupe non trouvé")

    if not (0 <= data.day_of_week <= 6):
        raise HTTPException(status_code=400, detail="Jour de la semaine invalide")
    validate_time_range(data.start_time, data.end_time)

    today = datetime.date.today()
    curr_mon = today - datetime.timedelta(days=today.weekday())
    start_date = curr_mon + datetime.timedelta(days=data.day_of_week)

    has_conflict, conflict_msg = detect_recurring_rule_conflict(
        db=db,
        tenant_id=tenant_id,
        group_id=group.id,
        day_of_week=data.day_of_week,
        start_time=data.start_time,
        end_time=data.end_time,
        start_date=start_date
    )
    if has_conflict and not data.force:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail={"message": conflict_msg, "conflict_details": conflict_msg}
        )

    rule = RecurringSchedule(
        user_id=tenant_id,
        group_id=group.id,
        day_of_week=data.day_of_week,
        start_time=data.start_time,
        end_time=data.end_time,
        location=data.location or group.location or "Salle 1",
        topic=data.topic,
        start_date=start_date,
        is_active=True
    )
    db.add(rule)
    db.commit()
    db.refresh(rule)

    sync_group_schedule_summary(group.id, db)

    day_name = DAY_NAMES_FR[data.day_of_week]
    return {
        "success": True,
        "message": f"Horaire récurrent enregistré : {group.name} — Chaque {day_name} ({data.start_time} - {data.end_time})",
        "recurring_id": rule.id,
        "session_id": None
    }


@router.post("/occurrence/exception", response_model=SessionOut)
def create_or_update_occurrence_exception(
    data: SessionUpdate,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """
    Modify a single virtual occurrence of a recurring rule (exception) OR update the whole series.
    Requires `recurring_id` and `original_date` in payload.
    """
    tenant_id = get_tenant_admin_id(admin_user)
    if not data.recurring_id or not data.original_date:
        raise HTTPException(status_code=400, detail="recurring_id et original_date sont requis.")

    rule = db.query(RecurringSchedule).filter(
        RecurringSchedule.id == data.recurring_id,
        RecurringSchedule.user_id == tenant_id
    ).first()
    if not rule:
        raise HTTPException(status_code=404, detail="Règle de récurrence non trouvée")

    if data.scope == "series":
        new_date = data.date or data.original_date
        upd = RecurringScheduleUpdate(
            group_id=data.group_id,
            day_of_week=data.day_of_week if data.day_of_week is not None else new_date.weekday(),
            start_time=data.start_time,
            end_time=data.end_time,
            location=data.location,
            topic=data.topic,
            force=data.force
        )
        updated_rule = update_recurring_schedule(rule.id, upd, admin_user=admin_user, db=db)
        ref_date = data.date or data.original_date
        ref_mon = ref_date - datetime.timedelta(days=ref_date.weekday())
        occ_d = ref_mon + datetime.timedelta(days=updated_rule["day_of_week"])
        rule_obj = db.query(RecurringSchedule).filter(RecurringSchedule.id == rule.id).first()
        return build_virtual_occurrence_out(rule_obj, occ_d, db)

    # Single occurrence exception
    target_date = data.date or data.original_date
    start_time = data.start_time or rule.start_time
    end_time = data.end_time or rule.end_time
    validate_time_range(start_time, end_time)
    target_group_id = data.group_id or rule.group_id
    location = data.location if data.location is not None else rule.location
    topic = data.topic if data.topic is not None else rule.topic
    new_status = data.status or "scheduled"

    existing_exc = db.query(DBSession).filter(
        DBSession.user_id == tenant_id,
        DBSession.recurring_id == rule.id,
        DBSession.original_date == data.original_date
    ).first()

    if new_status != "cancelled":
        has_conflict, conflict_msg = detect_single_occurrence_conflict(
            db=db,
            tenant_id=tenant_id,
            target_date=target_date,
            start_time=start_time,
            end_time=end_time,
            group_id=target_group_id,
            exclude_session_id=existing_exc.id if existing_exc else None,
            exclude_recurring_key=(rule.id, data.original_date)
        )
        if has_conflict and not data.force:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"message": conflict_msg, "conflict_details": conflict_msg}
            )

    if existing_exc:
        existing_exc.group_id = target_group_id
        existing_exc.date = target_date
        existing_exc.start_time = start_time
        existing_exc.end_time = end_time
        existing_exc.location = location or "Salle 1"
        existing_exc.topic = topic
        existing_exc.notes = data.notes if data.notes is not None else existing_exc.notes
        existing_exc.status = new_status
        existing_exc.is_exception = True
        sess = existing_exc
    else:
        sess = DBSession(
            user_id=tenant_id,
            group_id=target_group_id,
            recurring_id=rule.id,
            original_date=data.original_date,
            is_exception=True,
            date=target_date,
            start_time=start_time,
            end_time=end_time,
            topic=topic,
            location=location or "Salle 1",
            notes=data.notes,
            status=new_status
        )
        db.add(sess)

    db.commit()
    db.refresh(sess)

    log_audit(
        db=db,
        user=admin_user,
        action="OCCURRENCE_EXCEPTION_SAVED",
        entity_type="session",
        entity_id=sess.id,
        new_value={
            "recurring_id": rule.id,
            "original_date": str(data.original_date),
            "new_date": str(sess.date),
            "start_time": sess.start_time,
            "end_time": sess.end_time,
            "status": sess.status
        }
    )
    return build_session_out(sess, db)


@router.post("/occurrence/cancel")
def cancel_single_occurrence(
    data: dict,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Cancel/delete a single virtual occurrence of a recurring schedule without altering other weeks."""
    tenant_id = get_tenant_admin_id(admin_user)
    recurring_id = data.get("recurring_id")
    orig_str = data.get("original_date") or data.get("date")
    if not recurring_id or not orig_str:
        raise HTTPException(status_code=400, detail="recurring_id et original_date sont requis.")

    try:
        orig_date = datetime.date.fromisoformat(str(orig_str))
    except ValueError:
        raise HTTPException(status_code=400, detail="Format de date invalide.")

    rule = db.query(RecurringSchedule).filter(
        RecurringSchedule.id == int(recurring_id),
        RecurringSchedule.user_id == tenant_id
    ).first()
    if not rule:
        raise HTTPException(status_code=404, detail="Règle de récurrence non trouvée")

    existing = db.query(DBSession).filter(
        DBSession.user_id == tenant_id,
        DBSession.recurring_id == rule.id,
        DBSession.original_date == orig_date
    ).first()

    if existing:
        existing.status = "cancelled"
        existing.is_exception = True
    else:
        existing = DBSession(
            user_id=tenant_id,
            group_id=rule.group_id,
            recurring_id=rule.id,
            original_date=orig_date,
            is_exception=True,
            date=orig_date,
            start_time=rule.start_time,
            end_time=rule.end_time,
            location=rule.location or "Salle 1",
            status="cancelled"
        )
        db.add(existing)
    db.commit()

    log_audit(
        db=db,
        user=admin_user,
        action="OCCURRENCE_CANCELLED",
        entity_type="session",
        entity_id=existing.id,
        new_value={"recurring_id": rule.id, "original_date": str(orig_date)}
    )
    return {"success": True, "message": "Occurrence supprimée pour cette date uniquement."}


@router.put("/{session_id}", response_model=SessionOut)
@router.patch("/{session_id}", response_model=SessionOut)
def update_session(
    session_id: int,
    data: SessionUpdate,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    tenant_id = get_tenant_admin_id(admin_user)
    sess = db.query(DBSession).filter(DBSession.id == session_id, DBSession.user_id == tenant_id).first()
    if not sess:
        raise HTTPException(status_code=404, detail="Séance non trouvée")

    # If user chose to apply edit to the entire recurring series
    if data.scope == "series" and sess.recurring_id:
        new_date = data.date or sess.date
        upd = RecurringScheduleUpdate(
            group_id=data.group_id,
            day_of_week=data.day_of_week if data.day_of_week is not None else new_date.weekday(),
            start_time=data.start_time,
            end_time=data.end_time,
            location=data.location,
            topic=data.topic,
            force=data.force
        )
        update_recurring_schedule(sess.recurring_id, upd, admin_user=admin_user, db=db)
        refreshed = db.query(DBSession).filter(DBSession.id == session_id).first()
        if refreshed:
            return build_session_out(refreshed, db)
        rule_obj = db.query(RecurringSchedule).filter(RecurringSchedule.id == sess.recurring_id).first()
        occ_mon = new_date - datetime.timedelta(days=new_date.weekday())
        return build_virtual_occurrence_out(rule_obj, occ_mon + datetime.timedelta(days=rule_obj.day_of_week), db)

    target_date = data.date or sess.date
    start_time = data.start_time or sess.start_time
    end_time = data.end_time or sess.end_time
    validate_time_range(start_time, end_time)
    group_id = data.group_id or sess.group_id

    if (data.status or sess.status) != "cancelled":
        has_conflict, conflict_msg = detect_single_occurrence_conflict(
            db=db,
            tenant_id=tenant_id,
            target_date=target_date,
            start_time=start_time,
            end_time=end_time,
            group_id=group_id,
            exclude_session_id=sess.id
        )
        if has_conflict and not data.force:
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail={"message": conflict_msg, "conflict_details": conflict_msg}
            )

    old_val = {"date": str(sess.date), "start_time": sess.start_time, "end_time": sess.end_time, "status": sess.status}

    # If this session belongs to a recurring rule and date/time/group/location changed, mark as exception
    if sess.recurring_id is not None:
        if sess.original_date is None:
            sess.original_date = sess.date
        if (
            (data.date and data.date != sess.date)
            or (data.start_time and data.start_time != sess.start_time)
            or (data.end_time and data.end_time != sess.end_time)
            or (data.group_id and data.group_id != sess.group_id)
            or (data.location is not None and data.location != sess.location)
        ):
            sess.is_exception = True

    if data.group_id:
        sess.group_id = data.group_id
    if data.date:
        sess.date = data.date
    if data.start_time:
        sess.start_time = data.start_time
    if data.end_time:
        sess.end_time = data.end_time
    if data.topic is not None:
        sess.topic = data.topic
    if data.location is not None:
        sess.location = data.location
    if data.notes is not None:
        sess.notes = data.notes
    if data.status:
        sess.status = data.status

    db.commit()
    db.refresh(sess)

    log_audit(
        db=db,
        user=admin_user,
        action="SESSION_UPDATED",
        entity_type="session",
        entity_id=sess.id,
        old_value=old_val,
        new_value={"date": str(sess.date), "start_time": sess.start_time, "end_time": sess.end_time, "status": sess.status}
    )

    return build_session_out(sess, db)


@router.delete("/group/{group_id}")
def delete_group_sessions(
    group_id: int,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    tenant_id = get_tenant_admin_id(admin_user)
    db.query(RecurringSchedule).filter(RecurringSchedule.group_id == group_id, RecurringSchedule.user_id == tenant_id).delete()
    deleted_count = db.query(DBSession).filter(DBSession.group_id == group_id, DBSession.user_id == tenant_id).delete()
    db.commit()
    sync_group_schedule_summary(group_id, db)
    return {"success": True, "message": f"{deleted_count} séance(s) et règles associées supprimée(s)."}


@router.delete("/by-date/{group_id}/{date_str}")
def delete_session_by_date(
    group_id: int,
    date_str: str,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    tenant_id = get_tenant_admin_id(admin_user)
    target_date = datetime.datetime.strptime(date_str, "%Y-%m-%d").date()
    sess = db.query(DBSession).filter(DBSession.group_id == group_id, DBSession.date == target_date, DBSession.user_id == tenant_id).first()
    if sess:
        if sess.recurring_id:
            sess.status = "cancelled"
            sess.is_exception = True
            db.commit()
        else:
            db.delete(sess)
            db.commit()
        return {"success": True, "message": "Séance supprimée avec succès."}

    # Check if virtual recurring occurrence exists on that date
    rule = db.query(RecurringSchedule).filter(
        RecurringSchedule.group_id == group_id,
        RecurringSchedule.user_id == tenant_id,
        RecurringSchedule.day_of_week == target_date.weekday(),
        RecurringSchedule.is_active == True,
        RecurringSchedule.start_date <= target_date
    ).first()
    if not rule:
        raise HTTPException(status_code=404, detail="Séance non trouvée")

    cancel_single_occurrence({"recurring_id": rule.id, "original_date": target_date.isoformat()}, admin_user=admin_user, db=db)
    return {"success": True, "message": "Occurrence supprimée avec succès."}


@router.delete("/{session_id}")
def delete_session(
    session_id: int,
    scope: str = Query("single", pattern="^(single|series)$"),
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    """Delete a single session (or single occurrence / entire series if recurring)."""
    tenant_id = get_tenant_admin_id(admin_user)
    sess = db.query(DBSession).filter(DBSession.id == session_id, DBSession.user_id == tenant_id).first()
    if not sess:
        raise HTTPException(status_code=404, detail="Séance non trouvée")

    if scope == "series" and sess.recurring_id:
        return delete_recurring_schedule(sess.recurring_id, admin_user=admin_user, db=db)

    old_info = {"date": str(sess.date), "start_time": sess.start_time, "group_id": sess.group_id}

    # If materialized from a recurring rule, mark cancelled exception so virtual engine won't regenerate it
    if sess.recurring_id is not None:
        if sess.original_date is None:
            sess.original_date = sess.date
        sess.status = "cancelled"
        sess.is_exception = True
        db.commit()
    else:
        db.delete(sess)
        db.commit()

    log_audit(
        db=db,
        user=admin_user,
        action="SESSION_DELETED",
        entity_type="session",
        entity_id=session_id,
        old_value=old_info
    )

    return {
        "success": True,
        "message": "Séance supprimée avec succès."
    }
