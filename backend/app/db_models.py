"""SQLAlchemy ORM 테이블 정의."""

from sqlalchemy import Column, Float, ForeignKey, Integer, String, Text, UniqueConstraint

from app.database import Base


class Fund(Base):
    """펀드 마스터 정보."""

    __tablename__ = "funds"

    name = Column(String, primary_key=True)
    code = Column(String, default="")
    type = Column(String, default="")
    description = Column(Text, default="")


class NavSeries(Base):
    """펀드별 기준가(NAV) 시계열."""

    __tablename__ = "nav_series"
    __table_args__ = (UniqueConstraint("fund_name", "date", name="uq_nav_fund_date"),)

    id = Column(Integer, primary_key=True, autoincrement=True)
    fund_name = Column(String, ForeignKey("funds.name"), nullable=False, index=True)
    date = Column(String, nullable=False)
    nav = Column(Float, nullable=False)
    daily_return_pct = Column(Float, nullable=True)


class Customer(Base):
    """고객 기본 정보."""

    __tablename__ = "customers"

    sec_number = Column(String, primary_key=True)
    name = Column(String, nullable=False)
    risk_profile = Column(String, nullable=False)
    nav_trend_text = Column(Text, default="")
    market_data = Column(Text, default="")
    contact_phone = Column(String, default="")
    contact_email = Column(String, default="")


class Holding(Base):
    """고객 보유 펀드."""

    __tablename__ = "holdings"

    id = Column(Integer, primary_key=True, autoincrement=True)
    sec_number = Column(String, ForeignKey("customers.sec_number"), nullable=False, index=True)
    fund_name = Column(String, nullable=False)
    fund_type = Column(String, default="")
    weight_pct = Column(Float, nullable=True)
    m1 = Column(Float, nullable=True)
    m3 = Column(Float, nullable=True)
    m6 = Column(Float, nullable=True)
    y1 = Column(Float, nullable=True)
