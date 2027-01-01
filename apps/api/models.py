from sqlalchemy import Boolean, Column, Integer, String, ForeignKey, DateTime, Enum, Text, Float, desc
from sqlalchemy.orm import relationship
from datetime import datetime
import enum
from database import Base

# Enums
class RoleScope(str, enum.Enum):
    SISTEM = "sistem"
    YAYASAN = "yayasan"
    UNIT = "unit"
    PORTAL = "portal"

class UnitCode(str, enum.Enum):
    YYS = "YYS"
    RA = "RA"
    SDIT = "SDIT"
    SMPIT = "SMPIT"

class ScholarshipType(str, enum.Enum):
    FIXED = "FIXED" # Potongan Nominal (e.g. Rp 500.000)
    PERCENTAGE = "PERCENTAGE" # Potongan Persen (e.g. 50%)

class CalendarEventType(str, enum.Enum):
    HOLIDAY = "HOLIDAY"       # Libur Nasional / Cuti Bersama
    EXAM = "EXAM"             # Ujian (UTS/UAS)
    EVENT = "EVENT"           # Kegiatan Sekolah (Classmeeting, Lomba)
    EFFECTIVE = "EFFECTIVE"   # Hari Efektif Belajar (Default)
    PHBI = "PHBI"             # Peringatan Hari Besar Islam
    PHBN = "PHBN"             # Peringatan Hari Besar Nasional


# Models
class Unit(Base):
    __tablename__ = "units"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String, unique=True, index=True)  # YYS, RA, SDIT, SMPIT
    name = Column(String)
    address = Column(String, nullable=True)
    is_active = Column(Boolean, default=True)
    
    # Relationships
    user_assignments = relationship("UserUnit", back_populates="unit")

class Role(Base):
    __tablename__ = "roles"

    id = Column(Integer, primary_key=True, index=True)
    code = Column(String, unique=True, index=True) # superadmin, guru, etc
    name = Column(String)
    scope = Column(String) # Stored as string to keep it simple, validated by Pydantic
    priority = Column(Integer, default=99)
    permissions = Column(String, nullable=True) # JSON array of allowed menu keys e.g. ["akademik","tahfidz"]
    
    # Relationships
    users = relationship("User", back_populates="role")

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    nik = Column(String, unique=True, index=True, nullable=True) # Important for Legacy migration
    email = Column(String, unique=True, index=True)
    password_hash = Column(String)
    full_name = Column(String)
    is_active = Column(Boolean, default=True)
    last_login = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    must_change_password = Column(Boolean, default=False)
    
    role_id = Column(Integer, ForeignKey("roles.id"))
    
    # Relationships
    role = relationship("Role", back_populates="users")
    unit_assignments = relationship("UserUnit", back_populates="user")
    employee = relationship("Employee", back_populates="user", uselist=False)

class UserUnit(Base):
    __tablename__ = "user_units"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    unit_id = Column(Integer, ForeignKey("units.id"))
    is_primary = Column(Boolean, default=False)
    
    # Relationships
    # Relationships
    unit = relationship("Unit", back_populates="user_assignments")
    user = relationship("User", back_populates="unit_assignments")

class AcademicYear(Base):
    __tablename__ = "academic_years"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)  # e.g., "2025/2026"
    semester = Column(String) # "Ganjil" or "Genap"
    is_active = Column(Boolean, default=False)
    start_date = Column(DateTime, nullable=True)
    end_date = Column(DateTime, nullable=True)
    
    # Relationships
    classrooms = relationship("Classroom", back_populates="academic_year")

class Classroom(Base):
    __tablename__ = "classrooms"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String) # e.g., "1 Abu Bakar"
    level = Column(Integer) # 1, 2, 3...
    unit_id = Column(Integer, ForeignKey("units.id"))
    academic_year_id = Column(Integer, ForeignKey("academic_years.id"))
    homeroom_teacher_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    
    # Relationships
    unit = relationship("Unit")
    academic_year = relationship("AcademicYear", back_populates="classrooms")
    homeroom_teacher = relationship("User")
    students = relationship("Student", back_populates="classroom")

class Student(Base):
    __tablename__ = "students"

    id = Column(Integer, primary_key=True, index=True)
    nis = Column(String, unique=True, index=True, nullable=True) # Nomor Induk Sekolah
    nisn = Column(String, unique=True, index=True, nullable=True) # Nasional
    full_name = Column(String)
    gender = Column(Enum("L", "P", name="gender_enum"), default="L")
    birth_place = Column(String, nullable=True)
    birth_date = Column(DateTime, nullable=True)
    address = Column(String, nullable=True)
    
    # Status
    status = Column(Enum("ACTIVE", "GRADUATED", "MOVED", "DROPPED", name="student_status_enum"), default="ACTIVE")
    
    # Current placement
    current_classroom_id = Column(Integer, ForeignKey("classrooms.id"), nullable=True)
    unit_id = Column(Integer, ForeignKey("units.id")) # To know which unit they belong to inherently
    scholarship_id = Column(Integer, ForeignKey("scholarships.id"), nullable=True)
    
    # Relationships
    classroom = relationship("Classroom", back_populates="students")
    unit = relationship("Unit")
    scholarship = relationship("Scholarship")
    enrollments = relationship("StudentEnrollment", back_populates="student", cascade="all, delete-orphan")


