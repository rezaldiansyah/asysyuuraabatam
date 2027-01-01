from pydantic import BaseModel
from typing import Optional, List, Any, Dict
from enum import Enum
from datetime import date, datetime

class UserLogin(BaseModel):
    username: str # NIK/Email/Username
    password: str

class Token(BaseModel):
    access_token: str
    token_type: str

class TokenData(BaseModel):
    username: Optional[str] = None

class RoleBase(BaseModel):
    code: str
    name: str
    scope: str
    
class Role(RoleBase):
    id: int
    class Config:
        from_attributes = True

# --- User/Teacher Schemas ---
class UserBase(BaseModel):
    email: Optional[str] = None
    full_name: Optional[str] = None
    nik: Optional[str] = None

class TeacherCreate(BaseModel):
    full_name: str
    nik: str # NIK Kepegawaian / Yayasan
    email: Optional[str] = None
    password: Optional[str] = None # Optional, will default to birthdate or default
    unit_id: Optional[int] = None
    position: Optional[str] = "Guru"
    nuptk: Optional[str] = None
    nip: Optional[str] = None
    no_hp: Optional[str] = None
    employee_type: Optional[str] = "tetap"
    employee_id: Optional[int] = None # If linking an existing employee

class TeacherUpdate(BaseModel):
    full_name: Optional[str] = None
    nik: Optional[str] = None
    email: Optional[str] = None
    password: Optional[str] = None
    unit_id: Optional[int] = None
    position: Optional[str] = None
    nuptk: Optional[str] = None
    nip: Optional[str] = None
    no_hp: Optional[str] = None
    employee_type: Optional[str] = None
    is_active: Optional[bool] = None

class UserCreate(UserBase):
    password: str
    role_id: int
    is_active: bool = True

class UserUpdate(BaseModel):
    email: Optional[str] = None
    full_name: Optional[str] = None
    nik: Optional[str] = None
    role_id: Optional[int] = None
    is_active: Optional[bool] = None
    password: Optional[str] = None

class User(UserBase):
    id: int
    is_active: Optional[bool] = True
    role_id: Optional[int] = None
    role: Optional[Role] = None
    
    class Config:
        from_attributes = True

class Teacher(User):
    employee_id: Optional[int] = None
    nuptk: Optional[str] = None
    nip: Optional[str] = None
    position: Optional[str] = None
    employee_type: Optional[str] = None
    unit_id: Optional[int] = None
    unit_name: Optional[str] = None
    photo_url: Optional[str] = None
    no_hp: Optional[str] = None
    gender: Optional[str] = None

# --- Finance Schemas ---
# Accounting Schemas
class AccountBase(BaseModel):
    code: str
    name: str
    type: str # ASSET, REVENUE, etc
    is_active: bool = True

class AccountCreate(AccountBase):
    pass

class Account(AccountBase):
    id: int
    class Config:
        from_attributes = True

class JournalItemBase(BaseModel):
    account_id: int
    debit: int = 0
    credit: int = 0

class JournalEntryBase(BaseModel):
    date: datetime
    description: str
    reference_id: Optional[str] = None
    total_amount: int

class JournalEntry(JournalEntryBase):
    id: int
    items: List["JournalItem"] = []
    class Config:
        from_attributes = True

class JournalItem(JournalItemBase):
    id: int
    account: Optional[Account] = None
    class Config:
        from_attributes = True

# --- Scholarship Schemas ---
class ScholarshipBase(BaseModel):
    name: str
    type: str # FIXED, PERCENTAGE
    value: int
    is_active: bool = True

class ScholarshipCreate(ScholarshipBase):
    pass

class Scholarship(ScholarshipBase):
    id: int
    class Config:
        from_attributes = True


# --- CMS Schemas ---
class PostBase(BaseModel):
    title: str
    slug: str
    content: str
    image_url: Optional[str] = None
    is_published: bool = True

class PostCreate(PostBase):
    pass

class Post(PostBase):
    id: int
    author_id: int
    created_at: datetime
    # author: User (Circular import issue, can skip for now or use minimalist User)
    
    class Config:
        from_attributes = True

