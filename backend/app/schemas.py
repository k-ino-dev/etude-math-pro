from typing import List, Optional, Dict, Any
from pydantic import BaseModel, EmailStr, field_validator, ConfigDict
import datetime

def normalize_school_level(val: Optional[str]) -> Optional[str]:
    if val is None:
        return None
    raw = str(val).strip()
    if not raw:
        return "Bac — Mathématiques"
    
    v = raw.lower()
    
    # 1ère
    if v.startswith("1") or "1ère" in v or "1ere" in v or "9ème" in v or "9eme" in v or "collège" in v:
        return "1ère"
        
    # Grade determination
    grade = "Bac"
    if v.startswith("2") or "2ème" in v or "2eme" in v:
        grade = "2ème"
    elif v.startswith("3") or "3ème" in v or "3eme" in v:
        grade = "3ème"
    elif "bac" in v or "4ème" in v or "4eme" in v:
        grade = "Bac"
        
    # Section determination
    section = "Sciences"
    if "info" in v:
        section = "Informatique"
    elif "éco" in v or "eco" in v:
        section = "Économie"
    elif "math" in v:
        section = "Mathématiques"
    elif "tech" in v:
        section = "Technique"
    elif "sc" in v:
        section = "Sciences"
    else:
        if grade == "2ème":
            section = "Sciences"
        elif grade in ["3ème", "Bac"]:
            section = "Mathématiques"
            
    # Validate section for 2ème
    if grade == "2ème" and section not in ["Sciences", "Informatique", "Économie"]:
        section = "Sciences"
        
    return f"{grade} — {section}"

def normalize_payment_method(val: Optional[str]) -> str:
    if not val:
        return "Espèces"
    v = str(val).strip().lower()
    if "vir" in v or "bank" in v or "bancaire" in v or "transfer" in v:
        return "Virement bancaire"
    return "Espèces"

# --- Auth & User ---
class UserLogin(BaseModel):
    email: str
    password: str

class UserRegister(BaseModel):
    name: str
    email: str
    password: str
    phone: Optional[str] = None
    currency: Optional[str] = "DT"
    school_year: Optional[str] = "2025-2026"

class Token(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: Dict[str, Any]

class UserOut(BaseModel):
    id: int
    name: str
    email: str
    phone: Optional[str] = None
    avatar: Optional[str] = None
    currency: str = "DT"
    school_year: str = "2025-2026"
    role: str = "ADMIN"
    admin_id: Optional[int] = None
    is_active: bool = True

    model_config = ConfigDict(from_attributes=True)

class UserUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    avatar: Optional[str] = None
    currency: Optional[str] = None
    school_year: Optional[str] = None
    password: Optional[str] = None

# --- Staff Accounts ---
class StaffCreate(BaseModel):
    name: str
    email: str
    password: str
    phone: Optional[str] = None

class StaffUpdate(BaseModel):
    name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    password: Optional[str] = None
    is_active: Optional[bool] = None

class StaffOut(BaseModel):
    id: int
    name: str
    email: str
    phone: Optional[str] = None
    role: str = "STAFF"
    is_active: bool = True
    created_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)

# --- Expenses (Dépenses) ---
class ExpenseBase(BaseModel):
    title: str
    amount: float
    date: Optional[datetime.date] = None
    expense_date: Optional[datetime.date] = None
    category: Optional[str] = "Autre"
    notes: Optional[str] = None

class ExpenseCreate(ExpenseBase):
    pass

class ExpenseUpdate(BaseModel):
    title: Optional[str] = None
    amount: Optional[float] = None
    date: Optional[datetime.date] = None
    expense_date: Optional[datetime.date] = None
    category: Optional[str] = None
    notes: Optional[str] = None

class ExpenseOut(ExpenseBase):
    id: int
    created_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)

class CashflowItem(BaseModel):
    id: str
    type: str  # "income" or "expense"
    title: str
    amount: float
    date: str
    category: str
    notes: Optional[str] = None
    payment_method: Optional[str] = None
    expense_id: Optional[int] = None
    student_id: Optional[int] = None

class ExpenseSummary(BaseModel):
    total_income: Optional[float] = 0.0
    total_revenue: Optional[float] = 0.0
    total_expenses: float = 0.0
    net_balance: Optional[float] = 0.0
    net_profit: Optional[float] = 0.0
    expenses: List[ExpenseOut] = []
    cashflow: List[CashflowItem] = []

# --- Audit Logs ---
class AuditLogOut(BaseModel):
    id: int
    admin_id: int
    user_id: Optional[int] = None
    user_name: Optional[str] = None
    role: str
    action: str
    entity_type: str
    entity_id: Optional[str] = None
    old_value: Optional[str] = None
    new_value: Optional[str] = None
    created_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)


# --- Groups ---
class GroupBase(BaseModel):
    name: str
    level: str = "Bac"  # "1ère", "2ème", "3ème", "Bac"
    subject: str = "Mathématiques"
    capacity: int = 15
    schedule: Optional[str] = None
    day_of_week: Optional[int] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    location: Optional[str] = "Salle 1"
    color: Optional[str] = "#4f46e5"

    @field_validator("level", mode="before")
    @classmethod
    def validate_level(cls, v):
        return normalize_school_level(v) or "Bac"

