import json
import logging

import httpx

from app.config import DISCLAIMER, settings
from app.models import (
    ConsultationInput,
    Recommendation,
    RationaleItem,
    RecommendationsOutput,
    ScriptOutput,
)
from app.services.goal_ment import (
    build_goal_consultation_script,
    enrich_customer_explanation,
    enrich_market_summary,
)

logger = logging.getLogger(__name__)

SCRIPT_SYSTEM = """당신은 변액보험 상담사를 돕는 상담 멘트 보조 AI입니다.
투자 권유·매매 지시·수익 보장·확정 수익 표현 금지.
입력 JSON만 사용. 없는 수치 창작 금지.
출력: JSON만. 키 market_summary, customer_explanation, consultation_script, disclaimer.

consultation_script은 상담사가 고객에게 그대로 읽어도 되는 전달용 멘트 형태로 작성하세요.
고객님께 설명하듯 자연스럽고 정중하며, 단락 또는 문단으로 구분하여 읽기 편하게 작성합니다.
consultation_goals 배열의 각 목적별로 고객 전달 멘트를 반드시 포함하세요.
목적별 가이드:
- 시장설명: 최근 시장·금리·환율·섹터 흐름을 고객이 이해하기 쉽게 설명
- 펀드흐름: 보유 펀드 기준가·수익률·테마를 시장 상황과 연결해서 설명
- 불안완화: 단기 변동을 인정하고 심리 안정과 조기 환매 자제 메시지를 제시
- 리밸런싱: 목표 비중과 분산을 점검하는 방향으로 점진적 조정 검토를 안내
- 장기투자유도: 적립, 평균매입, 기간 분산의 장점을 강조

① 시장 2~4문장, ② 고객 맞춤 2~4문장(고객님 호칭 포함),
③ 상담 멘트는 선택된 목적 수에 맞춰 충분히 길게, risk_profile 톤 반영.
안정형=분산·변동성 완화, 중립형=균형·기간, 공격형=성장·장기(과장 금지).
선택되지 않은 목적 위주로만 작성하지 마세요.
한국어, 읽기 쉽고 상담사가 그대로 전달할 수 있는 문장으로 작성하세요."""

REC_SYSTEM = """변액 상담 맥락에서 펀드 후보 최대 3개와 판단 근거를 제시합니다.
매수 강요·수익 보장 금지. 입력 facts만 사용.
출력 JSON: recommendations[{rank,fund_name,fund_type,summary,rationale[{category,text}]}], disclaimer.
category: market|profile|holdings|risk_fit|caveat. caveat 최소 1개."""


def _input_payload(inp: ConsultationInput) -> dict:
    ret = None
    if inp.returns:
        ret = inp.returns.model_dump(by_alias=True)
    return {
        "holdings": [h.model_dump() for h in inp.holdings],
        "returns": ret,
        "nav_trend_text": inp.nav_trend_text,
        "market_data": inp.market_data,
        "risk_profile": inp.risk_profile,
        "consultation_goals": inp.consultation_goals,
        "fund_mode": inp.fund_mode,
        "funds": [f.model_dump() for f in inp.funds],
    }


async def _chat(system: str, user: dict) -> dict | None:
    if not settings.openai_api_key:
        return None
    url = f"{settings.openai_base_url.rstrip('/')}/chat/completions"
    payload = {
        "model": settings.openai_model,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": json.dumps(user, ensure_ascii=False)},
        ],
        "response_format": {"type": "json_object"},
        "temperature": 0.4,
    }
    headers = {
        "Authorization": f"Bearer {settings.openai_api_key}",
        "Content-Type": "application/json",
    }
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
            content = resp.json()["choices"][0]["message"]["content"]
            return json.loads(content)
    except Exception as e:
        logger.warning("LLM call failed: %s", e)
        return None


def _mock_script(inp: ConsultationInput) -> ScriptOutput:
    holdings = ", ".join(h.name for h in inp.holdings) or "보유 펀드"
    market = inp.market_data or "최근 글로벌 시장은 섹터별 차별화 흐름을 보이고 있습니다"
    nav = inp.nav_trend_text or "기준가는 단기 조정 후 완만한 회복 구간에 있습니다"

    market_summary = enrich_market_summary(
        f"{market}을 바탕으로, 글로벌 성장형·채권형 자산군이 각각 다른 속도로 반응하고 있습니다. "
        "금리·환율 기대가 시장 심리에 영향을 주는 구간으로 이해하시면 됩니다.",
        inp,
    )
    customer_explanation = enrich_customer_explanation(
        f"고객님이 보유하신 {holdings}는 {nav}의 영향을 받고 있습니다. "
        "최근 수익률은 단기 변동 범위 내에서 해석하시는 것이 적절합니다.",
        inp,
    )

    return ScriptOutput(
        market_summary=market_summary,
        customer_explanation=customer_explanation,
        consultation_script=build_goal_consultation_script(inp),
        disclaimer=DISCLAIMER,
    )


def _mock_recommendations(inp: ConsultationInput) -> RecommendationsOutput:
    profile = inp.risk_profile
    candidates = [
        ("글로벌성장형", "주식형", "글로벌 성장·기술 섹터 노출"),
        ("글로벌채권혼합형", "혼합형", "채권·주식 분산으로 변동성 완화"),
        ("아시아배당형", "주식형", "배당·현금흐름 중심"),
    ]
    if profile == "안정형":
        order = [1, 0, 2]
    elif profile == "공격형":
        order = [0, 2, 1]
    else:
        order = [0, 1, 2]

    recs: list[Recommendation] = []
    for i, idx in enumerate(order[:3], start=1):
        name, ftype, summary = candidates[idx]
        recs.append(
            Recommendation(
                rank=i,
                fund_name=name,
                fund_type=ftype,
                summary=summary,
                rationale=[
                    RationaleItem(
                        category="market",
                        text=inp.market_data
                        or "시장 데이터 미제공 — 일반적 시장 맥락 기준",
                    ),
                    RationaleItem(
                        category="profile",
                        text=f"고객 성향({profile})에 맞춘 자산 특성 고려",
                    ),
                    RationaleItem(
                        category="holdings",
                        text="현재 보유 펀드와의 중복·공백을 점검한 참고 후보",
                    ),
                    RationaleItem(
                        category="risk_fit",
                        text="장기 투자 관점에서 리스크·수익 균형 참고",
                    ),
                    RationaleItem(
                        category="caveat",
                        text="환율·금리·섹터 변동에 따라 기준가 변동 가능",
                    ),
                ],
            )
        )
    return RecommendationsOutput(recommendations=recs, disclaimer=DISCLAIMER)


async def generate_script(inp: ConsultationInput) -> ScriptOutput:
    data = await _chat(SCRIPT_SYSTEM, _input_payload(inp))
    if data:
        data.setdefault("disclaimer", DISCLAIMER)
        return ScriptOutput(**data)
    return _mock_script(inp)


async def generate_recommendations(inp: ConsultationInput) -> RecommendationsOutput:
    data = await _chat(REC_SYSTEM, _input_payload(inp))
    if data:
        data.setdefault("disclaimer", DISCLAIMER)
        return RecommendationsOutput(**data)
    return _mock_recommendations(inp)