class StudentEnrollment(Base):
    __tablename__ = "student_enrollments"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id", ondelete="CASCADE"), nullable=False, index=True)
    classroom_id = Column(Integer, ForeignKey("classrooms.id", ondelete="SET NULL"), nullable=True, index=True)
    academic_year_id = Column(Integer, ForeignKey("academic_years.id", ondelete="CASCADE"), nullable=False, index=True)
    status = Column(String, default="ACTIVE")  # ACTIVE, PROMOTED, RETAINED, GRADUATED, MOVED
    notes = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    student = relationship("Student", back_populates="enrollments")
    classroom = relationship("Classroom")
    academic_year = relationship("AcademicYear")

class Subject(Base):
    __tablename__ = "subjects"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String) # Matematika, IPA
    code = Column(String, nullable=True) # MTK, IPA
    unit_id = Column(Integer, ForeignKey("units.id"))
    
    # Relationships
    unit = relationship("Unit")

class Schedule(Base):
    __tablename__ = "schedules"

    id = Column(Integer, primary_key=True, index=True)
    academic_year_id = Column(Integer, ForeignKey("academic_years.id"))
    classroom_id = Column(Integer, ForeignKey("classrooms.id"))
    subject_id = Column(Integer, ForeignKey("subjects.id"))
    teacher_id = Column(Integer, ForeignKey("users.id"))
    
    day = Column(Enum("SENIN", "SELASA", "RABU", "KAMIS", "JUMAT", "SABTU", name="day_enum"))
    start_time = Column(String) # "07:30"
    end_time = Column(String) # "09:00"
    
    # Relationships
    academic_year = relationship("AcademicYear")
    classroom = relationship("Classroom")
    subject = relationship("Subject")
    teacher = relationship("User")

# --- Finance Models ---

class Scholarship(Base):
    __tablename__ = "scholarships"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String) # "Beasiswa Yatim", "Anak Guru"
    type = Column(Enum(ScholarshipType), default=ScholarshipType.PERCENTAGE)
    value = Column(Integer) # 50 (for 50%) or 500000 (for Rp 500k)
    is_active = Column(Boolean, default=True)
    
    students = relationship("Student", back_populates="scholarship")

class PaymentCategory(Base):
    __tablename__ = "payment_categories"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String) # SPP, Uang Gedung, Seragam
    amount = Column(Integer, default=0) # Default nominal
    type = Column(Enum("MONTHLY", "ONE_TIME", name="payment_type_enum"), default="MONTHLY")
    is_scholarship_eligible = Column(Boolean, default=True) # Whether scholarship applies to this category

    
    # Accounting Link
    income_account_id = Column(Integer, ForeignKey("accounts.id"), nullable=True)
    
    # Relationships
    bills = relationship("StudentBill", back_populates="category")
    income_account = relationship("Account", back_populates="payment_categories")

class StudentBill(Base):
    __tablename__ = "student_bills"

    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"))
    category_id = Column(Integer, ForeignKey("payment_categories.id"))
    
    title = Column(String) # "SPP Januari 2026"
    amount = Column(Integer) # Total tagihan
    status = Column(Enum("UNPAID", "PARTIAL", "PAID", name="bill_status_enum"), default="UNPAID")
    due_date = Column(DateTime, nullable=True) # Jatuh tempo
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    student = relationship("Student")
    category = relationship("PaymentCategory", back_populates="bills")
    transactions = relationship("PaymentTransaction", back_populates="bill")

class PaymentTransaction(Base):
    __tablename__ = "payment_transactions"

    id = Column(Integer, primary_key=True, index=True)
    bill_id = Column(Integer, ForeignKey("student_bills.id"))
    
    amount_paid = Column(Integer)
    payment_date = Column(DateTime, default=datetime.utcnow)
    method = Column(String, default="CASH") # CASH, TRANSFER
    notes = Column(String, nullable=True)
    
    bill = relationship("StudentBill", back_populates="transactions")

# --- Accounting Models ---

class Account(Base):
    __tablename__ = "accounts"
    
    id = Column(Integer, primary_key=True, index=True)
    code = Column(String, unique=True, index=True) # 1-1000
    name = Column(String) # Kas di Tangan
    type = Column(Enum("ASSET", "LIABILITY", "EQUITY", "REVENUE", "EXPENSE", name="account_type_enum"))
    is_active = Column(Boolean, default=True)
    
    # Relationships
    payment_categories = relationship("PaymentCategory", back_populates="income_account")
    journal_items = relationship("JournalItem", back_populates="account")

class JournalEntry(Base):
    __tablename__ = "journal_entries"
    
    id = Column(Integer, primary_key=True, index=True)
    date = Column(DateTime, default=datetime.utcnow)
    description = Column(String)
    reference_id = Column(String, nullable=True) # PaymentTransaction ID or similar
    total_amount = Column(Integer)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    items = relationship("JournalItem", back_populates="journal")

