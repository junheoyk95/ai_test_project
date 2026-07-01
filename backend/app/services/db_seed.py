"""초기 DB 데이터 적재 (기존 더미 고객 + nav_sample.json)."""

import json
import logging
from pathlib import Path

from sqlalchemy.orm import Session

from app.config import SAMPLES_DIR
from app.db_models import Customer, Fund, Holding, NavSeries

logger = logging.getLogger(__name__)

# 펀드 마스터 (이름 → 유형)
_FUND_TYPES: dict[str, str] = {
    "글로벌성장형": "주식형",
    "아시아성장형": "주식형",
    "아시아배당형": "주식형",
    "배당고배당형": "주식형",
    "공격성장형": "주식형",
    "글로벌밸류형": "주식형",
    "글로벌채권혼합형": "혼합형",
    "안정채권혼합": "혼합형",
    "채권혼합형": "혼합형",
    "고정수익형": "채권형",
    "인프라수익형": "채권형",
    "단기자금": "머니마켓",
    "머니마켓": "머니마켓",
}

# 기존 더미 고객 데이터
_SEED_CUSTOMERS = [
    {
        "sec_number": "100000001",
        "name": "김영희",
        "risk_profile": "안정형",
        "nav_trend_text": "2월 중순 저점 이후 3월 소폭 반등. 기술주 중심 회복 추세",
        "market_data": "미국 기술주 반등, 금리 안정 기대. 연준 인상 일시 중단",
        "contact_phone": "01012345678",
        "contact_email": "sos100izt@gmail.com",
        "holdings": [
            {"fund_name": "글로벌성장형", "fund_type": "주식형", "weight_pct": 40, "m1": -1.2, "m3": -2.0, "m6": 3.5, "y1": 8.2},
            {"fund_name": "안정채권혼합", "fund_type": "혼합형", "weight_pct": 35, "m1": 0.2, "m3": 0.5, "m6": 1.1, "y1": 2.8},
            {"fund_name": "글로벌밸류형", "fund_type": "주식형", "weight_pct": 25, "m1": 0.8, "m3": 1.9, "m6": 4.2, "y1": 9.0},
        ],
    },
    {
        "sec_number": "100000002",
        "name": "이준호",
        "risk_profile": "중립형",
        "nav_trend_text": "3월 이후 지속적 상승세. 신흥시장 회복 신호",
        "market_data": "아시아 시장 강세. 인도·베트남 경제 성장 지속. 유가 안정",
        "contact_phone": "01087654321",
        "contact_email": "sos100izt@gmail.com",
        "holdings": [
            {"fund_name": "아시아성장형", "fund_type": "주식형", "weight_pct": 50, "m1": 0.5, "m3": 1.2, "m6": 5.8, "y1": 12.1},
            {"fund_name": "고정수익형", "fund_type": "채권형", "weight_pct": 30, "m1": 0.2, "m3": 0.6, "m6": 1.4, "y1": 3.0},
            {"fund_name": "글로벌채권혼합형", "fund_type": "혼합형", "weight_pct": 20, "m1": 0.1, "m3": 0.3, "m6": 0.9, "y1": 2.2},
        ],
    },
    {
        "sec_number": "100000003",
        "name": "박성원",
        "risk_profile": "공격형",
        "nav_trend_text": "강한 상승 흐름 지속. 기술주 리더십 계속",
        "market_data": "글로벌 기술주 랠리 지속. AI 테마 관심 고조. 실적 개선 기대",
        "contact_phone": "01055556666",
        "contact_email": "sos100izt@gmail.com",
        "holdings": [
            {"fund_name": "공격성장형", "fund_type": "주식형", "weight_pct": 70, "m1": 2.8, "m3": 5.2, "m6": 9.1, "y1": 17.3},
            {"fund_name": "단기자금", "fund_type": "머니마켓", "weight_pct": 15, "m1": 0.3, "m3": 0.7, "m6": 1.5, "y1": 3.4},
            {"fund_name": "글로벌채권혼합형", "fund_type": "혼합형", "weight_pct": 15, "m1": 0.8, "m3": 1.8, "m6": 3.9, "y1": 7.2},
        ],
    },
    {
        "sec_number": "100000004",
        "name": "최민지",
        "risk_profile": "안정형",
        "nav_trend_text": "완만한 상승. 배당 수익 안정적 공급",
        "market_data": "고금리 지속으로 배당주 매력 증가. 인플레 안정 신호",
        "contact_phone": "01044445555",
        "contact_email": "sos100izt@gmail.com",
        "holdings": [
            {"fund_name": "배당고배당형", "fund_type": "주식형", "weight_pct": 45, "m1": -0.4, "m3": 1.0, "m6": 2.6, "y1": 5.1},
            {"fund_name": "채권혼합형", "fund_type": "혼합형", "weight_pct": 35, "m1": 0.1, "m3": 0.6, "m6": 1.8, "y1": 4.0},
            {"fund_name": "머니마켓", "fund_type": "머니마켓", "weight_pct": 20, "m1": 0.2, "m3": 0.4, "m6": 0.8, "y1": 1.9},
        ],
    },
    {
        "sec_number": "100000005",
        "name": "정준성",
        "risk_profile": "중립형",
        "nav_trend_text": "가치주 중심 반등. 평가 매력 회복",
        "market_data": "저평가 섹터 주목. 인프라 투자 증가. 장기 성장성 평가 개선",
        "contact_phone": "01077778888",
        "contact_email": "sos100izt@gmail.com",
        "holdings": [
            {"fund_name": "글로벌밸류형", "fund_type": "주식형", "weight_pct": 60, "m1": 1.1, "m3": 2.8, "m6": 5.4, "y1": 11.7},
            {"fund_name": "인프라수익형", "fund_type": "채권형", "weight_pct": 25, "m1": 0.4, "m3": 1.0, "m6": 2.0, "y1": 4.8},
            {"fund_name": "안정채권혼합", "fund_type": "혼합형", "weight_pct": 15, "m1": 0.2, "m3": 0.5, "m6": 1.2, "y1": 2.6},
        ],
    },
]


