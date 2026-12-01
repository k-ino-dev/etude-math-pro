import datetime
from sqlalchemy import (
    Column, Integer, String, Float, Boolean, Date, DateTime, ForeignKey, Text
)
from sqlalchemy.orm import relationship
from .database import Base

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String(100), nullable=False)
    email = Column(String(100), unique=True, index=True, nullable=False)
    password_hash = Column(String(255), nullable=False)
    phone = Column(String(30), nullable=True)
    avatar = Column(Text, nullable=True) # Avatar url, preset key or base64 data URI
    currency = Column(String(10), default="DT")
    school_year = Column(String(20), default="2025-2026")
    role = Column(String(20), default="ADMIN", nullable=False) # "ADMIN", "STAFF"
    admin_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=True) # Parent admin account if STAFF
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    groups = relationship("Group", back_populates="user", cascade="all, delete-orphan")
    students = relationship("Student", back_populates="user", cascade="all, delete-orphan")
    sessions = relationship("Session", back_populates="user", cascade="all, delete-orphan")
    recurring_schedules = relationship("RecurringSchedule", back_populates="user", cascade="all, delete-orphan")
    monthly_reports = relationship("MonthlyReport", back_populates="user", cascade="all, delete-orphan")
    notification_settings = relationship("NotificationSetting", back_populates="user", cascade="all, delete-orphan", uselist=False)
    notification_logs = relationship("NotificationLog", back_populates="user", cascade="all, delete-orphan")

class Group(Base):
    __tablename__ = "groups"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True, default=1)
    name = Column(String(100), nullable=False)  # ex: "Bac Math A"
    level = Column(String(50), nullable=False, default="Bac")  # Strict levels: "1ère", "2ème", "3ème", "Bac"
    subject = Column(String(50), default="Mathématiques")
    capacity = Column(Integer, default=15)
    schedule = Column(String(100), nullable=True)  # ex: "Samedi 10:00 - 12:00"
    day_of_week = Column(Integer, nullable=True)   # 0: Lundi, 5: Samedi, 6: Dimanche
    start_time = Column(String(10), nullable=True) # "10:00"
    end_time = Column(String(10), nullable=True)   # "12:00"
    location = Column(String(100), default="Salle 1")
    color = Column(String(20), default="#4f46e5")
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    user = relationship("User", back_populates="groups")
    students = relationship("Student", back_populates="group")
    sessions = relationship("Session", back_populates="group", cascade="all, delete-orphan")
    recurring_schedules = relationship("RecurringSchedule", back_populates="group", cascade="all, delete-orphan")

class Student(Base):
    __tablename__ = "students"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True, default=1)
    student_code = Column(String(50), index=True, nullable=False) # "2026-001"
    first_name = Column(String(50), nullable=False)
    last_name = Column(String(50), nullable=False)
    level = Column(String(50), nullable=False, default="Bac")  # Strict levels: "1ère", "2ème", "3ème", "Bac"
    student_phone = Column(String(30), nullable=True)
    father_phone = Column(String(30), nullable=True)
    mother_phone = Column(String(30), nullable=True)
    monthly_price = Column(Float, default=80.0)
    group_id = Column(Integer, ForeignKey("groups.id", ondelete="SET NULL"), nullable=True)
    registration_date = Column(Date, default=datetime.date.today)
    notes = Column(Text, nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    user = relationship("User", back_populates="students")
    group = relationship("Group", back_populates="students")
    attendance = relationship("Attendance", back_populates="student", cascade="all, delete-orphan")
    payments = relationship("Payment", back_populates="student", cascade="all, delete-orphan")
    observations = relationship("StudentNote", back_populates="student", cascade="all, delete-orphan")

class RecurringSchedule(Base):
    __tablename__ = "recurring_schedules"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True, default=1)
    group_id = Column(Integer, ForeignKey("groups.id", ondelete="CASCADE"), nullable=False, index=True)
    day_of_week = Column(Integer, nullable=False) # 0: Lundi .. 6: Dimanche
    start_time = Column(String(10), nullable=False) # "08:00"
    end_time = Column(String(10), nullable=False)   # "10:00"
    location = Column(String(100), default="Salle 1")
    topic = Column(String(200), nullable=True)
    start_date = Column(Date, nullable=False, default=datetime.date.today)
    end_date = Column(Date, nullable=True)
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    user = relationship("User", back_populates="recurring_schedules")
    group = relationship("Group", back_populates="recurring_schedules")
    sessions = relationship("Session", back_populates="recurring_schedule")

class Session(Base):
    __tablename__ = "sessions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True, default=1)
    group_id = Column(Integer, ForeignKey("groups.id", ondelete="CASCADE"), nullable=False)
    recurring_id = Column(Integer, ForeignKey("recurring_schedules.id", ondelete="SET NULL"), nullable=True, index=True)
    original_date = Column(Date, nullable=True, index=True)
    is_exception = Column(Boolean, default=False)
    date = Column(Date, nullable=False)
    start_time = Column(String(10), nullable=False) # "17:00"
    end_time = Column(String(10), nullable=False)   # "18:30"
    topic = Column(String(200), nullable=True)      # "Fonctions exponentielles & Logarithmes"
    location = Column(String(100), default="Salle 1")
    notes = Column(Text, nullable=True)
    status = Column(String(20), default="scheduled") # "scheduled", "completed", "cancelled"
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    user = relationship("User", back_populates="sessions")
    group = relationship("Group", back_populates="sessions")
    recurring_schedule = relationship("RecurringSchedule", back_populates="sessions")
    attendance_records = relationship("Attendance", back_populates="session", cascade="all, delete-orphan")

