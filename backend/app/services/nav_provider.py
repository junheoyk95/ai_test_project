"""기준가 데이터 제공 (DB 우선 → 입력 nav_series → 절차적 생성 fallback)."""

from datetime import datetime, timedelta

from app.models import ConsultationInput, NavPeriod, NavPoint, ReturnsData

PERIOD_RETURN_FIELD: dict[NavPeriod, str] = {"1M": "m1", "3M": "m3", "6M": "m6"}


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
    sorted_pts = sorted(points, key=lambda p: _parse_date(p.date))
    # 시계열 자체의 최신 날짜를 기준으로 기간을 자른다. datetime.now()를 기준으로 하면
    # 정적 샘플 데이터(nav_sample.json)처럼 마지막 날짜가 과거로 고정된 경우, 시간이
    # 지날수록 모든 기간의 컷오프가 데이터 범위보다 미래가 되어 1M/3M/6M이 전부 빈
    # 결과로 같은 fallback(전체 데이터)을 반환하는 문제가 생긴다.
    latest = _parse_date(sorted_pts[-1].date)
    cutoff = latest - timedelta(days=months * 31)
    return [p for p in sorted_pts if _parse_date(p.date) >= cutoff] or sorted_pts[-31:]


def load_nav_from_db(fund_name: str) -> list[NavPoint]:
    """DB에서 특정 펀드의 기준가 시계열을 조회한다."""
    from app.database import SessionLocal
    from app.db_models import NavSeries

    with SessionLocal() as db:
        rows = (
            db.query(NavSeries)
            .filter(NavSeries.fund_name == fund_name)
            .order_by(NavSeries.date)
            .all()
        )
        return [NavPoint(date=r.date, nav=r.nav, daily_return_pct=r.daily_return_pct) for r in rows]


def find_returns_for_fund(inp: ConsultationInput, fund_name: str) -> ReturnsData | None:
    """실제 보유 데이터(고객 조회 등)에서 해당 펀드의 실제 수익률을 찾는다."""
    for h in inp.holdings:
        if h.name == fund_name and h.returns:
            return h.returns
    if inp.returns and len(get_fund_names(inp)) <= 1:
        return inp.returns
    return None


def generate_sample_series(
    fund_name: str, months: int = 6, returns: ReturnsData | None = None
) -> list[NavPoint]:
    """데모용 기준가 시계열.

    returns가 주어지면 1M/3M/6M 누적 수익률이 실제 수치(예: 고객 보유 펀드의 실제
    수익률)와 일치하도록 기준가를 앵커링한다. 그래야 차트와 멘트에 표시되는 숫자가
    어긋나지 않는다.
    """
    today = datetime.now()
    end_value = 1000.0

    anchors: dict[int, float] = {0: end_value}
    if returns:
        for period, field in PERIOD_RETURN_FIELD.items():
            pct = getattr(returns, field, None)
            if pct is not None:
                months_ago = {"1M": 1, "3M": 3, "6M": 6}[period]
                anchors[months_ago * 31] = end_value / (1 + pct / 100)

    anchor_days = sorted(anchors.keys())

    def value_at(days_ago: int) -> float:
        if days_ago in anchors:
            return anchors[days_ago]
        lo = max((d for d in anchor_days if d <= days_ago), default=anchor_days[0])
        hi = min((d for d in anchor_days if d >= days_ago), default=anchor_days[-1])
        if lo == hi:
            return anchors[lo]
        frac = (days_ago - lo) / (hi - lo)
        return anchors[lo] + (anchors[hi] - anchors[lo]) * frac

    points: list[NavPoint] = []
    span_days = max(anchor_days[-1], months * 31)
    for i in range(span_days, -1, -1):
        d = today - timedelta(days=i)
        if d.weekday() >= 5:
            continue
        noise = ((i * 17) % 11 - 5) * 0.0008
        nav = round(value_at(i) * (1 + noise), 2)
        prev = points[-1].nav if points else nav
        daily = round((nav / prev - 1) * 100, 4) if points else None
        points.append(NavPoint(date=d.strftime("%Y-%m-%d"), nav=nav, daily_return_pct=daily))

    if points:
        points[-1] = NavPoint(date=points[-1].date, nav=round(end_value, 2), daily_return_pct=points[-1].daily_return_pct)
    return points


def resolve_nav_series(
    inp: ConsultationInput, fund_name: str
) -> list[NavPoint]:
    if fund_name in inp.nav_series and inp.nav_series[fund_name]:
        return inp.nav_series[fund_name]
    db_series = load_nav_from_db(fund_name)
    if db_series:
        return db_series
    returns = find_returns_for_fund(inp, fund_name)
    return generate_sample_series(fund_name, returns=returns)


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


def list_known_fund_names() -> list[str]:
    """선택 가능한 전체 펀드명 목록 (DB funds 테이블 기준)."""
    from app.database import SessionLocal
    from app.db_models import Fund

    with SessionLocal() as db:
        return sorted(r.name for r in db.query(Fund.name).all())


def get_fund_names(inp: ConsultationInput) -> list[str]:
    if inp.funds:
        return [f.name for f in inp.funds if f.name]
    if inp.holdings:
        return [h.name for h in inp.holdings if h.name]
    return ["글로벌성장형"]


def summarize_period(points: list[NavPoint], period: NavPeriod) -> dict | None:
    """기간 내 시작/종료 기준가와 변동률을 계산한다."""
    pts = filter_by_period(points, period)
    if len(pts) < 2:
        return None
    start, end = pts[0], pts[-1]
    pct = round((end.nav / start.nav - 1) * 100, 2) if start.nav else 0.0
    direction = "상승" if pct > 0 else "하락" if pct < 0 else "보합"
    return {
        "period": period,
        "start_date": start.date,
        "end_date": end.date,
        "start_nav": start.nav,
        "end_nav": end.nav,
        "pct_change": pct,
        "direction": direction,
    }


def build_nav_facts(inp: ConsultationInput) -> dict[str, dict]:
    """각 펀드의 실제 기준가 시계열을 바탕으로 1M/3M/6M 변동률 사실 정보를 만든다.

    market_summary·customer_explanation 멘트가 임의 텍스트가 아니라 실제 기준가
    데이터(또는 그 데이터를 일관되게 반영한 샘플)에 근거하도록 하기 위함이다.
    """
    facts: dict[str, dict] = {}
    for fund_name in get_fund_names(inp):
        series = resolve_nav_series(inp, fund_name)
        periods = {}
        for period in ("1M", "3M", "6M"):
            summary = summarize_period(series, period)
            if summary:
                periods[period] = summary
        if periods:
            facts[fund_name] = periods
    return facts


def nav_facts_to_text(facts: dict[str, dict]) -> str:
    """build_nav_facts 결과를 멘트에 바로 쓸 수 있는 한국어 문장으로 변환."""
    lines = []
    for fund_name, periods in facts.items():
        parts = []
        for period in ("1M", "3M", "6M"):
            p = periods.get(period)
            if p:
                sign = "+" if p["pct_change"] > 0 else ""
                parts.append(f"{period} {sign}{p['pct_change']}%({p['direction']})")
        if parts:
            lines.append(f"{fund_name}: " + ", ".join(parts))
    return " / ".join(lines)
