"""SMS 발송 (Textbelt 무료 SMS, Twilio SMS 또는 stub)."""

import logging

import httpx

from app.config import settings
from app.services.file_storage import hash_phone, log_send

logger = logging.getLogger(__name__)

_last_send: dict[str, float] = {}
COOLDOWN_SEC = 60
TEXTBELT_URL = "https://textbelt.com/text"
TWILIO_URL_TEMPLATE = "https://api.twilio.com/2010-04-01/Accounts/{account_sid}/Messages.json"


def mask_phone(phone: str) -> str:
    digits = "".join(c for c in phone if c.isdigit())
    if len(digits) < 10:
        return "***"
    return f"{digits[:3]}-****-{digits[-4:]}"


def _normalize_phone(phone: str) -> str:
    raw = phone.strip()
    digits = "".join(c for c in raw if c.isdigit())
    if not digits:
        return raw
    if raw.startswith("+"):
        return "+" + digits
    if raw.startswith("00"):
        return "+" + digits[2:]
    if digits.startswith("0"):
        return "+82" + digits[1:]
    if digits.startswith("82"):
        return "+" + digits
    return "+" + digits


def build_sms_body(urls: list[str]) -> str:
    hours = settings.link_expire_hours
    links = "\n".join(urls[:3])
    return (
        f"[상담 참고자료] 요청하신 펀드 자료입니다. 링크는 {hours}시간 유효합니다.\n"
        f"{links}\n"
        "투자 권유·수익 보장이 아닌 참고용입니다."
    )


def _send_textbelt_sms(phone: str, body: str) -> dict:
    payload = {
        "phone": phone,
        "message": body,
        "key": settings.textbelt_api_key or "textbelt",
    }
    try:
        with httpx.Client(timeout=30.0) as client:
            resp = client.post(TEXTBELT_URL, data=payload)
        resp.raise_for_status()
        result = resp.json()
        if result.get("success"):
            return {
                "success": True,
                "message": "SMS 발송 요청이 처리되었습니다.",
                "message_id": result.get("id"),
            }
        error_msg = result.get("error") or result.get("message") or "SMS 전송 실패"
        return {
            "success": False,
            "message": f"SMS 전송 실패: {error_msg}",
            "message_id": None,
        }
    except Exception as exc:
        logger.warning("Textbelt SMS send failed: %s", exc)
        return {
            "success": False,
            "message": "SMS 전송 중 오류가 발생했습니다.",
            "message_id": None,
        }


def _send_twilio_sms(phone: str, body: str) -> dict:
    account_sid = settings.twilio_account_sid.strip()
    auth_token = settings.twilio_auth_token.strip()
    from_number = settings.twilio_from_number.strip()
    if not account_sid or not auth_token or not from_number:
        return {
            "success": False,
            "message": "Twilio 설정이 누락되었습니다. TWILIO_ACCOUNT_SID, TWILIO_AUTH_TOKEN, TWILIO_FROM_NUMBER를 확인하세요.",
            "message_id": None,
        }
    url = TWILIO_URL_TEMPLATE.format(account_sid=account_sid)
    payload = {
        "To": phone,
        "From": from_number,
        "Body": body,
    }
    try:
        with httpx.Client(timeout=30.0) as client:
            resp = client.post(url, data=payload, auth=(account_sid, auth_token))
        result = resp.json()
        if resp.status_code >= 400:
            error_msg = result.get("message") or resp.text
            return {
                "success": False,
                "message": f"SMS 전송 실패: {error_msg}",
                "message_id": None,
            }
        return {
            "success": True,
            "message": "SMS 발송 요청이 처리되었습니다.",
            "message_id": result.get("sid"),
        }
    except Exception as exc:
        logger.warning("Twilio SMS send failed: %s", exc)
        return {
            "success": False,
            "message": "SMS 전송 중 오류가 발생했습니다.",
            "message_id": None,
        }


def send_sms_link(phone: str, urls: list[str], file_ids: list[str]) -> dict:
    import time

    ph = hash_phone(phone)
    now = time.time()
    if ph in _last_send and now - _last_send[ph] < COOLDOWN_SEC:
        return {
            "success": False,
            "message": f"재전송은 {COOLDOWN_SEC}초 후 가능합니다.",
            "message_id": None,
        }

    body = build_sms_body(urls)
    normalized_phone = _normalize_phone(phone)
    provider = settings.sms_provider.lower()
    if provider == "textbelt":
        result = _send_textbelt_sms(normalized_phone, body)
    elif provider == "twilio":
        result = _send_twilio_sms(normalized_phone, body)
    else:
        result = {
            "success": True,
            "message": "SMS 발송 요청이 처리되었습니다 (MVP stub). 서버 로그를 확인하세요.",
            "message_id": f"stub-{ph[:8]}-{int(now)}",
        }
        logger.info("SMS stub → %s | %s", mask_phone(phone), body[:120])

    if result["success"]:
        log_send(ph, file_ids, "sms_link")
        _last_send[ph] = now
    return result