class Attendance(Base):
    __tablename__ = "attendance"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False)
    session_id = Column(Integer, ForeignKey("sessions.id", ondelete="CASCADE"), nullable=False)
    status = Column(String(20), default="present") # "present", "absent", "late"
    notes = Column(String(200), nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    student = relationship("Student", back_populates="attendance")
    session = relationship("Session", back_populates="attendance_records")

class Payment(Base):
    __tablename__ = "payments"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False)
    month = Column(String(30), nullable=False) # "Septembre 2025", "Octobre 2025", etc.
    amount = Column(Float, nullable=False)
    payment_date = Column(Date, default=datetime.date.today)
    payment_method = Column(String(30), default="Espèces") # "Espèces", "Virement bancaire"
    status = Column(String(20), default="paid") # "paid", "partial", "unpaid"
    receipt_number = Column(String(50), nullable=True)
    notes = Column(String(200), nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    student = relationship("Student", back_populates="payments")

class StudentNote(Base):
    __tablename__ = "student_notes"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False)
    content = Column(Text, nullable=False)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    student = relationship("Student", back_populates="observations")

class MonthlyReport(Base):
    __tablename__ = "monthly_reports"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True, default=1)
    month_key = Column(String(20), index=True, nullable=False) # "2026-08"
    month_name = Column(String(50), nullable=False) # "Août 2026"
    year = Column(Integer, nullable=False)
    month_num = Column(Integer, nullable=False)
    total_students = Column(Integer, default=0)
    paid_count = Column(Integer, default=0)
    unpaid_count = Column(Integer, default=0)
    total_collected = Column(Float, default=0.0)
    total_remaining = Column(Float, default=0.0)
    total_expected = Column(Float, default=0.0)
    pdf_filename = Column(String(100), nullable=True)
    generated_at = Column(DateTime, default=datetime.datetime.utcnow)

    user = relationship("User", back_populates="monthly_reports")

class NotificationSetting(Base):
    __tablename__ = "notification_settings"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True, default=1)
    whatsapp_phone = Column(String(30), default="+216 98 123 456")
    daily_schedule_time = Column(String(10), default="20:00")
    timezone = Column(String(50), default="Africa/Tunis")
    provider = Column(String(30), default="simulation") # "simulation", "ultramsg", "webhook"
    ultramsg_instance_id = Column(String(100), nullable=True)
    ultramsg_token = Column(String(100), nullable=True)
    webhook_url = Column(String(255), nullable=True)
    is_enabled = Column(Boolean, default=True)
    last_daily_sent_date = Column(Date, nullable=True)
    updated_at = Column(DateTime, default=datetime.datetime.utcnow, onupdate=datetime.datetime.utcnow)

    user = relationship("User", back_populates="notification_settings")

class NotificationLog(Base):
    __tablename__ = "notification_logs"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True, default=1)
    type = Column(String(50), nullable=False) # "daily_schedule", "test", "manual"
    recipient = Column(String(50), nullable=False)
    message = Column(Text, nullable=False)
    status = Column(String(30), default="sent") # "sent", "simulated", "failed"
    idempotency_key = Column(String(150), index=True, nullable=True)
    error_message = Column(Text, nullable=True)
    provider_response = Column(Text, nullable=True)
    sent_at = Column(DateTime, default=datetime.datetime.utcnow)

    user = relationship("User", back_populates="notification_logs")

class Expense(Base):
    __tablename__ = "expenses"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True, default=1)
    title = Column(String(200), nullable=False)
    amount = Column(Float, nullable=False)
    date = Column(Date, default=datetime.date.today, nullable=False)
    category = Column(String(50), default="Autre") # "Matériel", "Loyer", "Factures", "Autre"
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    user = relationship("User")

class AuditLog(Base):
    __tablename__ = "audit_logs"

    id = Column(Integer, primary_key=True, index=True)
    admin_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True, default=1)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="SET NULL"), nullable=True)
    user_name = Column(String(100), nullable=True)
    role = Column(String(20), nullable=False, default="ADMIN")
    action = Column(String(50), nullable=False) # "STUDENT_CREATED", "PAYMENT_UPDATED", "SCHEDULE_CREATED", etc.
    entity_type = Column(String(50), nullable=False) # "student", "payment", "schedule", "expense", etc.
    entity_id = Column(String(50), nullable=True)
    old_value = Column(Text, nullable=True)
    new_value = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.datetime.utcnow)

    admin = relationship("User", foreign_keys=[admin_id])
    user = relationship("User", foreign_keys=[user_id])



