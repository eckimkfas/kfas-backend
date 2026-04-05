import mimetypes
from uuid import UUID

from fastapi import HTTPException, UploadFile, status
from sqlalchemy.ext.asyncio import AsyncSession
from supabase import create_client

from app.config import settings
from app.models.application import Applicant, Attachment, ApplicationStatus

MAX_FILE_BYTES = settings.MAX_FILE_SIZE_MB * 1024 * 1024
ALLOWED_MIME = set(settings.ALLOWED_MIME_TYPES)

_supabase = create_client(settings.SUPABASE_URL, settings.SUPABASE_KEY)


def _get_supabase():
    return _supabase


async def upload_file(
    db: AsyncSession,
    applicant: Applicant,
    file: UploadFile,
    file_type: str,
) -> Attachment:
    if applicant.status == ApplicationStatus.SUBMITTED:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="제출된 지원서에는 파일을 추가할 수 없습니다.")

    content = await file.read()

    if len(content) > MAX_FILE_BYTES:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"파일 크기는 {settings.MAX_FILE_SIZE_MB}MB를 초과할 수 없습니다.",
        )

    mime_type = file.content_type or ""
    if not mime_type:
        mime_type, _ = mimetypes.guess_type(file.filename or "")
        mime_type = mime_type or "application/octet-stream"

    if mime_type not in ALLOWED_MIME:
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail="PDF, JPG, PNG 파일만 업로드 가능합니다.",
        )

    stored_path = f"{applicant.id}/{file_type}/{file.filename}"
    supabase = _get_supabase()
    supabase.storage.from_(settings.SUPABASE_BUCKET).upload(
        path=stored_path,
        file=content,
        file_options={"content-type": mime_type, "upsert": "true"},
    )

    is_required = file_type == "transcript"
    attachment = Attachment(
        applicant_id=applicant.id,
        file_type=file_type,
        original_filename=file.filename or "unknown",
        stored_path=stored_path,
        file_size=len(content),
        mime_type=mime_type,
        is_required=is_required,
    )
    db.add(attachment)
    await db.commit()
    await db.refresh(attachment)
    return attachment


async def delete_file(db: AsyncSession, applicant: Applicant, file_id: int) -> None:
    attachment = next((a for a in applicant.attachments if a.id == file_id), None)
    if not attachment:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="파일을 찾을 수 없습니다.")

    if applicant.status == ApplicationStatus.SUBMITTED:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="제출된 지원서의 파일은 삭제할 수 없습니다.")

    supabase = _get_supabase()
    supabase.storage.from_(settings.SUPABASE_BUCKET).remove([attachment.stored_path])

    await db.delete(attachment)
    await db.commit()


def get_signed_url(stored_path: str, expires_in: int = 3600) -> str:
    supabase = _get_supabase()
    response = supabase.storage.from_(settings.SUPABASE_BUCKET).create_signed_url(stored_path, expires_in)
    return response.get("signedURL", "")