class JournalItem(Base):
    __tablename__ = "journal_items"
    
    id = Column(Integer, primary_key=True, index=True)
    journal_id = Column(Integer, ForeignKey("journal_entries.id"))
    account_id = Column(Integer, ForeignKey("accounts.id"))
    
    debit = Column(Integer, default=0)
    credit = Column(Integer, default=0)
    
    # Relationships
    journal = relationship("JournalEntry", back_populates="items")
    account = relationship("Account", back_populates="journal_items")

# --- CMS Models ---

class Post(Base):
    __tablename__ = "posts"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String)
    slug = Column(String, unique=True, index=True)
    content = Column(String) # Text/HTML
    image_url = Column(String, nullable=True)
    is_published = Column(Boolean, default=True)
    author_id = Column(Integer, ForeignKey("users.id"))
    created_at = Column(DateTime, default=datetime.utcnow)
    
    author = relationship("User")

class PageContent(Base):
    __tablename__ = "page_contents"
    
    section_key = Column(String, primary_key=True, index=True) # e.g. "home_hero"
    title = Column(String, nullable=True)
    subtitle = Column(String, nullable=True)
    body = Column(String, nullable=True)
    image_url = Column(String, nullable=True)
    cta_text = Column(String, nullable=True)
    cta_link = Column(String, nullable=True)
    content_json = Column(String, nullable=True) # JSON String for arrays (Features, Testimonials)


# Update PaymentCategory to link to Account
# Note: Since PaymentCategory is already defined above, we normally would put Account above it or use string reference.
# But PaymentCategory is already defined in previous edits. I need to UPDATE PaymentCategory definition.
# Since I cannot easily "move" code with replace_file_content, I will rely on Python's behavior or re-define if needed.
# However, `PaymentCategory` was defined in lines 156-165. I should probably edit THAT block instead of appending.
# Wait, I can't look back at the file content in this turn easily without another tool call if I wasn't careful.
# But I know I just added it.
# Let's Modify the PaymentCategory definition first, then add the others.
# Actually, I will just ADD the new models at the end, and then modify PaymentCategory separately or use string forward ref.
# String forward ref `income_account = relationship("Account")` works even if Account is defined later.
# But I need to add the Column `income_account_id`.

# --- SDM/Employee Models ---

class AttendanceStatus(str, enum.Enum):
    PRESENT = "PRESENT"                   # Hadir
    LATE = "LATE"                         # Terlambat
    SICK = "SICK"                         # Sakit
    PERMIT = "PERMIT"                     # Izin Biasa
    DISPENSATION = "DISPENSATION"         # Dispensasi / Tugas Luar
    LEAVE_ANNUAL = "LEAVE_ANNUAL"         # Cuti Tahunan
    LEAVE_MATERNITY = "LEAVE_MATERNITY"   # Cuti Melahirkan
    LEAVE_MARRIAGE = "LEAVE_MARRIAGE"     # Cuti Menikah
    LEAVE_BEREAVEMENT = "LEAVE_BEREAVEMENT" # Cuti Berkabung (Kedukaan)
    LEAVE_PILGRIMAGE = "LEAVE_PILGRIMAGE" # Cuti Ibadah (Haji / Umroh)
    LEAVE_UNPAID = "LEAVE_UNPAID"         # Cuti di Luar Tanggungan
    ABSENT = "ABSENT"                     # Alpa

class Employee(Base):
    __tablename__ = "employees"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), unique=True)
    
    # --- Identitas Kepegawaian ---
    nik_kepegawaian = Column(String, unique=True, index=True, nullable=True)  # NIK Yayasan (sama dgn users.nik)
    nip = Column(String, unique=True, index=True, nullable=True)              # Nomor Induk Pegawai
    nuptk = Column(String, unique=True, index=True, nullable=True)            # NUPTK (guru)
    
    # --- Data Pribadi ---
    nama_lengkap = Column(String)
    no_ktp = Column(String, nullable=True)          # NIK KTP Negara (16 digit)
    tempat_lahir = Column(String, nullable=True)
    tanggal_lahir = Column(DateTime, nullable=True)
    jenis_kelamin = Column(String, nullable=True)    # LK / PR
    status_pernikahan = Column(String, nullable=True) # Kawin / Blm Kawin
    jumlah_anak = Column(Integer, default=0)
    alamat = Column(String, nullable=True)
    no_hp = Column(String, nullable=True)            # String, bukan Integer (0 di depan)
    
    # --- Administrasi ---
    npwp = Column(String, nullable=True)
    no_bpjs_tk = Column(String, nullable=True)       # BPJS Ketenagakerjaan
    no_bpjs_kes = Column(String, nullable=True)      # BPJS Kesehatan
    no_rekening = Column(String, nullable=True)
    nama_bank = Column(String, nullable=True)
    
    # --- Status & Penempatan ---
    position = Column(String, nullable=True)          # Jabatan saat ini (denormalized, dari riwayat)
    employee_type = Column(String, default="tetap")   # tetap / kontrak / honorer
    unit_id = Column(Integer, ForeignKey("units.id"), nullable=True)
    join_date = Column(DateTime, nullable=True)       # TMT pertama kali masuk
    resign_date = Column(DateTime, nullable=True)
    is_active = Column(Boolean, default=True)
    
    # Foto
    photo_url = Column(String, nullable=True)
    
    # Relationships
    user = relationship("User", back_populates="employee")
    unit = relationship("Unit")
    education_history = relationship("EducationHistory", back_populates="employee", cascade="all, delete-orphan")
    position_history = relationship("PositionHistory", back_populates="employee", cascade="all, delete-orphan")
    attendances = relationship("EmployeeAttendance", back_populates="employee")