def _load_nav_sample() -> dict[str, list[dict]]:
    path = SAMPLES_DIR / "nav_sample.json"
    if not path.exists():
        return {}
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except Exception:
        return {}


def seed(db: Session) -> None:
    """DB가 비어 있을 때만 초기 데이터를 적재한다."""
    if db.query(Fund).count() > 0:
        logger.info("DB 시드 스킵: 이미 데이터가 있습니다.")
        return

    logger.info("DB 초기 시드 시작...")

    # ── 1. 펀드 마스터 적재 ─────────────────────────────────────────
    nav_raw = _load_nav_sample()

    all_fund_names: set[str] = set(_FUND_TYPES.keys())
    all_fund_names.update(nav_raw.keys())
    for cust in _SEED_CUSTOMERS:
        for h in cust["holdings"]:
            all_fund_names.add(h["fund_name"])

    for name in sorted(all_fund_names):
        db.add(Fund(
            name=name,
            code="",
            type=_FUND_TYPES.get(name, ""),
            description="",
        ))
    db.flush()
    logger.info("펀드 마스터 %d건 적재", len(all_fund_names))

    # ── 2. NAV 시계열 적재 ──────────────────────────────────────────
    nav_count = 0
    for fund_name, points in nav_raw.items():
        for pt in points:
            db.add(NavSeries(
                fund_name=fund_name,
                date=pt["date"],
                nav=pt["nav"],
                daily_return_pct=pt.get("daily_return_pct"),
            ))
            nav_count += 1
    db.flush()
    logger.info("기준가(NAV) %d건 적재", nav_count)

    # ── 3. 고객 + 보유 펀드 적재 ────────────────────────────────────
    for cust in _SEED_CUSTOMERS:
        db.add(Customer(
            sec_number=cust["sec_number"],
            name=cust["name"],
            risk_profile=cust["risk_profile"],
            nav_trend_text=cust["nav_trend_text"],
            market_data=cust["market_data"],
            contact_phone=cust["contact_phone"],
            contact_email=cust["contact_email"],
        ))
        for h in cust["holdings"]:
            db.add(Holding(
                sec_number=cust["sec_number"],
                fund_name=h["fund_name"],
                fund_type=h["fund_type"],
                weight_pct=h["weight_pct"],
                m1=h["m1"],
                m3=h["m3"],
                m6=h["m6"],
                y1=h["y1"],
            ))
    db.flush()
    logger.info("고객 %d건 적재", len(_SEED_CUSTOMERS))

    db.commit()
    logger.info("DB 초기 시드 완료.")
