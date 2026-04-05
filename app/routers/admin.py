"""
관리자 전용 라우터
- GET /admin/export  → 전체 제출 지원서를 엑셀 파일로 다운로드
"""
import io
from datetime import datetime, timezone
from urllib.parse import quote

import openpyxl
from fastapi import APIRouter, Depends
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.database import get_db
from app.models.application import Applicant, ApplicationStatus
from app.services.file_service import get_signed_url

router = APIRouter(prefix="/admin", tags=["admin"])

HEADERS = [
    "지원서ID", "제출일시",
    "이름", "생년월일", "성별", "연락처", "이메일", "주소",
    "학교명", "학과/전공", "학년", "재학상태", "GPA", "GPA만점",
    "에세이1(지원동기)", "에세이2(활동경험)", "에세이3(장기비전)",
    "성적증명서URL", "자기소개서URL", "기타서류URL",
]

GENDER_MAP = {"male": "남성", "female": "여성", "other": "기타"}
ENROLLMENT_MAP = {
    "enrolled": "재학", "leave": "휴학",
    "graduated": "졸업", "expected": "졸업예정",
}


@router.get("/export", summary="제출된 지원서 전체를 엑셀로 다운로드")
async def export_excel(db: AsyncSession = Depends(get_db)):
    result = await db.execute(
        select(Applicant)
        .options(
            selectinload(Applicant.education),
            selectinload(Applicant.essays),
            selectinload(Applicant.attachments),
        )
        .where(Applicant.status == ApplicationStatus.SUBMITTED)
        .order_by(Applicant.submitted_at)
    )
    applicants = result.scalars().all()

    wb = openpyxl.Workbook()
    ws = wb.active
    ws.title = "지원서 목록"

    # 헤더 행
    ws.append(HEADERS)
    for cell in ws[1]:
        cell.font = openpyxl.styles.Font(bold=True)
        cell.fill = openpyxl.styles.PatternFill("solid", fgColor="DDEEFF")

    for applicant in applicants:
        edu = applicant.education
        essays = {e.question_no: e.content for e in applicant.essays}
        attachments = {a.file_type: a for a in applicant.attachments}

        def signed(file_type: str) -> str:
            att = attachments.get(file_type)
            if not att:
                return ""
            try:
                return get_signed_url(att.stored_path, expires_in=60 * 60 * 24 * 7)
            except Exception:
                return att.stored_path

        submitted_kst = ""
        if applicant.submitted_at:
            # UTC → KST 표시
            kst = applicant.submitted_at.astimezone(timezone.utc)
            submitted_kst = kst.strftime("%Y-%m-%d %H:%M")

        row = [
            str(applicant.id),
            submitted_kst,
            applicant.name or "",
            str(applicant.birth_date) if applicant.birth_date else "",
            GENDER_MAP.get(applicant.gender or "", applicant.gender or ""),
            applicant.phone or "",
            applicant.email or "",
            applicant.address or "",
            edu.school_name if edu else "",
            edu.major if edu else "",
            edu.grade_level if edu else "",
            ENROLLMENT_MAP.get(edu.enrollment_status or "", edu.enrollment_status or "") if edu else "",
            str(edu.gpa) if edu and edu.gpa is not None else "",
            str(edu.gpa_scale) if edu else "",
            essays.get(1, ""),
            essays.get(2, ""),
            essays.get(3, ""),
            signed("transcript"),
            signed("resume"),
            signed("other"),
        ]
        ws.append(row)

    # 열 너비 자동 조정
    for col in ws.columns:
        max_len = max((len(str(cell.value or "")) for cell in col), default=0)
        ws.column_dimensions[col[0].column_letter].width = min(max_len + 4, 60)

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)

    filename = f"kfas_지원서_{datetime.now().strftime('%Y%m%d_%H%M')}.xlsx"
    encoded_filename = quote(filename)
    return StreamingResponse(
        buf,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers={"Content-Disposition": f"attachment; filename*=UTF-8''{encoded_filename}"},
    )
