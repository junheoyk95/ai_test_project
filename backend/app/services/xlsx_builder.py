from datetime import datetime
from io import BytesIO

from openpyxl import Workbook
from openpyxl.chart import LineChart, Reference

from app.config import DISCLAIMER
from app.models import ConsultationInput, NavPeriod, Recommendation
from app.services.nav_provider import build_nav_facts, filter_by_period, nav_facts_to_text, resolve_nav_series

CATEGORY_LABELS_KO: dict[str, str] = {
    "market": "시장",
    "profile": "고객성향 적합성",
    "holdings": "보유펀드 비교",
    "risk_fit": "리스크·수익 특성",
    "caveat": "주의사항",
    "news": "관련뉴스",
}

PERIOD_LABELS_KO: dict[str, str] = {
    "1M": "1개월",
    "3M": "3개월",
    "6M": "6개월",
}


def _add_nav_sheet(wb: Workbook, period: str, points: list) -> None:
    label = PERIOD_LABELS_KO.get(period, period)
    ws = wb.create_sheet(title=label[:31])
    ws.append(["일자", "기준가", "일일수익률(%)"])
    for p in points:
        ws.append([p.date, p.nav, p.daily_return_pct])
    if len(points) < 2:
        return
    chart = LineChart()
    chart.title = f"기준가 추이 ({label})"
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
    ws1.append(["순위", "펀드명", "유형", "요약"])
    for r in recommendations:
        ws1.append([r.rank, r.fund_name, r.fund_type, r.summary])

    ws2 = wb.create_sheet("판단근거")
    ws2.append(["순위", "펀드명", "구분", "근거 내용"])
    for r in recommendations:
        for item in r.rationale:
            if item.category == "news":
                continue
            ws2.append([r.rank, r.fund_name, CATEGORY_LABELS_KO.get(item.category, item.category), item.text])

    ws_news = wb.create_sheet("참고뉴스")
    ws_news.append(["순위", "펀드명", "기사 제목", "출처 링크"])
    has_news = False
    for r in recommendations:
        for item in r.rationale:
            if item.category != "news":
                continue
            has_news = True
            row = ws_news.max_row + 1
            ws_news.append([r.rank, r.fund_name, item.text, item.source_url])
            if item.source_url:
                cell = ws_news.cell(row=row, column=4)
                cell.hyperlink = item.source_url
                cell.style = "Hyperlink"
    if not has_news:
        ws_news.append(["-", "-", "관련 뉴스를 조회하지 못했습니다. 상담 시 최신 기사를 별도로 확인하세요.", ""])

    ws3 = wb.create_sheet("입력요약")
    ws3.append(["항목", "값"])
    ws3.append(["고객성향", inp.risk_profile])
    ws3.append(["상담목적", ", ".join(inp.consultation_goals)])
    holdings = ", ".join(
        f"{h.name}({h.type or '-'})" for h in inp.holdings
    ) or "데이터 미제공"
    ws3.append(["보유펀드", holdings])
    ws3.append(["시장요약 입력", inp.market_data or "데이터 미제공"])
    ws3.append(["기준가추이 요약 입력", inp.nav_trend_text or "데이터 미제공"])
    nav_facts_text = nav_facts_to_text(build_nav_facts(inp))
    ws3.append(["실제 기준가 변동률(1M/3M/6M)", nav_facts_text or "데이터 미제공"])

    ws4 = wb.create_sheet("면책")
    ws4.append(["면책조항", DISCLAIMER])
    ws4.append(["생성일시", datetime.now().isoformat(timespec="seconds")])

    buf = BytesIO()
    wb.save(buf)
    return buf.getvalue()


def nav_filename(fund_name: str, periods: list[str]) -> str:
    safe = "".join(c if c.isalnum() else "_" for c in fund_name)[:20]
    period_tag = "-".join(periods) if periods else "6M"
    date = datetime.now().strftime("%Y%m%d")
    return f"기준가추이_{safe}_{period_tag}_{date}.xlsx"
