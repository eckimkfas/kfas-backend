import uuid
from datetime import date, datetime
from typing import Optional

from pydantic import BaseModel, EmailStr, Field, field_validator


# ── Personal Info ────────────────────────────────────────────────────────────

class PersonalInfoUpdate(BaseModel):
    name: Optional[str] = Field(None, max_length=100)
    birth_date: Optional[date] = None
    gender: Optional[str] = None
    phone: Optional[str] = Field(None, max_length=20)
    email: Optional[EmailStr] = None
    address: Optional[str] = Field(None, max_length=500)


# ── Education ────────────────────────────────────────────────────────────────

class EducationUpdate(BaseModel):
    school_name: Optional[str] = Field(None, max_length=200)
    major: Optional[str] = Field(None, max_length=200)
    grade_level: Optional[str] = None
    enrollment_status: Optional[str] = None
    gpa: Optional[float] = Field(None, ge=0.0, le=4.5)
    gpa_scale: Optional[str] = None


# ── Essays ───────────────────────────────────────────────────────────────────

class EssayItem(BaseModel):
    question_no: int = Field(..., ge=1, le=3)
    content: str = Field(..., max_length=1000)

    @field_validator("content")
    @classmethod
    def validate_length_chars(cls, v: str) -> str:
        if len(v) > 1000:
            raise ValueError("에세이는 최대 1,000자까지 입력 가능합니다.")
        return v


class EssaysUpdate(BaseModel):
    essays: list[EssayItem]


# ── Combined Step Update ─────────────────────────────────────────────────────

class ApplicationUpdate(BaseModel):
    personal_info: Optional[PersonalInfoUpdate] = None
    education: Optional[EducationUpdate] = None
    essays: Optional[list[EssayItem]] = None


# ── Responses ────────────────────────────────────────────────────────────────

class EducationResponse(BaseModel):
    school_name: Optional[str]
    major: Optional[str]
    grade_level: Optional[str]
    enrollment_status: Optional[str]
    gpa: Optional[float]
    gpa_scale: Optional[str]

    model_config = {"from_attributes": True}


class EssayResponse(BaseModel):
    question_no: int
    content: Optional[str]

    model_config = {"from_attributes": True}


class AttachmentResponse(BaseModel):
    id: int
    file_type: str
    original_filename: str
    file_size: int
    mime_type: str
    is_required: bool
    uploaded_at: datetime

    model_config = {"from_attributes": True}


class ApplicationResponse(BaseModel):
    id: uuid.UUID
    access_token: str
    name: Optional[str]
    birth_date: Optional[date]
    gender: Optional[str]
    phone: Optional[str]
    email: Optional[str]
    address: Optional[str]
    status: str
    submitted_at: Optional[datetime]
    created_at: datetime
    updated_at: datetime
    education: Optional[EducationResponse]
    essays: list[EssayResponse]
    attachments: list[AttachmentResponse]

    model_config = {"from_attributes": True}


class ApplicationCreateResponse(BaseModel):
    id: uuid.UUID
    access_token: str
    status: str
    created_at: datetime
