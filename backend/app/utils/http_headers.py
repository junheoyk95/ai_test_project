"""HTTP 응답 헤더 유틸 (한글 파일명 안전 처리)."""

from urllib.parse import quote


def content_disposition_attachment(filename: str) -> dict[str, str]:
    """latin-1 호환 filename + RFC 5987 filename*."""
    base = filename if filename.endswith(".xlsx") else f"{filename}.xlsx"
    ascii_name = "".join(
        c if c.isascii() and c not in ('"', "\\") else "_" for c in base
    )
    if not ascii_name.replace("_", "").replace(".", ""):
        ascii_name = "download.xlsx"
    encoded = quote(base, safe="")
    value = f'attachment; filename="{ascii_name}"; filename*=UTF-8\'\'{encoded}'
    return {"Content-Disposition": value}


def format_api_error(detail) -> str:
    if isinstance(detail, str):
        return detail
    if isinstance(detail, list):
        parts = []
        for item in detail:
            if isinstance(item, dict):
                loc = " → ".join(str(x) for x in item.get("loc", []))
                msg = item.get("msg", "")
                parts.append(f"{loc}: {msg}" if loc else msg)
            else:
                parts.append(str(item))
        return "; ".join(parts) or "요청 오류"
    return str(detail) if detail else "요청 실패"