class PageContentBase(BaseModel):
    section_key: str
    title: Optional[str] = None
    subtitle: Optional[str] = None
    body: Optional[str] = None
    image_url: Optional[str] = None
    cta_text: Optional[str] = None
    cta_link: Optional[str] = None
    content_json: Optional[str] = None

class PageContentCreate(PageContentBase):
    pass

class PageContent(PageContentBase):
    section_key: str

    class Config:
        orm_mode = True

# --- Calendar Schemas ---

class CalendarEventBase(BaseModel):
    date: datetime
    end_date: Optional[datetime] = None
    type: "CalendarEventType" # Forward reference
    description: Optional[str] = None
    is_holiday: bool = False
    academic_year_id: Optional[int] = None

class CalendarEventCreate(CalendarEventBase):
    pass

class CalendarEventUpdate(BaseModel):
    date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    type: Optional["CalendarEventType"] = None # Forward reference
    description: Optional[str] = None
    is_holiday: Optional[bool] = None
    academic_year_id: Optional[int] = None

class CalendarEvent(CalendarEventBase):
    id: int
    end_date: Optional[datetime] = None
    created_at: Optional[datetime] = None

    class Config:
        from_attributes = True
        orm_mode = True

JournalEntry.model_rebuild()

class PaymentCategoryBase(BaseModel):
    name: str
    amount: int
    type: str # MONTHLY, ONE_TIME
    is_scholarship_eligible: bool = True
    income_account_id: Optional[int] = None # Link to Account


class PaymentCategoryCreate(PaymentCategoryBase):
    pass

class PaymentCategory(PaymentCategoryBase):
    id: int
    income_account: Optional[Account] = None

    class Config:
        from_attributes = True

class StudentBillBase(BaseModel):
    student_id: int
    category_id: int
    title: str
    amount: int
    status: str = "UNPAID"
    due_date: Optional[datetime] = None

class StudentBillCreate(StudentBillBase):
    pass

class StudentBill(StudentBillBase):
    id: int
    created_at: datetime
    
    category: Optional[PaymentCategory] = None
    student: Optional["Student"] = None
    
    class Config:
        from_attributes = True

# --- Bulk Billing Schemas ---
class BulkBillPreviewRequest(BaseModel):
    classroom_id: int
    category_id: int
    title: str
    due_date: Optional[datetime] = None

class BulkBillItem(BaseModel):
    student_id: int
    amount: int
    title: str

class BulkBillPreviewResponse(BaseModel):
    student_id: int
    student_name: str
    original_amount: int
    scholarship_name: Optional[str] = None
    discount_amount: int
    final_amount: int

class BulkBillCreateRequest(BaseModel):
    category_id: int
    items: List[BulkBillItem]
    due_date: Optional[datetime] = None

class PaymentTransactionBase(BaseModel):
    bill_id: int
    amount_paid: int
    method: str = "CASH"
    notes: Optional[str] = None

class PaymentTransactionCreate(PaymentTransactionBase):
    pass

class PaymentTransaction(PaymentTransactionBase):
    id: int
    payment_date: datetime
    
    class Config:
        from_attributes = True

# --- General Schemas ---
class UnitBase(BaseModel):
    code: str
    name: str

class UnitCreate(UnitBase):
    address: Optional[str] = None
    is_active: Optional[bool] = True

class UnitUpdate(BaseModel):
    code: Optional[str] = None
    name: Optional[str] = None
    address: Optional[str] = None
    is_active: Optional[bool] = None

class Unit(UnitBase):
    id: int
    address: Optional[str] = None
    is_active: Optional[bool] = True

    class Config:
        from_attributes = True

# Enums (Mirroring models.py)
class GenderEnum(str, Enum):
    L = "L"
    P = "P"

class StudentStatusEnum(str, Enum):
    ACTIVE = "ACTIVE"
    GRADUATED = "GRADUATED"
    MOVED = "MOVED"
    DROPPED = "DROPPED"

class CalendarEventType(str, Enum):
    HOLIDAY = "HOLIDAY"
    EXAM = "EXAM"
    EVENT = "EVENT"
    EFFECTIVE = "EFFECTIVE"
    PHBI = "PHBI"
    PHBN = "PHBN"

