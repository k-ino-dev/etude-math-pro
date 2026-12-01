from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from ..database import get_db
from ..models import Attendance, Session as DBSession, RecurringSchedule, Student, Group, User
from ..schemas import AttendanceBulkCreate, AttendanceOut
from sqlalchemy import or_
from .auth import get_current_user, get_tenant_admin_id, log_audit

router = APIRouter(prefix="/api/attendance", tags=["attendance"])

@router.get("/session/{session_id}")
def get_session_attendance(
    session_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    tenant_id = get_tenant_admin_id(current_user)
    session = db.query(DBSession).join(Group).filter(DBSession.id == session_id, Group.user_id == tenant_id).first()
    if not session:
        group = db.query(Group).filter(Group.id == session_id, Group.user_id == tenant_id).first()
        if group:
            import datetime
            today = datetime.date.today()
            session = db.query(DBSession).filter(DBSession.group_id == group.id, DBSession.date == today).first()
            if not session:
                session = DBSession(
                    group_id=group.id,
                    user_id=tenant_id,
                    date=today,
                    start_time=group.start_time or "10:00",
                    end_time=group.end_time or "12:00",
                    location=group.location or "Salle 1",
                    status="completed"
                )
                db.add(session)
                db.commit()
                db.refresh(session)
        else:
            raise HTTPException(status_code=404, detail="Séance non trouvée")
        
    group = db.query(Group).filter(Group.id == session.group_id).first()
    students = db.query(Student).filter(Student.group_id == session.group_id, Student.is_active == True, Student.user_id == tenant_id).order_by(Student.last_name.asc(), Student.first_name.asc()).all()
    
    # Existing attendance records for this session
    existing_records = {
        att.student_id: att for att in db.query(Attendance).filter(Attendance.session_id == session.id).all()
    }
    
    student_list = []
    for s in students:
        att = existing_records.get(s.id)
        student_list.append({
            "student_id": s.id,
            "student_code": s.student_code,
            "student_name": f"{s.first_name} {s.last_name}",
            "status": att.status if att else "present",
            "attendance_id": att.id if att else None,
            "notes": att.notes if att else ""
        })
        
    return {
        "session_id": session.id,
        "date": session.date,
        "start_time": session.start_time,
        "end_time": session.end_time,
        "group_id": session.group_id,
        "group_name": group.name if group else "",
        "level": group.level if group else "",
        "topic": session.topic or "",
        "notes": session.notes or "",
        "is_recorded": len(existing_records) > 0,
        "students": student_list
    }

@router.get("/for-date/{group_id}/{date_str}")
def get_or_create_attendance_for_date(
    group_id: int,
    date_str: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    import datetime
    tenant_id = get_tenant_admin_id(current_user)
    target_date = datetime.datetime.strptime(date_str, "%Y-%m-%d").date()
    group = db.query(Group).filter(Group.id == group_id, Group.user_id == tenant_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Groupe non trouvé")

    session = db.query(DBSession).filter(
        DBSession.group_id == group_id,
        DBSession.date == target_date,
        DBSession.status != "cancelled"
    ).first()

    if not session:
        # Check if there is an active recurring rule covering this group & weekday
        rule = db.query(RecurringSchedule).filter(
            RecurringSchedule.user_id == tenant_id,
            RecurringSchedule.group_id == group_id,
            RecurringSchedule.day_of_week == target_date.weekday(),
            RecurringSchedule.is_active == True,
            RecurringSchedule.start_date <= target_date,
            or_(RecurringSchedule.end_date == None, RecurringSchedule.end_date >= target_date)
        ).first()

        session = DBSession(
            user_id=tenant_id,
            group_id=group_id,
            recurring_id=rule.id if rule else None,
            original_date=target_date if rule else None,
            is_exception=False,
            date=target_date,
            start_time=(rule.start_time if rule else group.start_time) or "17:00",
            end_time=(rule.end_time if rule else group.end_time) or "18:30",
            topic=rule.topic if rule else None,
            location=(rule.location if rule else group.location) or "Salle 1",
            status="scheduled"
        )
        db.add(session)
        db.commit()
        db.refresh(session)

    return get_session_attendance(session.id, current_user=current_user, db=db)

@router.post("/bulk")
def record_bulk_attendance(
    data: AttendanceBulkCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    tenant_id = get_tenant_admin_id(current_user)
    session = db.query(DBSession).join(Group).filter(DBSession.id == data.session_id, Group.user_id == tenant_id).first()
    if not session:
        group = db.query(Group).filter(Group.id == data.session_id, Group.user_id == tenant_id).first()
        if group:
            import datetime
            today = datetime.date.today()
            session = db.query(DBSession).filter(DBSession.group_id == group.id, DBSession.date == today).first()
            if not session:
                session = DBSession(
                    group_id=group.id,
                    user_id=tenant_id,
                    date=today,
                    start_time=group.start_time or "10:00",
                    end_time=group.end_time or "12:00",
                    location=group.location or "Salle 1",
                    status="completed"
                )
                db.add(session)
                db.commit()
                db.refresh(session)
        else:
            raise HTTPException(status_code=404, detail="Séance non trouvée")
        
    # Update session topic and notes
    if data.topic is not None:
        session.topic = data.topic
    if data.notes is not None:
        session.notes = data.notes
    session.status = "completed"
    
    # Process each record
    present_count = 0
    absent_count = 0
    for rec in data.records:
        # Check student belongs to tenant
        student = db.query(Student).filter(Student.id == rec.student_id, Student.user_id == tenant_id).first()
        if not student:
            continue
            
        existing = db.query(Attendance).filter(
            Attendance.session_id == session.id,
            Attendance.student_id == rec.student_id
        ).first()
        
        if existing:
            existing.status = rec.status
            existing.notes = rec.notes
        else:
            new_att = Attendance(
                session_id=session.id,
                student_id=rec.student_id,
                status=rec.status,
                notes=rec.notes
            )
            db.add(new_att)
            
        if rec.status in ["present", "late"]:
            present_count += 1
        else:
            absent_count += 1
            
    db.commit()
    
    log_audit(
        db=db,
        user=current_user,
        action="ATTENDANCE_RECORDED",
        entity_type="Session",
        entity_id=session.id,
        new_values={
            "session_id": session.id,
            "present_count": present_count,
            "absent_count": absent_count,
            "topic": session.topic
        }
    )
    
    return {"success": True, "message": "Présences enregistrées avec succès"}


