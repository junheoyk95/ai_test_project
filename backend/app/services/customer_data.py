"""고객 정보 관리 및 더미 데이터."""

from app.models import CustomerInfo, Holding, ReturnsData

# 더미 고객 데이터 5개
CUSTOMERS = {
    "100000001": CustomerInfo(
        sec_number="100000001",
        name="김영희",
        holdings=[
            Holding(
                name="글로벌성장형",
                type="주식형",
                weight_pct=40,
                returns=ReturnsData(**{"1m": -1.2, "3m": -2.0, "6m": 3.5, "1y": 8.2}),
            ),
            Holding(
                name="안정채권혼합",
                type="혼합형",
                weight_pct=35,
                returns=ReturnsData(**{"1m": 0.2, "3m": 0.5, "6m": 1.1, "1y": 2.8}),
            ),
            Holding(
                name="글로벌밸류형",
                type="주식형",
                weight_pct=25,
                returns=ReturnsData(**{"1m": 0.8, "3m": 1.9, "6m": 4.2, "1y": 9.0}),
            ),
        ],
        returns=ReturnsData(**{"1m": -1.2, "3m": -2.0, "6m": 3.5, "1y": 8.2}),
        nav_trend_text="2월 중순 저점 이후 3월 소폭 반등. 기술주 중심 회복 추세",
        market_data="미국 기술주 반등, 금리 안정 기대. 연준 인상 일시 중단",
        risk_profile="안정형",
        contact_phone="01012345678",
        contact_email="kim@example.com",
    ),
    "100000002": CustomerInfo(
        sec_number="100000002",
        name="이준호",
        holdings=[
            Holding(
                name="아시아성장형",
                type="주식형",
                weight_pct=50,
                returns=ReturnsData(**{"1m": 0.5, "3m": 1.2, "6m": 5.8, "1y": 12.1}),
            ),
            Holding(
                name="고정수익형",
                type="채권형",
                weight_pct=30,
                returns=ReturnsData(**{"1m": 0.2, "3m": 0.6, "6m": 1.4, "1y": 3.0}),
            ),
            Holding(
                name="글로벌채권혼합형",
                type="혼합형",
                weight_pct=20,
                returns=ReturnsData(**{"1m": 0.1, "3m": 0.3, "6m": 0.9, "1y": 2.2}),
            ),
        ],
        returns=ReturnsData(**{"1m": 0.5, "3m": 1.2, "6m": 5.8, "1y": 12.1}),
        nav_trend_text="3월 이후 지속적 상승세. 신흥시장 회복 신호",
        market_data="아시아 시장 강세. 인도·베트남 경제 성장 지속. 유가 안정",
        risk_profile="중립형",
        contact_phone="01087654321",
        contact_email="lee@example.com",
    ),
    "100000003": CustomerInfo(
        sec_number="100000003",
        name="박성원",
        holdings=[
            Holding(
                name="공격성장형",
                type="주식형",
                weight_pct=70,
                returns=ReturnsData(**{"1m": 2.8, "3m": 5.2, "6m": 9.1, "1y": 17.3}),
            ),
            Holding(
                name="단기자금",
                type="머니마켓",
                weight_pct=15,
                returns=ReturnsData(**{"1m": 0.3, "3m": 0.7, "6m": 1.5, "1y": 3.4}),
            ),
            Holding(
                name="글로벌채권혼합형",
                type="혼합형",
                weight_pct=15,
                returns=ReturnsData(**{"1m": 0.8, "3m": 1.8, "6m": 3.9, "1y": 7.2}),
            ),
        ],
        returns=ReturnsData(**{"1m": 2.1, "3m": 4.5, "6m": 8.2, "1y": 15.6}),
        nav_trend_text="강한 상승 흐름 지속. 기술주 리더십 계속",
        market_data="글로벌 기술주 랠리 지속. AI 테마 관심 고조. 실적 개선 기대",
        risk_profile="공격형",
        contact_phone="01055556666",
        contact_email="park@example.com",
    ),
    "100000004": CustomerInfo(
        sec_number="100000004",
        name="최민지",
        holdings=[
            Holding(
                name="배당고배당형",
                type="주식형",
                weight_pct=45,
                returns=ReturnsData(**{"1m": -0.4, "3m": 1.0, "6m": 2.6, "1y": 5.1}),
            ),
            Holding(
                name="채권혼합형",
                type="혼합형",
                weight_pct=35,
                returns=ReturnsData(**{"1m": 0.1, "3m": 0.6, "6m": 1.8, "1y": 4.0}),
            ),
            Holding(
                name="머니마켓",
                type="머니마켓",
                weight_pct=20,
                returns=ReturnsData(**{"1m": 0.2, "3m": 0.4, "6m": 0.8, "1y": 1.9}),
            ),
        ],
        returns=ReturnsData(**{"1m": -0.3, "3m": 0.8, "6m": 2.1, "1y": 4.5}),
        nav_trend_text="완만한 상승. 배당 수익 안정적 공급",
        market_data="고금리 지속으로 배당주 매력 증가. 인플레 안정 신호",
        risk_profile="안정형",
        contact_phone="01044445555",
        contact_email="choi@example.com",
    ),
    "100000005": CustomerInfo(
        sec_number="100000005",
        name="정준성",
        holdings=[
            Holding(
                name="글로벌밸류형",
                type="주식형",
                weight_pct=60,
                returns=ReturnsData(**{"1m": 1.1, "3m": 2.8, "6m": 5.4, "1y": 11.7}),
            ),
            Holding(
                name="인프라수익형",
                type="채권형",
                weight_pct=25,
                returns=ReturnsData(**{"1m": 0.4, "3m": 1.0, "6m": 2.0, "1y": 4.8}),
            ),
            Holding(
                name="안정채권혼합",
                type="혼합형",
                weight_pct=15,
                returns=ReturnsData(**{"1m": 0.2, "3m": 0.5, "6m": 1.2, "1y": 2.6}),
            ),
        ],
        returns=ReturnsData(**{"1m": 0.8, "3m": 2.2, "6m": 4.9, "1y": 9.8}),
        nav_trend_text="가치주 중심 반등. 평가 매력 회복",
        market_data="저평가 섹터 주목. 인프라 투자 증가. 장기 성장성 평가 개선",
        risk_profile="중립형",
        contact_phone="01077778888",
        contact_email="jung@example.com",
    ),
}


def get_customer_by_sec_number(sec_number: str) -> CustomerInfo | None:
    """증권번호로 고객 정보 조회."""
    return CUSTOMERS.get(sec_number)


def list_all_sec_numbers() -> list[str]:
    """모든 증권번호 반환."""
    return list(CUSTOMERS.keys())