class EducationHistory(Base):
    __tablename__ = "education_history"
    
    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"))
    tingkat = Column(String)           # SMA, D2, D3, S1, S2, S3
    jurusan = Column(String, nullable=True)
    institusi = Column(String, nullable=True)   # Nama universitas/sekolah
    tahun_lulus = Column(Integer, nullable=True)
    
    employee = relationship("Employee", back_populates="education_history")

class PositionHistory(Base):
    __tablename__ = "position_history"
    
    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"))
    jabatan = Column(String)                     # Nama jabatan
    status_pegawai = Column(String, nullable=True) # Tetap, Kontrak, Honorer
    unit_id = Column(Integer, ForeignKey("units.id"), nullable=True)
    tmt_mulai = Column(DateTime)                 # Tanggal Mulai Tugas
    tmt_selesai = Column(DateTime, nullable=True) # Null = masih menjabat
    sk_number = Column(String, nullable=True)     # Nomor SK (opsional)
    
    employee = relationship("Employee", back_populates="position_history")
    unit = relationship("Unit")

class StudentAttendance(Base):
    __tablename__ = "student_attendances"
    
    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"))
    date = Column(DateTime, index=True)
    status = Column(Enum(AttendanceStatus), default=AttendanceStatus.PRESENT)
    notes = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    student = relationship("Student")

class EmployeeAttendance(Base):
    __tablename__ = "employee_attendances"
    
    id = Column(Integer, primary_key=True, index=True)
    employee_id = Column(Integer, ForeignKey("employees.id"))
    date = Column(DateTime, index=True)
    status = Column(Enum(AttendanceStatus), default=AttendanceStatus.PRESENT)
    check_in = Column(DateTime, nullable=True)
    check_out = Column(DateTime, nullable=True)
    notes = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Geolocation & Device Tracking
    check_in_lat = Column(Float, nullable=True)
    check_in_lng = Column(Float, nullable=True)
    check_in_distance = Column(Float, nullable=True) # distance from school center in meters
    check_out_lat = Column(Float, nullable=True)
    check_out_lng = Column(Float, nullable=True)
    check_out_distance = Column(Float, nullable=True) # distance from school center in meters
    device_info = Column(String, nullable=True)
    
    # Relationships
    employee = relationship("Employee", back_populates="attendances")

# --- Academic Grade Models ---

class GradeType(str, enum.Enum):
    QUIZ = "QUIZ"           # Ulangan Harian
    MIDTERM = "MIDTERM"     # UTS
    FINAL = "FINAL"         # UAS
    ASSIGNMENT = "ASSIGNMENT"  # Tugas
    PRACTICE = "PRACTICE"   # Praktik

class Grade(Base):
    __tablename__ = "grades"
    
    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"))
    subject_id = Column(Integer, ForeignKey("subjects.id"))
    academic_year_id = Column(Integer, ForeignKey("academic_years.id"))
    
    type = Column(Enum(GradeType), default=GradeType.QUIZ)
    score = Column(Integer, default=0)  # 0-100
    notes = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    student = relationship("Student")
    subject = relationship("Subject")
    academic_year = relationship("AcademicYear")

class AttitudeGrade(Base):
    __tablename__ = "attitude_grades"
    
    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"))
    academic_year_id = Column(Integer, ForeignKey("academic_years.id"))
    
    spiritual = Column(String, default="B")  # A, B, C
    social = Column(String, default="B")     # A, B, C
    notes = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    student = relationship("Student")
    academic_year = relationship("AcademicYear")

# --- Tahfidz Models ---

class MemorizationType(str, enum.Enum):
    QURAN = "QURAN"     # Al-Quran tahfidz
    MUTUN = "MUTUN"     # Kitab/Nazham (Urjuzah Mi'iyah, etc.)

class TahfidzProgress(Base):
    __tablename__ = "tahfidz_progress"
    
    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"))
    date = Column(DateTime, index=True)
    
    type = Column(Enum(MemorizationType), default=MemorizationType.QURAN)
    new_memorization = Column(String)  # Hafalan baru (surah name / bab kitab)
    review = Column(String, nullable=True)  # Murojaah
    kitab_name = Column(String, nullable=True)  # For MUTUN type: Urjuzah Mi'iyah, etc.
    score = Column(Integer, default=0)  # 0-100
    notes = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    student = relationship("Student")

