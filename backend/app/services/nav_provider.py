"""기준가 데이터 제공 (MVP: 입력 nav_series + 샘플 생성)."""

from datetime import datetime, timedelta
import json
from pathlib import Path

from app.config import SAMPLES_DIR
from app.models import ConsultationInput, NavPeriod, NavPoint


def _parse_date(s: str) -> datetime:
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%Y%m%d"):
        try:
            return datetime.strptime(s.strip()[:10], fmt)
        except ValueError:
            continue
    return datetime.now()


def filter_by_period(points: list[NavPoint], period: NavPeriod) -> list[NavPoint]:
    if not points:
        return []
    months = {"1M": 1, "3M": 3, "6M": 6}[period]
    cutoff = datetime.now() - timedelta(days=months * 31)
    sorted_pts = sorted(points, key=lambda p: _parse_date(p.date))
    return [p for p in sorted_pts if _parse_date(p.date) >= cutoff] or sorted_pts[-31:]


def load_sample_nav() -> dict[str, list[NavPoint]]:
    path = SAMPLES_DIR / "nav_sample.json"
    if not path.exists():
        return {}
    raw = json.loads(path.read_text(encoding="utf-8"))
    out: dict[str, list[NavPoint]] = {}
    for name, rows in raw.items():
        out[name] = [NavPoint(**r) for r in rows]
    return out


def generate_sample_series(fund_name: str, months: int = 6) -> list[NavPoint]:
    """데모용 기준가 시계열."""
    base = 1000.0
    points: list[NavPoint] = []
    today = datetime.now()
    for i in range(months * 22, -1, -1):
        d = today - timedelta(days=i)
        if d.weekday() >= 5:
            continue
        drift = 0.0003 * (months * 22 - i)
        noise = ((i * 17) % 11 - 5) * 0.001
        base *= 1 + drift + noise
        prev = points[-1].nav if points else base
        daily = round((base / prev - 1) * 100, 4) if points else None
        points.append(
            NavPoint(
                date=d.strftime("%Y-%m-%d"),
                nav=round(base, 2),
                daily_return_pct=daily,
            )
        )
    return points


def resolve_nav_series(
    inp: ConsultationInput, fund_name: str
) -> list[NavPoint]:
    if fund_name in inp.nav_series and inp.nav_series[fund_name]:
        return inp.nav_series[fund_name]
    sample = load_sample_nav()
    if fund_name in sample:
        return sample[fund_name]
    return generate_sample_series(fund_name)


def aggregate_nav_series(points: list[NavPoint], frequency: str) -> list[NavPoint]:
    if frequency == "daily":
        return points
    grouped: dict[tuple[int, int], NavPoint] = {}
    for p in points:
        d = _parse_date(p.date)
        key = (d.year, d.isocalendar()[1]) if frequency == "weekly" else (d.year, d.month)
        existing = grouped.get(key)
        if not existing or _parse_date(existing.date) < d:
            grouped[key] = p
    sorted_keys = sorted(grouped.keys())
    return [grouped[k] for k in sorted_keys]


def get_fund_names(inp: ConsultationInput) -> list[str]:
    if inp.funds:
        return [f.name for f in inp.funds if f.name]
    if inp.holdings:
        return [h.name for h in inp.holdings if h.name]
    return ["글로벌성장형"]
