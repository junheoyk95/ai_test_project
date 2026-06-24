from datetime import datetime
from io import BytesIO

from openpyxl import Workbook
from openpyxl.chart import LineChart, Reference

from app.config import DISCLAIMER
from app.models import ConsultationInput, NavPeriod, Recommendation
from app.services.nav_provider import filter_by_period, resolve_nav_series


def _add_nav_sheet(wb: Workbook, sheet_name: str, points: list) -> None:
    ws = wb.create_sheet(title=sheet_name[:31])
    ws.append(["date", "nav", "daily_return_pct"])
    for p in points:
        ws.append([p.date, p.nav, p.daily_return_pct])
    if len(points) < 2:
        return
    chart = LineChart()
    chart.title = f"기준가 추이 ({sheet_name})"
    chart.y_axis.title = "기준가"
    chart.x_axis.title = "일자"
    data = Reference(ws, min_col=2, min_row=1, max_row=len(points) + 1)
    cats = Reference(ws, min_col=1, min_row=2, max_row=len(points) + 1)
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    chart.width = 18
    chart.height = 10
    ws.add_chart(chart, "E2")


def build_nav_trend_workbook(
    inp: ConsultationInput, fund_name: str, periods: list[NavPeriod] | None = None
) -> bytes:
    periods = periods or inp.nav_periods or ["1M", "3M", "6M"]
    series = resolve_nav_series(inp, fund_name)
    wb = Workbook()
    wb.remove(wb.active)
    for period in periods:
        pts = filter_by_period(series, period)
        _add_nav_sheet(wb, period, pts)
    if not wb.sheetnames:
        _add_nav_sheet(wb, "6M", series)
    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


def build_rationale_workbook(
    inp: ConsultationInput, recommendations: list[Recommendation]
) -> bytes:
    wb = Workbook()
    ws1 = wb.active
    ws1.title = "추천펀드"
    ws1.append(["rank", "fund_name", "fund_type", "summary"])
    for r in recommendations:
        ws1.append([r.rank, r.fund_name, r.fund_type, r.summary])

    ws2 = wb.create_sheet("판단근거")
    ws2.append(["rank", "category", "rationale_text"])
    for r in recommendations:
        for item in r.rationale:
            ws2.append([r.rank, item.category, item.text])

    ws3 = wb.create_sheet("입력요약")
    ws3.append(["field", "value"])
    ws3.append(["risk_profile", inp.risk_profile])
    ws3.append(["consultation_goals", ", ".join(inp.consultation_goals)])
    holdings = ", ".join(
        f"{h.name}({h.type or '-'})" for h in inp.holdings
    ) or "데이터 미제공"
    ws3.append(["holdings", holdings])
    ws3.append(["market_data", inp.market_data or "데이터 미제공"])
    ws3.append(["nav_trend_text", inp.nav_trend_text or "데이터 미제공"])

    ws4 = wb.create_sheet("면책")
    ws4.append(["disclaimer", DISCLAIMER])
    ws4.append(["generated_at", datetime.now().isoformat(timespec="seconds")])

    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


def nav_filename(fund_name: str, periods: list[str]) -> str:
    safe = "".join(c if c.isalnum() else "_" for c in fund_name)[:20]
    period_tag = "-".join(periods) if periods else "6M"
    date = datetime.now().strftime("%Y%m%d")
    return f"기준가추이_{safe}_{period_tag}_{date}.xlsx"