class TahfidzExam(Base):
    __tablename__ = "tahfidz_exams"
    
    id = Column(Integer, primary_key=True, index=True)
    student_id = Column(Integer, ForeignKey("students.id"))
    academic_year_id = Column(Integer, ForeignKey("academic_years.id"))
    
    type = Column(Enum(MemorizationType), default=MemorizationType.QURAN)
    surah_from = Column(String, nullable=True)  # Start range
    surah_to = Column(String, nullable=True)    # End range
    kitab_name = Column(String, nullable=True)  # For MUTUN
    score = Column(Integer, default=0)
    notes = Column(String, nullable=True)
    exam_date = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    student = relationship("Student")
    academic_year = relationship("AcademicYear")


# --- Calendar Models ---

class AcademicCalendarEvent(Base):
    __tablename__ = "academic_calendar_events"
    
    id = Column(Integer, primary_key=True, index=True)
    academic_year_id = Column(Integer, ForeignKey("academic_years.id"))
    
    date = Column(DateTime, index=True)
    end_date = Column(DateTime, nullable=True)  # Optional end date for date ranges
    type = Column(Enum(CalendarEventType, native_enum=False), default=CalendarEventType.EFFECTIVE)
    description = Column(String, nullable=True) # "Libur Idul Fitri"
    is_holiday = Column(Boolean, default=False) # True = tidak wajib absen
    created_at = Column(DateTime, default=datetime.utcnow)
    
    # Relationships
    academic_year = relationship("AcademicYear")

# --- PPDB Models ---

class PPDBRegistration(Base):
    __tablename__ = "ppdb_registrations"
    
    id = Column(Integer, primary_key=True, index=True)
    registration_number = Column(String, unique=True, index=True)
    unit = Column(String, index=True) # RA, SDIT, SMPIT
    
    # Key indexed fields for easy tabular display and search
    student_name = Column(String, index=True)
    nisn = Column(String, nullable=True, index=True)
    gender = Column(String) # L/P
    phone = Column(String) # WhatsApp number
    email = Column(String, nullable=True)
    
    # Complex detailed data stored as JSON string
    student_data = Column(String) # Contains everything else about student: birth, address, etc.
    father_data = Column(String, nullable=True)
    mother_data = Column(String, nullable=True)
    guardian_data = Column(String, nullable=True)
    periodic_data = Column(String, nullable=True) # height, weight, distance, etc.
    achievements_data = Column(String, nullable=True) # Array of objects
    other_data = Column(String, nullable=True) # Survey answers, previous school info
    
    status = Column(String, default="DRAFT") # DRAFT, PENDING, REVIEWING, ACCEPTED, REJECTED
    parent_user_id = Column(Integer, ForeignKey("users.id"), nullable=True) # Linked Parent Account
    
    # Uploaded Files
    file_kk_url = Column(String, nullable=True)
    file_akta_url = Column(String, nullable=True)
    file_foto_url = Column(String, nullable=True)
    
    last_completed_step = Column(Integer, default=0)  # Track wizard progress (0-8)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    parent_user = relationship("User")

# --- Marketing / Branding Models ---

class Testimonial(Base):
    __tablename__ = "testimonials"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)             # Nama Orang Tua / Alumni
    role = Column(String)              # "Orang Tua Siswa SDIT", "Alumni 2024", etc.
    content = Column(String)           # Isi testimoni
    photo_url = Column(String, nullable=True) # Foto profil
    rating = Column(Integer, default=5) # Bintang 1-5
    is_published = Column(Boolean, default=True)
    sort_order = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

class GalleryAlbum(Base):
    __tablename__ = "gallery_albums"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String)
    description = Column(String, nullable=True)
    category = Column(String, default="kegiatan") # kegiatan, prestasi
    cover_url = Column(String, nullable=True)
    is_published = Column(Boolean, default=True)
    sort_order = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    photos = relationship("GalleryPhoto", back_populates="album", cascade="all, delete-orphan")

class GalleryPhoto(Base):
    __tablename__ = "gallery_photos"
    
    id = Column(Integer, primary_key=True, index=True)
    album_id = Column(Integer, ForeignKey("gallery_albums.id"))
    image_url = Column(String)
    caption = Column(String, nullable=True)
    sort_order = Column(Integer, default=0)
    
    album = relationship("GalleryAlbum", back_populates="photos")

class VideoGallery(Base):
    __tablename__ = "video_gallery"
    
    id = Column(Integer, primary_key=True, index=True)
    title = Column(String)
    youtube_url = Column(String)             # Full YouTube URL
    thumbnail_url = Column(String, nullable=True) # Custom thumbnail (override auto)
    description = Column(String, nullable=True)
    is_published = Column(Boolean, default=True)
    sort_order = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)

class TeacherOfMonth(Base):
    __tablename__ = "teacher_of_month"
    
    id = Column(Integer, primary_key=True, index=True)
    name = Column(String)
    title = Column(String, nullable=True)       # "Guru Tahfidz SDIT", etc.
    quote = Column(String, nullable=True)        # Motivational quote
    photo_url = Column(String, nullable=True)
    month = Column(String)                       # "2026-05" format
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)