class GroupCreate(GroupBase):
    pass

class GroupUpdate(BaseModel):
    name: Optional[str] = None
    level: Optional[str] = None
    subject: Optional[str] = None
    capacity: Optional[int] = None
    schedule: Optional[str] = None
    day_of_week: Optional[int] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    location: Optional[str] = None
    color: Optional[str] = None

    @field_validator("level", mode="before")
    @classmethod
    def validate_level(cls, v):
        return normalize_school_level(v)

class GroupOut(GroupBase):
    id: int
    created_at: datetime.datetime
    student_count: int = 0
    is_full: bool = False

    model_config = ConfigDict(from_attributes=True)

# --- Students ---
class StudentBase(BaseModel):
    first_name: str
    last_name: str
    level: str = "Bac"  # "1ère", "2ème", "3ème", "Bac"
    student_phone: Optional[str] = None
    father_phone: Optional[str] = None
    mother_phone: Optional[str] = None
    monthly_price: float = 80.0
    group_id: Optional[int] = None
    registration_date: Optional[datetime.date] = None
    notes: Optional[str] = None
    is_active: bool = True

    @field_validator("level", mode="before")
    @classmethod
    def validate_level(cls, v):
        return normalize_school_level(v) or "Bac"

class StudentCreate(StudentBase):
    student_code: Optional[str] = None # If not provided, auto-generated e.g. "2026-001"

class StudentUpdate(BaseModel):
    first_name: Optional[str] = None
    last_name: Optional[str] = None
    level: Optional[str] = None
    student_phone: Optional[str] = None
    father_phone: Optional[str] = None
    mother_phone: Optional[str] = None
    monthly_price: Optional[float] = None
    group_id: Optional[int] = None
    registration_date: Optional[datetime.date] = None
    notes: Optional[str] = None
    is_active: Optional[bool] = None

    @field_validator("level", mode="before")
    @classmethod
    def validate_level(cls, v):
        return normalize_school_level(v)

class StudentOut(StudentBase):
    id: int
    student_code: str
    group_name: Optional[str] = None
    attendance_rate: float = 100.0
    attendance_count: str = "0/0"
    current_month_payment_status: str = "unpaid" # "paid", "partial", "unpaid"
    last_payment_month: Optional[str] = None
    last_payment_date: Optional[datetime.date] = None
    last_payment_amount: Optional[float] = None
    active_month: Optional[str] = None
    total_paid: float = 0.0
    created_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)

# --- Student Notes ---
class StudentNoteCreate(BaseModel):
    content: str

class StudentNoteOut(BaseModel):
    id: int
    student_id: int
    content: str
    created_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)

# --- Attendance ---
class AttendanceRecord(BaseModel):
    student_id: int
    status: str = "present" # "present", "absent", "late"
    notes: Optional[str] = None

class AttendanceBulkCreate(BaseModel):
    session_id: int
    topic: Optional[str] = None
    notes: Optional[str] = None
    records: List[AttendanceRecord]

class AttendanceOut(BaseModel):
    id: int
    student_id: int
    student_name: Optional[str] = None
    session_id: int
    status: str
    notes: Optional[str] = None
    created_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)

# --- Sessions & Recurring Schedules ---
class SessionBase(BaseModel):
    group_id: int
    date: Optional[datetime.date] = None
    start_time: str # "17:00"
    end_time: str   # "18:30"
    topic: Optional[str] = None
    location: Optional[str] = "Salle 1"
    notes: Optional[str] = None
    status: str = "scheduled"

class SessionCreate(SessionBase):
    force: bool = False # If true, ignore conflict warnings
    is_recurring: bool = False # True for weekly recurring rule ("Chaque semaine")
    day_of_week: Optional[int] = None # 0: Lundi .. 6: Dimanche
    start_date: Optional[datetime.date] = None
    make_recurring: bool = False
    is_permanent_move: bool = False

class SessionUpdate(BaseModel):
    group_id: Optional[int] = None
    date: Optional[datetime.date] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    topic: Optional[str] = None
    location: Optional[str] = None
    notes: Optional[str] = None
    status: Optional[str] = None
    day_of_week: Optional[int] = None
    scope: str = "single" # "single" (this occurrence only / exception) or "series" (whole recurring rule)
    original_date: Optional[datetime.date] = None
    recurring_id: Optional[int] = None
    force: bool = False
    is_permanent_move: bool = False

class RecurringScheduleBase(BaseModel):
    group_id: int
    day_of_week: int # 0: Lundi .. 6: Dimanche
    start_time: str  # "08:00"
    end_time: str    # "10:00"
    location: Optional[str] = "Salle 1"
    topic: Optional[str] = None
    start_date: Optional[datetime.date] = None
    end_date: Optional[datetime.date] = None

class RecurringScheduleCreate(RecurringScheduleBase):
    force: bool = False

