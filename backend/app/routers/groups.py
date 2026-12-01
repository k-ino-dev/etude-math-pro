import datetime
from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List, Optional
from ..database import get_db
from ..models import Group, Student, User, RecurringSchedule
from ..schemas import GroupCreate, GroupUpdate, GroupOut, StudentOut
from .students import build_student_out
from .auth import get_current_user, require_admin, get_tenant_admin_id, log_audit
from .sessions import sync_group_schedule_summary

router = APIRouter(prefix="/api/groups", tags=["groups"])

def build_group_out(group: Group, db: Session) -> dict:
    count = db.query(Student).filter(Student.group_id == group.id, Student.is_active == True).count()
    return {
        "id": group.id,
        "name": group.name,
        "level": group.level,
        "subject": group.subject,
        "capacity": group.capacity,
        "schedule": group.schedule,
        "day_of_week": group.day_of_week,
        "start_time": group.start_time,
        "end_time": group.end_time,
        "location": group.location,
        "color": group.color,
        "created_at": group.created_at,
        "student_count": count,
        "is_full": count >= group.capacity
    }

@router.get("", response_model=List[GroupOut])
def list_groups(
    level: Optional[str] = None,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    tenant_id = get_tenant_admin_id(current_user)
    query = db.query(Group).filter(Group.user_id == tenant_id)
    if level and level != "all":
        query = query.filter(Group.level == level)
    groups = query.order_by(Group.level.asc(), Group.name.asc()).all()
    return [build_group_out(g, db) for g in groups]

@router.post("", response_model=GroupOut)
def create_group(
    data: GroupCreate,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    tenant_id = get_tenant_admin_id(admin_user)
    group = Group(
        user_id=tenant_id,
        name=data.name.strip(),
        level=data.level,
        subject=data.subject or "Mathématiques",
        capacity=data.capacity or 15,
        schedule=data.schedule,
        day_of_week=data.day_of_week,
        start_time=data.start_time,
        end_time=data.end_time,
        location=data.location or "Salle 1",
        color=data.color or "#4f46e5"
    )
    db.add(group)
    db.commit()
    db.refresh(group)

    if data.day_of_week is not None and data.start_time and data.end_time and data.start_time < data.end_time:
        today = datetime.date.today()
        curr_mon = today - datetime.timedelta(days=today.weekday())
        start_d = curr_mon + datetime.timedelta(days=data.day_of_week)
        rule = RecurringSchedule(
            user_id=tenant_id,
            group_id=group.id,
            day_of_week=data.day_of_week,
            start_time=data.start_time,
            end_time=data.end_time,
            location=group.location or "Salle 1",
            start_date=start_d,
            is_active=True
        )
        db.add(rule)
        db.commit()
        sync_group_schedule_summary(group.id, db)
        db.refresh(group)

    log_audit(
        db=db,
        user=admin_user,
        action="GROUP_CREATED",
        entity_type="group",
        entity_id=group.id,
        new_value={"name": group.name, "level": group.level, "capacity": group.capacity}
    )

    return build_group_out(group, db)

@router.get("/{group_id}", response_model=GroupOut)
def get_group(
    group_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    tenant_id = get_tenant_admin_id(current_user)
    group = db.query(Group).filter(Group.id == group_id, Group.user_id == tenant_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Groupe non trouvé")
    return build_group_out(group, db)

@router.get("/{group_id}/students", response_model=List[StudentOut])
def get_group_students(
    group_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db)
):
    tenant_id = get_tenant_admin_id(current_user)
    group = db.query(Group).filter(Group.id == group_id, Group.user_id == tenant_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Groupe non trouvé")
    students = db.query(Student).filter(Student.group_id == group.id, Student.is_active == True, Student.user_id == tenant_id).order_by(Student.last_name.asc()).all()
    return [build_student_out(s, db) for s in students]

@router.put("/{group_id}", response_model=GroupOut)
def update_group(
    group_id: int,
    data: GroupUpdate,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    tenant_id = get_tenant_admin_id(admin_user)
    group = db.query(Group).filter(Group.id == group_id, Group.user_id == tenant_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Groupe non trouvé")
        
    old_data = {"name": group.name, "level": group.level, "capacity": group.capacity}

    if data.name is not None:
        group.name = data.name.strip()
    if data.level is not None:
        group.level = data.level
    if data.subject is not None:
        group.subject = data.subject
    if data.capacity is not None:
        group.capacity = data.capacity
    if data.schedule is not None:
        group.schedule = data.schedule
    if data.day_of_week is not None:
        group.day_of_week = data.day_of_week
    if data.start_time is not None:
        group.start_time = data.start_time
    if data.end_time is not None:
        group.end_time = data.end_time
    if data.location is not None:
        group.location = data.location
    if data.color is not None:
        group.color = data.color
        
    db.commit()
    db.refresh(group)

    if data.day_of_week is not None and data.start_time and data.end_time and data.start_time < data.end_time:
        existing_rules = db.query(RecurringSchedule).filter(
            RecurringSchedule.group_id == group.id,
            RecurringSchedule.is_active == True
        ).order_by(RecurringSchedule.id.asc()).all()
        if existing_rules:
            primary_rule = existing_rules[0]
            primary_rule.day_of_week = data.day_of_week
            primary_rule.start_time = data.start_time
            primary_rule.end_time = data.end_time
            if data.location is not None:
                primary_rule.location = data.location
            db.commit()
        else:
            today = datetime.date.today()
            curr_mon = today - datetime.timedelta(days=today.weekday())
            db.add(RecurringSchedule(
                user_id=tenant_id,
                group_id=group.id,
                day_of_week=data.day_of_week,
                start_time=data.start_time,
                end_time=data.end_time,
                location=group.location or "Salle 1",
                start_date=curr_mon + datetime.timedelta(days=data.day_of_week),
                is_active=True
            ))
            db.commit()
        sync_group_schedule_summary(group.id, db)
        db.refresh(group)

    log_audit(
        db=db,
        user=admin_user,
        action="GROUP_UPDATED",
        entity_type="group",
        entity_id=group.id,
        old_value=old_data,
        new_value={"name": group.name, "level": group.level, "capacity": group.capacity}
    )

    return build_group_out(group, db)

@router.delete("/{group_id}")
def delete_group(
    group_id: int,
    admin_user: User = Depends(require_admin),
    db: Session = Depends(get_db)
):
    tenant_id = get_tenant_admin_id(admin_user)
    group = db.query(Group).filter(Group.id == group_id, Group.user_id == tenant_id).first()
    if not group:
        raise HTTPException(status_code=404, detail="Groupe non trouvé")
        
    group_name = group.name
    # Unassign students from this group
    db.query(Student).filter(Student.group_id == group.id).update({"group_id": None})
    db.delete(group)
    db.commit()

    log_audit(
        db=db,
        user=admin_user,
        action="GROUP_DELETED",
        entity_type="group",
        entity_id=group_id,
        old_value={"name": group_name}
    )

    return {"success": True, "message": "Groupe supprimé avec succès"}