# --- Academic Schemas ---

# Student
class StudentBase(BaseModel):
    nis: Optional[str] = None
    nisn: Optional[str] = None
    full_name: str
    gender: GenderEnum = GenderEnum.L
    birth_place: Optional[str] = None
    birth_date: Optional[date] = None
    address: Optional[str] = None
    unit_id: int
    current_classroom_id: Optional[int] = None
    scholarship_id: Optional[int] = None
    status: Optional[StudentStatusEnum] = StudentStatusEnum.ACTIVE

class StudentCreate(StudentBase):
    pass

class StudentUpdate(StudentBase):
    full_name: Optional[str] = None
    gender: Optional[GenderEnum] = None
    unit_id: Optional[int] = None
    status: Optional[StudentStatusEnum] = None

class Student(StudentBase):
    id: int
    status: StudentStatusEnum
    scholarship: Optional[Scholarship] = None
    created_at: Optional[datetime] = None # If we had it, but we didn't add it in model.

    
    class Config:
        from_attributes = True

# Academic Year
class AcademicYearBase(BaseModel):
    name: str
    semester: str
    is_active: bool = False
    start_date: Optional[date] = None
    end_date: Optional[date] = None

class AcademicYearCreate(AcademicYearBase):
    pass

class AcademicYear(AcademicYearBase):
    id: int
    
    class Config:
        from_attributes = True

# Classroom (Rombel)
class ClassroomBase(BaseModel):
    name: str
    level: int
    unit_id: int
    academic_year_id: Optional[int] = None
    homeroom_teacher_id: Optional[int] = None

class ClassroomCreate(ClassroomBase):
    pass

class ClassroomUpdate(BaseModel):
    name: Optional[str] = None
    level: Optional[int] = None
    unit_id: Optional[int] = None
    academic_year_id: Optional[int] = None
    homeroom_teacher_id: Optional[int] = None

class ClassroomHomeroomTeacher(BaseModel):
    id: int
    full_name: str
    nik: Optional[str] = None
    email: Optional[str] = None
    nuptk: Optional[str] = None
    nip: Optional[str] = None
    photo_url: Optional[str] = None
    
    class Config:
        from_attributes = True

class Classroom(ClassroomBase):
    id: int
    unit: Optional[Unit] = None
    academic_year: Optional[AcademicYear] = None
    homeroom_teacher: Optional[ClassroomHomeroomTeacher] = None
    student_count: Optional[int] = 0
    
    class Config:
        from_attributes = True

# --- Academic: Subject Schemas ---
class SubjectBase(BaseModel):
    name: str # Matematika
    code: Optional[str] = None # MTK
    unit_id: int

class SubjectCreate(SubjectBase):
    pass

class SubjectUpdate(BaseModel):
    name: Optional[str] = None
    code: Optional[str] = None
    unit_id: Optional[int] = None

class Subject(SubjectBase):
    id: int
    unit: Optional[Unit] = None

    class Config:
        from_attributes = True

# --- Academic: Schedule Schemas ---
class ScheduleBase(BaseModel):
    academic_year_id: Optional[int] = None
    classroom_id: int
    subject_id: int
    teacher_id: int
    day: str # SENIN, SELASA...
    start_time: str # 07:30
    end_time: str # 09:00

class ScheduleCreate(ScheduleBase):
    pass

class ScheduleUpdate(BaseModel):
    academic_year_id: Optional[int] = None
    classroom_id: Optional[int] = None
    subject_id: Optional[int] = None
    teacher_id: Optional[int] = None
    day: Optional[str] = None
    start_time: Optional[str] = None
    end_time: Optional[str] = None

class Schedule(ScheduleBase):
    id: int
    classroom: Optional[Classroom] = None
    subject: Optional[Subject] = None
    teacher: Optional[Teacher] = None
    academic_year: Optional[AcademicYear] = None
    
    class Config:
        from_attributes = True

StudentBill.model_rebuild()

class ForgotPasswordRequest(BaseModel):
    email: str

class ResetPasswordRequest(BaseModel):
    token: str
    new_password: str