class RecurringScheduleUpdate(BaseModel):
    group_id: Optional[int] = None
    day_of_week: Optional[int] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None
    location: Optional[str] = None
    topic: Optional[str] = None
    start_date: Optional[datetime.date] = None
    end_date: Optional[datetime.date] = None
    is_active: Optional[bool] = None
    force: bool = False

class RecurringScheduleOut(RecurringScheduleBase):
    id: int
    group_name: str
    group_color: Optional[str] = "#4f46e5"
    level: str
    student_count: int = 0
    is_active: bool = True
    created_at: Optional[datetime.datetime] = None

    model_config = ConfigDict(from_attributes=True)

class GroupScheduleSet(BaseModel):
    group_id: int
    day_of_week: int # 0: Lundi ... 6: Dimanche
    start_time: str  # "10:00"
    end_time: str    # "12:00"
    location: Optional[str] = "Salle 1"
    topic: Optional[str] = None
    force: bool = False

class SessionOut(SessionBase):
    id: Optional[int] = None
    recurring_id: Optional[int] = None
    original_date: Optional[datetime.date] = None
    group_name: str
    group_color: Optional[str] = "#4f46e5"
    level: str
    student_count: int = 0
    attended_count: int = 0
    is_completed: bool = False
    has_conflict: bool = False
    conflict_details: Optional[str] = None
    is_recurring: bool = False
    is_exception: bool = False
    is_virtual: bool = False
    created_at: Optional[datetime.datetime] = None

    model_config = ConfigDict(from_attributes=True)

# --- Payments ---
class PaymentBase(BaseModel):
    student_id: int
    month: str # "Septembre 2025"
    amount: float
    payment_date: Optional[datetime.date] = None
    payment_method: str = "Espèces" # "Espèces", "Virement bancaire"
    status: str = "paid" # "paid", "partial", "unpaid"
    notes: Optional[str] = None

    @field_validator("payment_method", mode="before")
    @classmethod
    def validate_method(cls, v):
        return normalize_payment_method(v)

class PaymentCreate(PaymentBase):
    receipt_number: Optional[str] = None

class PaymentUpdate(BaseModel):
    amount: Optional[float] = None
    payment_date: Optional[datetime.date] = None
    payment_method: Optional[str] = None
    status: Optional[str] = None
    notes: Optional[str] = None

    @field_validator("payment_method", mode="before")
    @classmethod
    def validate_method(cls, v):
        return normalize_payment_method(v)

class PaymentOut(PaymentBase):
    id: int
    student_name: str
    student_code: str
    receipt_number: Optional[str] = None
    monthly_price: float = 80.0
    remaining_due: float = 0.0
    created_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)

# --- Detailed Profiles ---
class StudentDetailOut(StudentOut):
    attendance_history: List[Dict[str, Any]] = []
    payment_history: List[PaymentOut] = []
    observations: List[StudentNoteOut] = []
    group_info: Optional[GroupOut] = None

# --- Dashboard & Stats ---
class DashboardStats(BaseModel):
    total_students: int
    total_groups: int
    students_present_today: int
    sessions_today: int
    pending_payments_count: int
    total_collected_this_month: float
    total_expected_this_month: float
    next_session: Optional[SessionOut] = None
    today_sessions: List[SessionOut] = []
    recent_alerts: List[Dict[str, Any]] = []

# --- Monthly Reports ---
class MonthlyReportOut(BaseModel):
    id: int
    month_key: str
    month_name: str
    year: int
    month_num: int
    total_students: int
    paid_count: int
    unpaid_count: int
    total_collected: float
    total_remaining: float
    total_expected: float
    pdf_filename: Optional[str] = None
    generated_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)

# --- Notification & WhatsApp Schemas ---
class NotificationSettingOut(BaseModel):
    id: int
    whatsapp_phone: str
    daily_schedule_time: str
    timezone: str
    provider: str
    ultramsg_instance_id: Optional[str] = None
    ultramsg_token: Optional[str] = None
    webhook_url: Optional[str] = None
    is_enabled: bool
    last_daily_sent_date: Optional[datetime.date] = None

    model_config = ConfigDict(from_attributes=True)

class NotificationSettingUpdate(BaseModel):
    whatsapp_phone: Optional[str] = None
    daily_schedule_time: Optional[str] = None
    timezone: Optional[str] = None
    provider: Optional[str] = None
    ultramsg_instance_id: Optional[str] = None
    ultramsg_token: Optional[str] = None
    webhook_url: Optional[str] = None
    is_enabled: Optional[bool] = None

class NotificationLogOut(BaseModel):
    id: int
    type: str
    recipient: str
    message: str
    status: str
    idempotency_key: Optional[str] = None
    error_message: Optional[str] = None
    provider_response: Optional[str] = None
    sent_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)

class WhatsAppTestRequest(BaseModel):
    phone: Optional[str] = None
    message: Optional[str] = None

class WhatsAppSendScheduleRequest(BaseModel):
    target_date: Optional[str] = None # ISO format YYYY-MM-DD
    force: bool = False



