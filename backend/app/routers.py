from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, HTTPException, Query
from fastapi.responses import FileResponse, StreamingResponse
from io import BytesIO

from app.config import DISCLAIMER, settings
from app.models import (
    AskRequest,
    AskResponse,
    ConsultationInput,
    CustomerQueryRequest,
    CustomerQueryResponse,
    FileMeta,
    FundItem,
    NavPeriod,
    SendRequest,
    SendResponse,
    RecommendationsOutput,
    ScriptOutput,
)
from app.services import ask_chat, email_provider, llm, message_provider, xlsx_builder, customer_data
from app.services.nav_provider import aggregate_nav_series, filter_by_period, get_fund_names, resolve_nav_series
from app.services.file_storage import get_download_url, get_file_content, get_file_path, save_file
from app.utils.http_headers import content_disposition_attachment

router = APIRouter(prefix="/api")


@router.get("/health")
def health():
    return {"status": "ok", "llm_configured": bool(settings.openai_api_key)}


@router.post("/customer/query", response_model=CustomerQueryResponse)
async def query_customer(req: CustomerQueryRequest):
    """증권번호로 고객 정보 조회."""
    customer = customer_data.get_customer_by_sec_number(req.sec_number)
    if not customer:
        raise HTTPException(404, f"증권번호 {req.sec_number}에 해당하는 고객을 찾을 수 없습니다.")
    return CustomerQueryResponse(customer=customer)


@router.get("/customer/list-sec-numbers")
def list_sec_numbers():
    """사용 가능한 모든 증권번호 조회."""
    return {"sec_numbers": customer_data.list_all_sec_numbers()}



@router.get("/nav-series")
def nav_series(
    fund_name: str,
    period: NavPeriod = "6M",
    frequency: str = "daily",
):
    """선택 펀드의 기준가 시계열을 반환합니다."""
    if frequency not in {"daily", "weekly", "monthly"}:
        raise HTTPException(400, "frequency는 daily, weekly, monthly 중 하나여야 합니다.")
    inp = ConsultationInput(funds=[FundItem(name=fund_name)])
    series = resolve_nav_series(inp, fund_name)
    pts = filter_by_period(series, period)
    pts = aggregate_nav_series(pts, frequency)
    return {
        "fund_name": fund_name,
        "period": period,
        "frequency": frequency,
        "points": [p.model_dump(by_alias=True) for p in pts],
    }


@router.post("/generate/script", response_model=ScriptOutput)
async def generate_script(inp: ConsultationInput):
    return await llm.generate_script(inp)


@router.post("/generate/recommendations", response_model=RecommendationsOutput)
async def generate_recommendations(inp: ConsultationInput):
    return await llm.generate_recommendations(inp)


@router.post("/ask", response_model=AskResponse)
async def ask_consultant(req: AskRequest):
    return await ask_chat.answer_question(req)


@router.post("/export/nav-trend")
async def export_nav_trend(inp: ConsultationInput):
    names = get_fund_names(inp)
    fund = names[0] if names else "글로벌성장형"
    content = xlsx_builder.build_nav_trend_workbook(inp, fund)
    filename = xlsx_builder.nav_filename(fund, list(inp.nav_periods or ["6M"]))
    entry = save_file(content, filename)
    url = get_download_url(entry["file_id"])
    return FileMeta(
        file_id=entry["file_id"],
        filename=filename,
        download_url=url or "",
        expires_at=entry["expires_at"],
    )


@router.post("/export/nav-trend/download")
async def download_nav_trend(inp: ConsultationInput):
    names = get_fund_names(inp)
    fund = names[0] if names else "글로벌성장형"
    content = xlsx_builder.build_nav_trend_workbook(inp, fund)
    filename = xlsx_builder.nav_filename(fund, list(inp.nav_periods or ["6M"]))
    return StreamingResponse(
        BytesIO(content),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers=content_disposition_attachment(filename),
    )


@router.post("/export/recommendation-rationale")
async def export_rationale(inp: ConsultationInput):
    recs = await llm.generate_recommendations(inp)
    content = xlsx_builder.build_rationale_workbook(inp, recs.recommendations)
    filename = f"추천근거_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    entry = save_file(content, filename)
    url = get_download_url(entry["file_id"])
    return FileMeta(
        file_id=entry["file_id"],
        filename=filename,
        download_url=url or "",
        expires_at=entry["expires_at"],
    )


@router.post("/export/recommendation-rationale/download")
async def download_rationale(inp: ConsultationInput):
    recs = await llm.generate_recommendations(inp)
    content = xlsx_builder.build_rationale_workbook(inp, recs.recommendations)
    filename = f"추천근거_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
    return StreamingResponse(
        BytesIO(content),
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        headers=content_disposition_attachment(filename),
    )


@router.get("/files/{file_id}")
def download_file(file_id: str, token: str = Query(...)):
    path = get_file_path(file_id, token)
    if not path or not path.exists():
        raise HTTPException(404, "파일을 찾을 수 없거나 만료되었습니다.")
    return FileResponse(
        path,
        media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        filename=path.name.split("_", 1)[-1] if "_" in path.name else path.name,
    )


