import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

from app.config import settings
from app.models.application import Applicant


def _send(to: str, subject: str, body_html: str) -> None:
    if not settings.SMTP_HOST or not settings.SMTP_USER:
        return  # 이메일 설정이 없으면 건너뜀

    msg = MIMEMultipart("alternative")
    msg["Subject"] = subject
    msg["From"] = settings.EMAIL_FROM
    msg["To"] = to
    msg.attach(MIMEText(body_html, "html", "utf-8"))

    with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as server:
        server.starttls()
        server.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
        server.sendmail(settings.EMAIL_FROM, to, msg.as_string())


def send_submission_confirmation(applicant: Applicant) -> None:
    if not applicant.email:
        return

    body = f"""
    <h2>인재림 6기 지원서 접수 확인</h2>
    <p>안녕하세요, {applicant.name}님.</p>
    <p>지원서가 정상적으로 접수되었습니다.</p>
    <ul>
      <li>접수 일시: {applicant.submitted_at.strftime("%Y-%m-%d %H:%M") if applicant.submitted_at else "-"}</li>
      <li>지원서 ID: {applicant.id}</li>
    </ul>
    <p>심사 결과는 별도 이메일로 안내드리겠습니다.</p>
    """

    _send(
        to=applicant.email,
        subject="[인재림 6기] 지원서 접수 확인",
        body_html=body,
    )


def send_review_result(applicant: Applicant, accepted: bool) -> None:
    if not applicant.email:
        return

    result_text = "합격" if accepted else "불합격"
    body = f"""
    <h2>인재림 6기 심사 결과 안내</h2>
    <p>안녕하세요, {applicant.name}님.</p>
    <p>심사 결과를 안내드립니다: <strong>{result_text}</strong></p>
    <p>문의 사항은 운영진에게 연락해주세요.</p>
    """

    _send(
        to=applicant.email,
        subject=f"[인재림 6기] 심사 결과 안내 - {result_text}",
        body_html=body,
    )
