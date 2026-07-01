"""고객 정보 DB 조회."""

from app.database import SessionLocal
from app.db_models import Customer as CustomerRow, Holding as HoldingRow
from app.models import CustomerInfo, Holding, ReturnsData


def _row_to_model(row: CustomerRow, holdings: list[HoldingRow]) -> CustomerInfo:
    holding_models = [
        Holding(
            name=h.fund_name,
            type=h.fund_type,
            weight_pct=h.weight_pct,
            returns=ReturnsData(**{"1m": h.m1, "3m": h.m3, "6m": h.m6, "1y": h.y1}),
        )
        for h in holdings
    ]
    return CustomerInfo(
        sec_number=row.sec_number,
        name=row.name,
        holdings=holding_models,
        returns=holding_models[0].returns if holding_models else None,
        nav_trend_text=row.nav_trend_text,
        market_data=row.market_data,
        risk_profile=row.risk_profile,
        contact_phone=row.contact_phone,
        contact_email=row.contact_email,
    )


def get_customer_by_sec_number(sec_number: str) -> CustomerInfo | None:
    """증권번호로 고객 정보 조회."""
    with SessionLocal() as db:
        row = db.get(CustomerRow, sec_number)
        if not row:
            return None
        holdings = (
            db.query(HoldingRow)
            .filter(HoldingRow.sec_number == sec_number)
            .all()
        )
        return _row_to_model(row, holdings)


def list_all_sec_numbers() -> list[str]:
    """모든 증권번호 반환."""
    with SessionLocal() as db:
        return [r.sec_number for r in db.query(CustomerRow.sec_number).all()]