@router.post("/send-to-customer", response_model=SendResponse)
async def send_to_customer(req: SendRequest):
    debug_path = Path(__file__).resolve().parents[1] / "send_to_customer_debug.txt"
    try:
        debug_path.write_text(
            f"customer_email={req.customer_email}\n"
            f"send_channel={req.send_channel}\n"
            f"customer_phone={req.customer_phone}\n"
            f"file_ids={req.file_ids}\n"
            f"consultation_input_present={req.consultation_input is not None}\n"
            f"smtp_host={settings.smtp_host}\n"
            f"smtp_username={settings.smtp_username}\n"
            f"smtp_password_len={len(settings.smtp_password or '')}\n"
            f"smtp_use_tls={settings.smtp_use_tls}\n"
            f"smtp_use_ssl={settings.smtp_use_ssl}\n",
            encoding="utf-8",
        )
    except Exception:
        pass
    if req.send_channel in ("sms_link", "manual_share"):
        phone = req.customer_phone.strip()
        if len("".join(c for c in phone if c.isdigit())) < 10:
            raise HTTPException(400, "유효한 휴대폰 번호를 입력하세요.")
    elif req.send_channel == "email":
        email = req.customer_email.strip()
        if "@" not in email:
            raise HTTPException(400, "유효한 이메일 주소를 입력하세요.")
    else:
        raise HTTPException(400, "유효하지 않은 전송 채널입니다.")

    if req.send_channel in ("sms_link", "manual_share"):
        urls: list[str] = []
        for fid in req.file_ids:
            u = get_download_url(fid)
            if u:
                urls.append(u)

        if not urls and req.consultation_input:
            inp = req.consultation_input
            nav = xlsx_builder.build_nav_trend_workbook(
                inp, get_fund_names(inp)[0]
            )
            fn = xlsx_builder.nav_filename(
                get_fund_names(inp)[0], list(inp.nav_periods or ["6M"])
            )
            e1 = save_file(nav, fn)
            urls.append(get_download_url(e1["file_id"]) or "")
            recs = await llm.generate_recommendations(inp)
            rat = xlsx_builder.build_rationale_workbook(inp, recs.recommendations)
            e2 = save_file(rat, f"추천근거_{datetime.now().strftime('%Y%m%d')}.xlsx")
            urls.append(get_download_url(e2["file_id"]) or "")

        urls = [u for u in urls if u]
        if not urls:
            raise HTTPException(400, "전송할 파일이 없습니다. 먼저 엑셀을 생성하세요.")

        if req.send_channel == "manual_share":
            return SendResponse(
                success=True,
                message="링크를 복사하여 고객에게 직접 전달하세요.",
                urls=urls,
                phone_masked=message_provider.mask_phone(phone),
            )

        result = message_provider.send_sms_link(
            phone, urls, req.file_ids
        )
        return SendResponse(
            success=result["success"],
            message=result["message"],
            urls=urls,
            message_id=result.get("message_id"),
            phone_masked=message_provider.mask_phone(phone),
        )

    email = req.customer_email.strip()
    if not req.consultation_input:
        raise HTTPException(400, "이메일 전송을 위해 상담 입력 정보가 필요합니다.")

    attachments: list[dict[str, bytes]] = []
    for fid in req.file_ids:
        file_item = get_file_content(fid)
        if file_item:
            content, filename = file_item
            attachments.append({"content": content, "filename": filename})

    inp = req.consultation_input
    if not attachments:
        fund = get_fund_names(inp)[0] if get_fund_names(inp) else "글로벌성장형"
        nav = xlsx_builder.build_nav_trend_workbook(inp, fund)
        nav_filename = xlsx_builder.nav_filename(fund, list(inp.nav_periods or ["6M"]))
        recs = await llm.generate_recommendations(inp)
        rationale = xlsx_builder.build_rationale_workbook(inp, recs.recommendations)
        rationale_filename = f"추천근거_{datetime.now().strftime('%Y%m%d_%H%M%S')}.xlsx"
        attachments = [
            {"content": nav, "filename": nav_filename},
            {"content": rationale, "filename": rationale_filename},
        ]

    result = email_provider.send_email(
        to_email=email,
        subject="한화생명 펀드추천자료",
        body=(
            "안녕하세요.\n\n"
            "한화생명에서 제공하는 펀드추천자료입니다.\n"
            "첨부된 기준가 엑셀과 추천근거 엑셀을 확인해 주세요.\n\n"
            "이 자료는 참고용이며, 투자 결정은 고객 본인의 판단과 책임입니다.\n"
        ),
        attachments=attachments,
    )

    return SendResponse(
        success=result["success"],
        message=result["message"],
        urls=[],
        message_id=result.get("message_id"),
        phone_masked="",
    )


@router.get("/disclaimer")
def get_disclaimer():
    return {"disclaimer": DISCLAIMER, "link_expire_hours": settings.link_expire_hours}
