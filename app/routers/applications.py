from uuid import UUID

from fastapi import APIRouter, Depends, Header, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.application import ApplicationCreateResponse, ApplicationResponse, ApplicationUpdate
from app.services import application_service, email_service

router = APIRouter(prefix="/api/applications", tags=["applications"])


def _token_header(x_access_token: str = Header(..., description="지원서 접근 토큰")) -> str:
    return x_access_token


@router.post("", response_model=ApplicationCreateResponse, status_code=status.HTTP_201_CREATED)
async def create_application(db: AsyncSession = Depends(get_db)):
    """새 지원서 초안을 생성합니다. 반환된 access_token을 저장해두세요."""
    applicant = await application_service.create_draft(db)
    return ApplicationCreateResponse(
        id=applicant.id,
        access_token=applicant.access_token,
        status=applicant.status,
        created_at=applicant.created_at,
    )


@router.get("/{application_id}", response_model=ApplicationResponse)
async def get_application(
    application_id: UUID,
    token: str = Depends(_token_header),
    db: AsyncSession = Depends(get_db),
):
    """지원서를 불러옵니다 (임시저장 복원)."""
    return await application_service.get_application(db, application_id, token)


@router.put("/{application_id}", response_model=ApplicationResponse)
async def update_application(
    application_id: UUID,
    payload: ApplicationUpdate,
    token: str = Depends(_token_header),
    db: AsyncSession = Depends(get_db),
):
    """단계별 데이터를 저장합니다 (임시저장 / 자동저장)."""
    return await application_service.update_application(db, application_id, token, payload)


@router.post("/{application_id}/submit", response_model=ApplicationResponse)
async def submit_application(
    application_id: UUID,
    token: str = Depends(_token_header),
    db: AsyncSession = Depends(get_db),
):
    """필수 항목을 검증하고 지원서를 최종 제출합니다."""
    applicant = await application_service.submit_application(db, application_id, token)
    email_service.send_submission_confirmation(applicant)
    return applicant