# --- SDM/Employee Schemas ---
class AttendanceStatusEnum(str, Enum):
    PRESENT = "PRESENT"
    LATE = "LATE"
    SICK = "SICK"
    PERMIT = "PERMIT"
    DISPENSATION = "DISPENSATION"
    LEAVE_ANNUAL = "LEAVE_ANNUAL"
    LEAVE_MATERNITY = "LEAVE_MATERNITY"
    LEAVE_MARRIAGE = "LEAVE_MARRIAGE"
    LEAVE_BEREAVEMENT = "LEAVE_BEREAVEMENT"
    LEAVE_PILGRIMAGE = "LEAVE_PILGRIMAGE"
    LEAVE_UNPAID = "LEAVE_UNPAID"
    ABSENT = "ABSENT"

class EmployeeBase(BaseModel):
    nik_kepegawaian: Optional[str] = None
    nip: Optional[str] = None
    nuptk: Optional[str] = None
    nama_lengkap: Optional[str] = None
    no_ktp: Optional[str] = None
    tempat_lahir: Optional[str] = None
    tanggal_lahir: Optional[datetime] = None
    jenis_kelamin: Optional[str] = None
    status_pernikahan: Optional[str] = None
    jumlah_anak: Optional[int] = 0
    alamat: Optional[str] = None
    no_hp: Optional[str] = None
    npwp: Optional[str] = None
    no_bpjs_tk: Optional[str] = None
    no_bpjs_kes: Optional[str] = None
    no_rekening: Optional[str] = None
    nama_bank: Optional[str] = None
    position: Optional[str] = None
    employee_type: Optional[str] = "tetap"
    unit_id: Optional[int] = None
    join_date: Optional[datetime] = None
    resign_date: Optional[datetime] = None
    is_active: Optional[bool] = True
    photo_url: Optional[str] = None

class EmployeeCreate(EmployeeBase):
    pass

class EmployeeUpdate(EmployeeBase):
    email: Optional[str] = None

class EducationHistoryBase(BaseModel):
    tingkat: str
    jurusan: Optional[str] = None
    institusi: Optional[str] = None
    tahun_lulus: Optional[int] = None

class EducationHistoryCreate(EducationHistoryBase):
    pass

class EducationHistory(EducationHistoryBase):
    id: int
    employee_id: int
    
    class Config:
        from_attributes = True

class PositionHistoryBase(BaseModel):
    jabatan: str
    status_pegawai: Optional[str] = None
    unit_id: Optional[int] = None
    tmt_mulai: datetime
    tmt_selesai: Optional[datetime] = None
    sk_number: Optional[str] = None

class PositionHistoryCreate(PositionHistoryBase):
    pass

class PositionHistory(PositionHistoryBase):
    id: int
    employee_id: int
    
    class Config:
        from_attributes = True

class Employee(EmployeeBase):
    id: int
    user_id: Optional[int] = None
    user: Optional[User] = None
    unit: Optional[Unit] = None
    education_history: List[EducationHistory] = []
    position_history: List[PositionHistory] = []
    
    class Config:
        from_attributes = True

# --- Attendance Schemas ---
class StudentAttendanceBase(BaseModel):
    student_id: int
    date: date
    status: AttendanceStatusEnum = AttendanceStatusEnum.PRESENT
    notes: Optional[str] = None

class StudentAttendanceCreate(StudentAttendanceBase):
    pass

class StudentAttendance(StudentAttendanceBase):
    id: int
    created_at: datetime
    student: Optional[Student] = None
    
    class Config:
        from_attributes = True

class EmployeeAttendanceBase(BaseModel):
    employee_id: int
    date: date
    status: AttendanceStatusEnum = AttendanceStatusEnum.PRESENT
    check_in: Optional[datetime] = None
    check_out: Optional[datetime] = None
    notes: Optional[str] = None
    check_in_lat: Optional[float] = None
    check_in_lng: Optional[float] = None
    check_in_distance: Optional[float] = None
    check_out_lat: Optional[float] = None
    check_out_lng: Optional[float] = None
    check_out_distance: Optional[float] = None
    device_info: Optional[str] = None