class Document(Base):
    __tablename__ = "documents"
    
    id = Column(Integer, primary_key=True, index=True)
    document_number = Column(String, nullable=True, index=True)  # Nomor Surat / SK, misal "18/SK/Y-AS/V/2025"
    title = Column(String)
    description = Column(String, nullable=True)
    category = Column(String)        # sk_yayasan, sop, kalender_akademik, juknis, lainnya
    file_url = Column(String)
    file_name = Column(String)       # Original filename
    file_size = Column(Integer, nullable=True)  # Size in bytes
    visibility = Column(String, default="internal")  # internal, public
    uploaded_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    version = Column(String, default="1.0", nullable=True)
    replaces_id = Column(Integer, ForeignKey("documents.id"), nullable=True)
    effective_date = Column(DateTime, nullable=True)
    expired_date = Column(DateTime, nullable=True)  # Tanggal berakhir berlakunya SOP/SK/Juknis
    target_units = Column(String, default="ALL", nullable=True)  # "ALL" or JSON array e.g. ["YYS","SDIT"]
    is_confidential = Column(Boolean, default=False, nullable=True)  # True = Pimpinan & TU only
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    # New: Attachments / Supporting Formulir files
    attachments = Column(String, nullable=True) # JSON array: [{"title": "...", "file_url": "...", "file_name": "...", "file_size": 123}]
    
    # New: Employee Career SK metadata
    employee_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    employee_name = Column(String, nullable=True) # Snapshot name for quick search / unlinked staff
    sk_type = Column(String, nullable=True) # PENGANGKATAN, PROMOSI, MUTASI, PEMBERHENTIAN, PENGUNDURAN_DIRI, TUGAS_TAMBAHAN, UMUM
    position_title = Column(String, nullable=True) # Jabatan resmi (e.g. "Kepala Unit SDIT", "Wakakur")
    term_start_date = Column(DateTime, nullable=True) # Tanggal mulai menjabat
    term_end_date = Column(DateTime, nullable=True) # Tanggal selesai menjabat / diberhentikan
    # Tipe penetapan SK: 'individual' (1 pegawai) atau 'team' (kepanitiaan multi-pegawai)
    recipient_type = Column(String, default="individual", nullable=True)
    
    uploader = relationship("User", foreign_keys=[uploaded_by])
    employee = relationship("User", foreign_keys=[employee_id])
    replaces = relationship("Document", remote_side=[id], backref="revisions", foreign_keys=[replaces_id])
    team_members = relationship("DocumentTeamMember", back_populates="document", cascade="all, delete-orphan")


