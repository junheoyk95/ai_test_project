import hashlib
import json
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from pathlib import Path

from app.config import STORAGE_DIR, settings

METADATA_FILE = STORAGE_DIR / "metadata.json"
SEND_LOG_FILE = STORAGE_DIR / "send_log.jsonl"


def _load_meta() -> dict:
    if METADATA_FILE.exists():
        return json.loads(METADATA_FILE.read_text(encoding="utf-8"))
    return {}


def _save_meta(meta: dict) -> None:
    METADATA_FILE.write_text(
        json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def save_file(content: bytes, filename: str) -> dict:
    file_id = str(uuid.uuid4())
    safe_name = "".join(c if c.isalnum() or c in "._-" else "_" for c in filename)
    path = STORAGE_DIR / f"{file_id}_{safe_name}"
    path.write_bytes(content)
    expires = datetime.now(timezone.utc) + timedelta(hours=settings.link_expire_hours)
    entry = {
        "file_id": file_id,
        "filename": safe_name,
        "path": str(path),
        "expires_at": expires.isoformat(),
        "created_at": datetime.now(timezone.utc).isoformat(),
        "token": secrets.token_urlsafe(32),
    }
    meta = _load_meta()
    meta[file_id] = entry
    _save_meta(meta)
    return entry


def get_download_url(file_id: str) -> str | None:
    meta = _load_meta()
    entry = meta.get(file_id)
    if not entry:
        return None
    expires = datetime.fromisoformat(entry["expires_at"])
    if expires < datetime.now(timezone.utc):
        return None
    return f"{settings.base_url.rstrip('/')}/api/files/{file_id}?token={entry['token']}"


def get_file_content(file_id: str) -> tuple[bytes, str] | None:
    meta = _load_meta()
    entry = meta.get(file_id)
    if not entry:
        return None
    path = Path(entry["path"])
    if not path.exists():
        return None
    return path.read_bytes(), entry["filename"]


def get_file_path(file_id: str, token: str) -> Path | None:
    meta = _load_meta()
    entry = meta.get(file_id)
    if not entry or entry.get("token") != token:
        return None
    expires = datetime.fromisoformat(entry["expires_at"])
    if expires < datetime.now(timezone.utc):
        return None
    return Path(entry["path"])


def hash_phone(phone: str) -> str:
    normalized = "".join(c for c in phone if c.isdigit())
    return hashlib.sha256(normalized.encode()).hexdigest()[:16]


def log_send(phone_hash: str, file_ids: list[str], channel: str) -> None:
    line = json.dumps(
        {
            "phone_hash": phone_hash,
            "file_ids": file_ids,
            "channel": channel,
            "sent_at": datetime.now(timezone.utc).isoformat(),
        },
        ensure_ascii=False,
    )
    with SEND_LOG_FILE.open("a", encoding="utf-8") as f:
        f.write(line + "\n")
