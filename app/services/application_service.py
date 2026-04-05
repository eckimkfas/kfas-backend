import secrets
from datetime import datetime, timezone
from uuid import UUID

from fastapi import HTTPException, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.application import Applicant, ApplicationStatus, Attachment, Education, Essay
from app.schemas.application import ApplicationUpdate


def _utcnow() -> datetime:
    return datetime.now(timezone.utc)


async def create_draft(db: AsyncSession) -> Applicant:
    token = secrets.token_hex(32)
    applicant = Applicant(access_token=token, status=ApplicationStatus.DRAFT)
    db.add(applicant)
    await db.commit()
    await db.refresh(applicant)
    return applicant


async def get_application(db: AsyncSession, application_id: UUID, access_token: str) -> Applicant:
    result = await db.execute(
        select(Applicant)
        .options(
            selectinload(Applicant.education),
            selectinload(Applicant.essays),
            selectinload(Applicant.attachments),
        )
        .where(Applicant.id == application_id, Applicant.access_token == access_token)
    )
    applicant = result.scalar_one_or_none()
    if not applicant:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="지원서를 찾을 수 없습니다.")
    return applicant


async def update_application(
    db: AsyncSession, application_id: UUID, access_token: str, payload: ApplicationUpdate
) -> Applicant:
    applicant = await get_application(db, application_id, access_token)

    if applicant.status == ApplicationStatus.SUBMITTED:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="제출된 지원서는 수정할 수 없습니다.")

    # 1단계 인적사항
    if payload.personal_info:
        for field, value in payload.personal_info.model_dump(exclude_none=True).items():
            setattr(applicant, field, value)

    # 2단계 학력
    if payload.education:
        if applicant.education is None:
            applicant.education = Education(applicant_id=applicant.id)
            db.add(applicant.education)
        for field, value in payload.education.model_dump(exclude_none=True).items():
            setattr(applicant.education, field, value)

    # 3단계 에세이
    if payload.essays is not None:
        existing = {e.question_no: e for e in applicant.essays}
        for essay_data in payload.essays:
            if essay_data.question_no in existing:
                existing[essay_data.question_no].content = essay_data.content
            else:
                new_essay = Essay(
                    applicant_id=applicant.id,
                    question_no=essay_data.question_no,
                    content=essay_data.content,
                )
                db.add(new_essay)

    await db.commit()
    await db.refresh(applicant)
    return await get_application(db, application_id, access_token)


async def submit_application(db: AsyncSession, application_id: UUID, access_token: str) -> Applicant:
    applicant = await get_application(db, application_id, access_token)

    if applicant.status == ApplicationStatus.SUBMITTED:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="이미 제출된 지원서입니다.")

    _validate_for_submission(applicant)

    applicant.status = ApplicationStatus.SUBMITTED
    applicant.submitted_at = _utcnow()
    await db.commit()
    await db.refresh(applicant)
    return applicant


def _validate_for_submission(applicant: Applicant) -> None:
    errors: list[str] = []

    required_personal = ["name", "birth_date", "gender", "phone", "email", "address"]
    for field in required_personal:
        if not getattr(applicant, field, None):
            errors.append(f"인적사항 '{field}' 항목을 입력해주세요.")

    if not applicant.education:
        errors.append("학력 정보를 입력해주세요.")
    else:
        edu = applicant.education
        for field in ["school_name", "major", "grade_level", "enrollment_status", "gpa", "gpa_scale"]:
            if getattr(edu, field, None) is None:
                errors.append(f"학력 정보 '{field}' 항목을 입력해주세요.")

    essay_nos = {e.question_no for e in applicant.essays if e.content}
    for i in range(1, 4):
        if i not in essay_nos:
            errors.append(f"자기소개서 {i}번 문항을 작성해주세요.")

    has_transcript = any(
        a.file_type == "transcript" for a in applicant.attachments
    )
    if not has_transcript:
        errors.append("성적증명서를 첨부해주세요.")

    if errors:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
            detail={"message": "제출 전 필수 항목을 확인해주세요.", "errors": errors},
        )