class EmployeeAttendanceCreate(EmployeeAttendanceBase):
    pass

class EmployeeAttendance(EmployeeAttendanceBase):
    id: int
    created_at: datetime
    employee: Optional[Employee] = None
    
    class Config:
        from_attributes = True

# Geofence & Check-in/out Schemas
class GeofenceSettingsSchema(BaseModel):
    is_enabled: bool = True
    latitude: float = 1.123456
    longitude: float = 104.012345
    radius_meters: float = 30.0
    location_name: str = "Komplek Sekolah Asy-Syuuraa Batam"
    work_start_time: str = "06:45"
    work_end_time: str = "16:00"
    late_tolerance_minutes: int = 5
    early_tolerance_minutes: Optional[int] = 0
    schedule_ra_mon_thu: Optional[str] = "14:00"
    schedule_sdit_mon_thu: Optional[str] = "15:00"
    schedule_smpit_mon_thu: Optional[str] = "15:30"
    schedule_friday: Optional[str] = "11:30"
    schedule_saturday: Optional[str] = "12:00"
    schedule_default_mon_thu: Optional[str] = "16:00"
    unit_schedules: Optional[Dict[str, Any]] = None

class EmployeeCheckInRequest(BaseModel):
    latitude: float
    longitude: float
    device_info: Optional[str] = None
    notes: Optional[str] = None
    is_duty_outside: Optional[bool] = False
    duty_reason: Optional[str] = None

class EmployeeCheckOutRequest(BaseModel):
    latitude: float
    longitude: float
    device_info: Optional[str] = None
    notes: Optional[str] = None
    is_duty_outside: Optional[bool] = False
    duty_reason: Optional[str] = None

# Bulk Attendance Schema
class BulkStudentAttendanceItem(BaseModel):
    student_id: int
    status: AttendanceStatusEnum
    notes: Optional[str] = None

class BulkStudentAttendanceCreate(BaseModel):
    date: date
    classroom_id: int
    items: List[BulkStudentAttendanceItem]

class BulkEmployeeAttendanceItem(BaseModel):
    employee_id: int
    status: AttendanceStatusEnum
    check_in: Optional[datetime] = None
    check_out: Optional[datetime] = None
    notes: Optional[str] = None

class BulkEmployeeAttendanceCreate(BaseModel):
    date: date
    items: List[BulkEmployeeAttendanceItem]

# --- Grade Schemas ---

class GradeTypeEnum(str, Enum):
    QUIZ = "QUIZ"
    MIDTERM = "MIDTERM"
    FINAL = "FINAL"
    ASSIGNMENT = "ASSIGNMENT"
    PRACTICE = "PRACTICE"

class GradeBase(BaseModel):
    student_id: int
    subject_id: int
    academic_year_id: int
    type: GradeTypeEnum = GradeTypeEnum.QUIZ
    score: int = 0
    notes: Optional[str] = None

class GradeCreate(GradeBase):
    pass

class Grade(GradeBase):
    id: int
    created_at: datetime
    student: Optional[Student] = None
    subject: Optional[Subject] = None
    
    class Config:
        from_attributes = True

class AttitudeGradeBase(BaseModel):
    student_id: int
    academic_year_id: int
    spiritual: str = "B"
    social: str = "B"
    notes: Optional[str] = None

class AttitudeGradeCreate(AttitudeGradeBase):
    pass

class AttitudeGrade(AttitudeGradeBase):
    id: int
    created_at: datetime
    student: Optional[Student] = None
    
    class Config:
        from_attributes = True

# Bulk Grade Schema
class BulkGradeItem(BaseModel):
    student_id: int
    score: int
    notes: Optional[str] = None

class BulkGradeCreate(BaseModel):
    subject_id: int
    academic_year_id: int
    type: GradeTypeEnum
    classroom_id: int  # To filter students
    items: List[BulkGradeItem]

# --- Tahfidz Schemas ---

class MemorizationTypeEnum(str, Enum):
    QURAN = "QURAN"
    MUTUN = "MUTUN"

