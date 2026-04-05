from uuid import UUID

from fastapi import APIRouter, Depends, Header, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.schemas.application import AttachmentResponse
from app.services import application_service, file_service

router = APIRouter(prefix="/api/applications", tags=["files"])

ALLOWED_FILE_TYPES = {"transcript", "resume", "other"}


def _token_header(x_access_token: str = Header(..., description="지원서 접근 토큰")) -> str:
    return x_access_token


@router.post(
    "/{application_id}/files",
    response_model=AttachmentResponse,
    status_code=status.HTTP_201_CREATED,
)
async def upload_file(
    application_id: UUID,
    file: UploadFile,
    file_type: str = "transcript",
    token: str = Depends(_token_header),
    db: AsyncSession = Depends(get_db),
):
    """파일을 업로드합니다. file_type: transcript(필수), resume(선택), other(선택)"""
    if file_type not in ALLOWED_FILE_TYPES:
        from fastapi import HTTPException
        raise HTTPException(status_code=400, detail=f"file_type은 {ALLOWED_FILE_TYPES} 중 하나여야 합니다.")

    applicant = await application_service.get_application(db, application_id, token)
    attachment = await file_service.upload_file(db, applicant, file, file_type)
    return attachment


@router.delete("/{application_id}/files/{file_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_file(
    application_id: UUID,
    file_id: int,
    token: str = Depends(_token_header),
    db: AsyncSession = Depends(get_db),
):
    """업로드된 파일을 삭제합니다."""
    applicant = await application_service.get_application(db, application_id, token)
    await file_service.delete_file(db, applicant, file_id)
