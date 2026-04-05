import uuid
from datetime import date, datetime
from enum import Enum

from sqlalchemy import BigInteger, Boolean, Date, DateTime, ForeignKey, Numeric, String, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column, relationship
from sqlalchemy.sql import func

from app.database import Base


class ApplicationStatus(str, Enum):
    DRAFT = "draft"
    SUBMITTED = "submitted"
    REVIEWING = "reviewing"
    ACCEPTED = "accepted"
    REJECTED = "rejected"


class Gender(str, Enum):
    MALE = "male"
    FEMALE = "female"
    OTHER = "other"


class EnrollmentStatus(str, Enum):
    ENROLLED = "enrolled"       # 재학
    LEAVE = "leave"             # 휴학
    GRADUATED = "graduated"     # 졸업
    EXPECTED = "expected"       # 졸업예정


class GpaScale(str, Enum):
    SCALE_45 = "4.5"
    SCALE_43 = "4.3"
    SCALE_40 = "4.0"


class FileType(str, Enum):
    TRANSCRIPT = "transcript"   # 성적증명서 (필수)
    RESUME = "resume"           # 자기소개서 PDF (선택)
    OTHER = "other"             # 기타 증빙서류 (선택)


class Applicant(Base):
    __tablename__ = "applicants"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    access_token: Mapped[str] = mapped_column(String(64), unique=True, nullable=False, index=True)

    # 인적사항
    name: Mapped[str | None] = mapped_column(String(100))
    birth_date: Mapped[date | None] = mapped_column(Date)
    gender: Mapped[str | None] = mapped_column(String(20))
    phone: Mapped[str | None] = mapped_column(String(20))
    email: Mapped[str | None] = mapped_column(String(255), index=True)
    address: Mapped[str | None] = mapped_column(String(500))

    # 상태
    status: Mapped[str] = mapped_column(String(20), default=ApplicationStatus.DRAFT)
    submitted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), onupdate=func.now()
    )

    education: Mapped["Education | None"] = relationship(back_populates="applicant", cascade="all, delete-orphan")
    essays: Mapped[list["Essay"]] = relationship(back_populates="applicant", cascade="all, delete-orphan")
    attachments: Mapped[list["Attachment"]] = relationship(back_populates="applicant", cascade="all, delete-orphan")


class Education(Base):
    __tablename__ = "educations"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    applicant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("applicants.id"), unique=True)

    school_name: Mapped[str | None] = mapped_column(String(200))
    major: Mapped[str | None] = mapped_column(String(200))
    grade_level: Mapped[str | None] = mapped_column(String(20))   # 1~4학년, 대학원
    enrollment_status: Mapped[str | None] = mapped_column(String(20))
    gpa: Mapped[float | None] = mapped_column(Numeric(4, 2))
    gpa_scale: Mapped[str | None] = mapped_column(String(5))      # 4.5 / 4.3 / 4.0

    applicant: Mapped["Applicant"] = relationship(back_populates="education")


class Essay(Base):
    __tablename__ = "essays"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    applicant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("applicants.id"))
    question_no: Mapped[int]          # 1, 2, 3
    content: Mapped[str | None] = mapped_column(Text)

    applicant: Mapped["Applicant"] = relationship(back_populates="essays")


class Attachment(Base):
    __tablename__ = "attachments"

    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    applicant_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("applicants.id"))

    file_type: Mapped[str] = mapped_column(String(20))
    original_filename: Mapped[str] = mapped_column(String(500))
    stored_path: Mapped[str] = mapped_column(String(1000))       # Supabase Storage path
    file_size: Mapped[int] = mapped_column(BigInteger)
    mime_type: Mapped[str] = mapped_column(String(100))
    is_required: Mapped[bool] = mapped_column(Boolean, default=False)
    uploaded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), server_default=func.now())

    applicant: Mapped["Applicant"] = relationship(back_populates="attachments")
