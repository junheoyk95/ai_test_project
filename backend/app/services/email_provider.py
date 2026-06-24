import logging
import smtplib
from email.message import EmailMessage

from app.config import settings

logger = logging.getLogger(__name__)


def send_email(
    to_email: str,
    subject: str,
    body: str,
    attachments: list[dict[str, bytes]] | None = None,
) -> dict:
    if not settings.smtp_host or not settings.smtp_port:
        return {
            "success": False,
            "message": "SMTP 설정이 누락되었습니다. SMTP_HOST와 SMTP_PORT를 확인하세요.",
            "message_id": None,
        }
    smtp_username = settings.smtp_username.strip()
    smtp_password = settings.smtp_password.strip()
    if not smtp_username or not smtp_password:
        return {
            "success": False,
            "message": "SMTP 인증 정보가 누락되었습니다. SMTP_USERNAME과 SMTP_PASSWORD를 확인하세요.",
            "message_id": None,
        }
    from_email = (settings.smtp_from_email or smtp_username).strip()
    if not from_email:
        return {
            "success": False,
            "message": "발신자 이메일 주소가 설정되지 않았습니다. SMTP_FROM_EMAIL 또는 SMTP_USERNAME을 확인하세요.",
            "message_id": None,
        }

    message = EmailMessage()
    message["Subject"] = subject
    message["From"] = from_email
    message["To"] = to_email
    message.set_content(body)

    for attachment in attachments or []:
        message.add_attachment(
            attachment["content"],
            maintype="application",
            subtype="vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            filename=attachment["filename"],
        )

    logger.info(
        "Sending email using SMTP %s:%s user=%s pw_len=%s from=%s to=%s",
        settings.smtp_host,
        settings.smtp_port,
        settings.smtp_username,
        len(settings.smtp_password or ""),
        from_email,
        to_email,
    )
    try:
        from pathlib import Path
        debug_path = Path(__file__).resolve().parents[1] / "email_debug.txt"
        debug_path.write_text(
            f"SMTP_HOST={settings.smtp_host}\n"
            f"SMTP_PORT={settings.smtp_port}\n"
            f"SMTP_USERNAME={smtp_username}\n"
            f"SMTP_PASSWORD_LEN={len(smtp_password)}\n"
            f"SMTP_USE_TLS={settings.smtp_use_tls}\n"
            f"SMTP_USE_SSL={settings.smtp_use_ssl}\n"
            f"FROM_EMAIL={from_email}\n"
            f"TO_EMAIL={to_email}\n",
            encoding='utf-8',
        )
        if settings.smtp_use_ssl:
            smtp = smtplib.SMTP_SSL(settings.smtp_host, settings.smtp_port, timeout=30)
            smtp.ehlo()
        else:
            smtp = smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=30)
            smtp.ehlo()
            if settings.smtp_use_tls:
                smtp.starttls()
                smtp.ehlo()
        smtp.login(smtp_username, smtp_password)
        smtp.send_message(message)
        smtp.quit()
        return {
            "success": True,
            "message": "이메일 발송 요청이 처리되었습니다.",
            "message_id": message["Message-ID"],
        }
    except smtplib.SMTPAuthenticationError as exc:
        logger.warning("Email authentication failed: %s", exc)
        smtp_error = str(exc)
        gmail_tip = ""
        if "gmail.com" in settings.smtp_host.lower():
            gmail_tip = (
                " Gmail을 사용하는 경우 SMTP_PASSWORD에 Gmail 앱 비밀번호를 입력하고, "
                "2단계 인증이 활성화되어 있는지 확인하세요."
            )
        return {
            "success": False,
            "message": (
                f"SMTP 인증에 실패했습니다: {smtp_error}. SMTP_USERNAME, SMTP_PASSWORD 및 SMTP 설정을 확인하세요." + gmail_tip
            ),
            "message_id": None,
        }
    except Exception as exc:
        logger.warning("Email send failed: %s", exc)
        return {
            "success": False,
            "message": f"이메일 전송 중 오류가 발생했습니다: {exc}",
            "message_id": None,
        }
