from app.config import settings
import smtplib
from pathlib import Path
out = Path('smtp_check_result.txt')
try:
    with smtplib.SMTP(settings.smtp_host, settings.smtp_port, timeout=30) as s:
        s.ehlo()
        if settings.smtp_use_tls:
            s.starttls()
            s.ehlo()
        s.login(settings.smtp_username, settings.smtp_password)
    out.write_text('SUCCESS', encoding='utf-8')
except Exception as e:
    out.write_text(f'ERROR: {type(e).__name__}: {e}', encoding='utf-8')