class TahfidzProgressBase(BaseModel):
    student_id: int
    date: date
    type: MemorizationTypeEnum = MemorizationTypeEnum.QURAN
    new_memorization: str
    review: Optional[str] = None
    kitab_name: Optional[str] = None  # For MUTUN type
    score: int = 0
    notes: Optional[str] = None

class TahfidzProgressCreate(TahfidzProgressBase):
    pass

class TahfidzProgress(TahfidzProgressBase):
    id: int
    created_at: datetime
    student: Optional[Student] = None
    
    class Config:
        from_attributes = True

class TahfidzExamBase(BaseModel):
    student_id: int
    academic_year_id: int
    type: MemorizationTypeEnum = MemorizationTypeEnum.QURAN
    surah_from: Optional[str] = None
    surah_to: Optional[str] = None
    kitab_name: Optional[str] = None
    score: int = 0
    notes: Optional[str] = None
    exam_date: Optional[date] = None

class TahfidzExamCreate(TahfidzExamBase):
    pass

class TahfidzExam(TahfidzExamBase):
    id: int
    created_at: datetime
    student: Optional[Student] = None
    
    class Config:
        from_attributes = True


# --- Mutabaah Schemas ---
class DailyMutabaahBase(BaseModel):
    user_id: int
    date: datetime
    ibadah_data: dict # Will be converted to/from JSON string in database
    tilawah_pages: int = 0
    notes: Optional[str] = None

class DailyMutabaahCreate(DailyMutabaahBase):
    pass

class DailyMutabaah(DailyMutabaahBase):
    id: int
    created_at: datetime
    updated_at: datetime
    created_by: int
    user: Optional[User] = None
    
    class Config:
        from_attributes = True


class WeeklyMutabaahBase(BaseModel):
    user_id: int
    week_start_date: datetime
    pekanan_data: dict # Will be converted to/from JSON string in database

class WeeklyMutabaahCreate(WeeklyMutabaahBase):
    pass

class WeeklyMutabaah(WeeklyMutabaahBase):
    id: int
    created_at: datetime
    updated_at: datetime
    created_by: int
    user: Optional[User] = None
    
    class Config:
        from_attributes = True


class ChangePasswordRequest(BaseModel):
    old_password: str
    new_password: str


# --- Task Management ("Tugas Saya") Schemas ---
class TaskApproverLinkRead(BaseModel):
    id: int
    task_id: int
    user_id: int
    status: str
    note: Optional[str] = None
    approved_at: Optional[datetime] = None
    user: Optional[User] = None

    class Config:
        from_attributes = True


class TaskHistoryRead(BaseModel):
    id: int
    task_id: int
    from_status: Optional[str] = None
    to_status: str
    comment: Optional[str] = None
    changed_by_id: int
    created_at: datetime
    changed_by: Optional[User] = None

    class Config:
        from_attributes = True


class TaskCreate(BaseModel):
    title: str
    description: Optional[str] = None
    priority_level: int = 5
    assignee_id: Optional[int] = None
    unit_id: Optional[int] = None
    deadline: Optional[datetime] = None
    meeting_minute_id: Optional[int] = None
    meeting_action_item_id: Optional[int] = None
    approver_ids: Optional[List[int]] = []


class TaskUpdate(BaseModel):
    title: Optional[str] = None
    description: Optional[str] = None
    status: Optional[str] = None
    priority_level: Optional[int] = None
    assignee_id: Optional[int] = None
    unit_id: Optional[int] = None
    deadline: Optional[datetime] = None
    comment: Optional[str] = None


class TaskApproveRequest(BaseModel):
    approved: bool
    note: Optional[str] = None


class TaskRead(BaseModel):
    id: int
    title: str
    description: Optional[str] = None
    status: str
    priority_level: int
    creator_id: int
    assignee_id: Optional[int] = None
    unit_id: Optional[int] = None
    deadline: Optional[datetime] = None
    meeting_minute_id: Optional[int] = None
    meeting_action_item_id: Optional[int] = None
    is_active: bool
    created_at: datetime
    updated_at: datetime
    creator: Optional[User] = None
    assignee: Optional[User] = None
    approvers: List[TaskApproverLinkRead] = []
    histories: List[TaskHistoryRead] = []

    class Config:
        from_attributes = True