class DocumentTeamMember(Base):
    __tablename__ = "document_team_members"

    id = Column(Integer, primary_key=True, index=True)
    document_id = Column(Integer, ForeignKey("documents.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    employee_name = Column(String, nullable=False)
    role_in_team = Column(String, nullable=True) # e.g. "Ketua Panitia", "Sekretaris", "Bendahara", "Anggota", dll.
    unit_id = Column(Integer, ForeignKey("units.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    document = relationship("Document", back_populates="team_members")
    user = relationship("User", foreign_keys=[user_id])
    unit = relationship("Unit", foreign_keys=[unit_id])



class DocumentDuplicateResolution(Base):
    __tablename__ = "document_duplicate_resolutions"
    
    id = Column(Integer, primary_key=True, index=True)
    doc_a_id = Column(Integer, ForeignKey("documents.id", ondelete="CASCADE"), index=True)
    doc_b_id = Column(Integer, ForeignKey("documents.id", ondelete="CASCADE"), index=True)
    resolution = Column(String, default="distinct")  # "distinct", "merged"
    resolved_by = Column(Integer, ForeignKey("users.id"), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    doc_a = relationship("Document", foreign_keys=[doc_a_id])
    doc_b = relationship("Document", foreign_keys=[doc_b_id])
    resolver = relationship("User", foreign_keys=[resolved_by])



class DailyMutabaah(Base):
    __tablename__ = "daily_mutabaah"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    date = Column(DateTime, index=True) # Tanggal mutabaah (YYYY-MM-DD 00:00:00)
    
    # JSON string containing daily checklists: {"subuh": true, "tilawah": 20, ...}
    ibadah_data = Column(String) 
    tilawah_pages = Column(Integer, default=0)
    notes = Column(String, nullable=True) # Catatan refleksi diri
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_by = Column(Integer, ForeignKey("users.id")) # Siapa yang menginput (user sendiri atau TU)
    
    user = relationship("User", foreign_keys=[user_id])
    creator = relationship("User", foreign_keys=[created_by])


class WeeklyMutabaah(Base):
    __tablename__ = "weekly_mutabaah"
    
    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"))
    week_start_date = Column(DateTime, index=True) # Monday of the week
    
    # JSON string containing weekly checklists: {"halaqoh": true, "puasa": true, ...}
    pekanan_data = Column(String) 
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    created_by = Column(Integer, ForeignKey("users.id")) # Siapa yang menginput (user sendiri atau TU)
    
    user = relationship("User", foreign_keys=[user_id])
    creator = relationship("User", foreign_keys=[created_by])


class MeetingMinutes(Base):
    __tablename__ = "meeting_minutes"
    
    id = Column(Integer, primary_key=True, index=True)
    nomor_notulen = Column(String, nullable=True, index=True)  # e.g. "NOT/YYS/2026/09/001"
    title = Column(String, nullable=False, index=True)
    meeting_date = Column(DateTime, nullable=False, index=True)
    start_time = Column(String, nullable=True)  # "08:30"
    end_time = Column(String, nullable=True)    # "11:45"
    location = Column(String, nullable=True)    # "Ruang Rapat Utama Yayasan" / "Zoom Meeting"
    
    # Scope: 'unit' (spesifik 1 unit) atau 'yayasan_global' (lintas/seluruh unit)
    scope = Column(String, default="unit", nullable=False)
    unit_id = Column(Integer, ForeignKey("units.id"), nullable=True)
    
    # meeting_type: rapat_yayasan, rapat_unit, rapat_guru, rapat_koordinasi, lainnya
    meeting_type = Column(String, default="rapat_unit", nullable=False)
    
    agenda = Column(Text, nullable=True)        # JSON list string e.g. ["Pembahasan RAPBS", "Evaluasi KBM"]
    content = Column(Text, nullable=True)       # HTML / Markdown rich text notulensi
    decisions = Column(Text, nullable=True)     # JSON list string e.g. ["Disepakati penambahan jam KBM"]
    attendees = Column(Text, nullable=True)     # JSON list of user_ids e.g. [1, 2, 5]
    absent_members = Column(Text, nullable=True)# JSON list of user_ids e.g. [8, 9]
    attachment_urls = Column(Text, nullable=True) # JSON list of URLs e.g. ["https://...", "https://drive..."]
    
    notulis_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    
    # Approval fields
    # Status: 'draft', 'submitted', 'approved', 'rejected', 'archived'
    status = Column(String, default="draft", nullable=False, index=True)
    approver_id = Column(Integer, ForeignKey("users.id"), nullable=True)
    approved_at = Column(DateTime, nullable=True)
    approval_notes = Column(Text, nullable=True)  # Catatan perbaikan dari approver jika direvisi/ditolak
    
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    unit = relationship("Unit", foreign_keys=[unit_id])
    notulis = relationship("User", foreign_keys=[notulis_id])
    approver = relationship("User", foreign_keys=[approver_id])
    action_items = relationship("MeetingActionItem", back_populates="meeting", cascade="all, delete-orphan")


class MeetingActionItem(Base):
    __tablename__ = "meeting_action_items"
    
    id = Column(Integer, primary_key=True, index=True)
    meeting_id = Column(Integer, ForeignKey("meeting_minutes.id"), nullable=False, index=True)
    task_description = Column(String, nullable=False)
    pic_user_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    deadline = Column(DateTime, nullable=True)
    
    # Status: 'pending', 'in_progress', 'done'
    status = Column(String, default="pending", nullable=False, index=True)
    completion_date = Column(DateTime, nullable=True)
    notes = Column(Text, nullable=True)
    
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    meeting = relationship("MeetingMinutes", back_populates="action_items")
    pic = relationship("User", foreign_keys=[pic_user_id])


# --- Task Management Models (Kanban "Tugas Saya") ---
class Task(Base):
    __tablename__ = "tasks"

    id = Column(Integer, primary_key=True, index=True)
    title = Column(String, nullable=False, index=True)
    description = Column(Text, nullable=True)
    # Status: 'antrian', 'prioritas', 'in_progress', 'awaiting_approval', 'need_revision', 'done'
    status = Column(String, default="antrian", nullable=False, index=True)
    # Priority Level: 1 (Urgent/Tinggi), 2, 3 (Sedang), 4, 5 (Rendah/Normal)
    priority_level = Column(Integer, default=5, nullable=False, index=True)
    creator_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    assignee_id = Column(Integer, ForeignKey("users.id"), nullable=True, index=True)
    unit_id = Column(Integer, ForeignKey("units.id"), nullable=True, index=True)
    deadline = Column(DateTime, nullable=True, index=True)
    meeting_minute_id = Column(Integer, ForeignKey("meeting_minutes.id"), nullable=True, index=True)
    meeting_action_item_id = Column(Integer, ForeignKey("meeting_action_items.id"), nullable=True)
    is_active = Column(Boolean, default=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    creator = relationship("User", foreign_keys=[creator_id])
    assignee = relationship("User", foreign_keys=[assignee_id])
    unit = relationship("Unit", foreign_keys=[unit_id])
    meeting_minute = relationship("MeetingMinutes", foreign_keys=[meeting_minute_id])
    meeting_action_item = relationship("MeetingActionItem", foreign_keys=[meeting_action_item_id])
    approvers = relationship("TaskApproverLink", back_populates="task", cascade="all, delete-orphan")
    histories = relationship("TaskHistory", back_populates="task", cascade="all, delete-orphan", order_by="desc(TaskHistory.created_at)")


class TaskApproverLink(Base):
    __tablename__ = "task_approver_links"

    id = Column(Integer, primary_key=True, index=True)
    task_id = Column(Integer, ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False, index=True)
    # status: 'pending', 'approved', 'revision_requested'
    status = Column(String, default="pending", nullable=False)
    note = Column(Text, nullable=True)
    approved_at = Column(DateTime, nullable=True)

    task = relationship("Task", back_populates="approvers")
    user = relationship("User", foreign_keys=[user_id])


class TaskHistory(Base):
    __tablename__ = "task_histories"

    id = Column(Integer, primary_key=True, index=True)
    task_id = Column(Integer, ForeignKey("tasks.id", ondelete="CASCADE"), nullable=False, index=True)
    from_status = Column(String, nullable=True)
    to_status = Column(String, nullable=False)
    comment = Column(Text, nullable=True)
    changed_by_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)

    task = relationship("Task", back_populates="histories")
    changed_by = relationship("User", foreign_keys=[changed_by_id])


# --- Finance: Buku & Seragam Models ---

class StoreItem(Base):
    __tablename__ = "store_items"

    id = Column(Integer, primary_key=True, index=True)
    name = Column(String, nullable=False, index=True)
    item_type = Column(String, nullable=False, default="BUKU")  # BUKU | SERAGAM
    sku = Column(String, nullable=True, index=True)
    unit_id = Column(Integer, ForeignKey("units.id"), nullable=True)
    level = Column(Integer, nullable=True)  # Tingkat kelas (1-9, optional)
    variant = Column(String, nullable=True)  # Ukuran S/M/L/XL atau Paket Ganjil/Genap
    price = Column(Integer, nullable=False, default=0)
    stock = Column(Integer, nullable=False, default=0)
    min_stock = Column(Integer, nullable=False, default=5)
    is_active = Column(Boolean, default=True)
    notes = Column(Text, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    unit = relationship("Unit")
    stock_logs = relationship("StoreStockLog", back_populates="item", cascade="all, delete-orphan", order_by="desc(StoreStockLog.created_at)")


class StoreStockLog(Base):
    __tablename__ = "store_stock_logs"

    id = Column(Integer, primary_key=True, index=True)
    item_id = Column(Integer, ForeignKey("store_items.id", ondelete="CASCADE"), nullable=False, index=True)
    change_qty = Column(Integer, nullable=False)
    balance_after = Column(Integer, nullable=False)
    reason = Column(String, nullable=False, default="ADJUSTMENT")  # INITIAL, RESTOCK, ORDER, CANCEL_RESTORE, ADJUSTMENT
    reference_order_id = Column(Integer, nullable=True)
    notes = Column(Text, nullable=True)
    created_by_name = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    item = relationship("StoreItem", back_populates="stock_logs")


class StoreOrder(Base):
    __tablename__ = "store_orders"

    id = Column(Integer, primary_key=True, index=True)
    order_number = Column(String, unique=True, index=True, nullable=False)
    student_id = Column(Integer, ForeignKey("students.id"), nullable=False, index=True)
    unit_id = Column(Integer, ForeignKey("units.id"), nullable=True)
    total_amount = Column(Integer, nullable=False, default=0)
    # ORDER_MASUK -> MENUNGGU_BAYAR -> LUNAS -> SIAP_DIAMBIL -> SERAH_TERIMA | DIBATALKAN
    status = Column(String, nullable=False, default="ORDER_MASUK", index=True)
    payment_method = Column(String, nullable=True)
    paid_at = Column(DateTime, nullable=True)
    handover_at = Column(DateTime, nullable=True)
    receiver_name = Column(String, nullable=True)
    handover_by = Column(String, nullable=True)
    notes = Column(Text, nullable=True)
    created_by_name = Column(String, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)

    student = relationship("Student")
    unit = relationship("Unit")
    items = relationship("StoreOrderItem", back_populates="order", cascade="all, delete-orphan")
    status_logs = relationship("StoreOrderStatusLog", back_populates="order", cascade="all, delete-orphan", order_by="desc(StoreOrderStatusLog.changed_at)")


class StoreOrderItem(Base):
    __tablename__ = "store_order_items"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("store_orders.id", ondelete="CASCADE"), nullable=False, index=True)
    item_id = Column(Integer, ForeignKey("store_items.id"), nullable=False)
    item_name = Column(String, nullable=False)
    item_type = Column(String, nullable=False)
    variant = Column(String, nullable=True)
    qty = Column(Integer, nullable=False, default=1)
    unit_price = Column(Integer, nullable=False, default=0)
    subtotal = Column(Integer, nullable=False, default=0)

    order = relationship("StoreOrder", back_populates="items")
    item = relationship("StoreItem")


class StoreOrderStatusLog(Base):
    __tablename__ = "store_order_status_logs"

    id = Column(Integer, primary_key=True, index=True)
    order_id = Column(Integer, ForeignKey("store_orders.id", ondelete="CASCADE"), nullable=False, index=True)
    from_status = Column(String, nullable=True)
    to_status = Column(String, nullable=False)
    notes = Column(Text, nullable=True)
    changed_by = Column(String, nullable=True)
    changed_at = Column(DateTime, default=datetime.utcnow)

    order = relationship("StoreOrder", back_populates="status_logs")


