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
from app.services.nav_provider import build_nav_facts, nav_facts_to_text
from app.services.news_provider import fetch_fund_news

logger = logging.getLogger(__name__)

SCRIPT_SYSTEM = """당신은 변액보험 상담사를 돕는 상담 멘트 보조 AI입니다.
투자 권유·매매 지시·수익 보장·확정 수익 표현 금지.
입력 JSON만 사용. 없는 수치 창작 금지.
입력의 nav_facts는 각 펀드의 실제 기준가 데이터로 계산된 1M/3M/6M 변동률입니다.
펀드의 기준가·수익률을 언급할 때는 market_data·nav_trend_text 같은 정성적 설명이 아니라
반드시 nav_facts의 수치(기간, %, 방향)를 우선 근거로 사용하세요. nav_facts에 없는 수치는 만들지 마세요.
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
출력 JSON: recommendations[{rank,fund_name,fund_type,summary,rationale[{category,text,source_url}]}], disclaimer.
category: market|profile|holdings|risk_fit|caveat|news. caveat 최소 1개.
각 rationale.text는 구체적이고 설득력 있게 작성하세요(예: profile은 고객 성향과 해당 fund_type의
특성을 연결, holdings는 보유 펀드 비중과의 분산 효과를 언급, risk_fit은 해당 자산군의 일반적
리스크·수익 특성을 설명).
category가 news인 항목은 입력에 실제 기사 정보(news_facts)가 제공된 경우에만 그 제목·출처를
그대로 인용하세요. 입력에 없는 기사·통계는 절대 만들어내지 마세요."""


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
        "nav_facts": build_nav_facts(inp),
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
    nav_facts = build_nav_facts(inp)
    nav_text = nav_facts_to_text(nav_facts)

    market_summary = enrich_market_summary(
        f"{market}을 바탕으로, 글로벌 성장형·채권형 자산군이 각각 다른 속도로 반응하고 있습니다. "
        "금리·환율 기대가 시장 심리에 영향을 주는 구간으로 이해하시면 됩니다.",
        inp,
    )

    if nav_text:
        nav_sentence = f"실제 기준가 기준으로 {nav_text}의 흐름을 보이고 있습니다."
    else:
        nav_sentence = (inp.nav_trend_text or "기준가는 단기 조정 후 완만한 회복 구간에 있습니다") + "."

    customer_explanation = enrich_customer_explanation(
        f"고객님이 보유하신 {holdings}는 {nav_sentence} "
        "최근 수익률은 단기 변동 범위 내에서 해석하시는 것이 적절합니다.",
        inp,
    )

    return ScriptOutput(
        market_summary=market_summary,
        customer_explanation=customer_explanation,
        consultation_script=build_goal_consultation_script(inp),
        disclaimer=DISCLAIMER,
    )


FUND_TYPE_RISK_TEXT: dict[str, str] = {
    "주식형": "주식형은 단기 변동성이 크지만 장기 성장 잠재력이 높아, 투자 기간이 충분할 때 리스크 대비 기대 수익이 유리한 자산군입니다.",
    "혼합형": "혼합형은 주식·채권을 함께 담아 단일 자산군보다 변동성이 완화되는 구조로, 중립적인 리스크 선호에 적합합니다.",
    "채권형": "채권형은 변동성이 낮은 대신 기대수익률도 낮아, 안정성을 우선하는 자금 비중에 적합합니다.",
    "머니마켓": "머니마켓은 변동성이 매우 낮아 단기 대기자금 성격에 적합하나 장기 수익 기대는 제한적입니다.",
}

FUND_TYPE_CAVEAT_TEXT: dict[str, str] = {
    "주식형": "주식시장 급락이나 환율 변동 시 단기간 큰 폭의 기준가 하락이 발생할 수 있습니다.",
    "혼합형": "채권을 일부 포함해도 주식 비중에 따른 변동은 남아 있으며, 금리 변화에도 영향을 받습니다.",
    "채권형": "금리 상승기에는 채권 가격 하락으로 기준가가 떨어질 수 있습니다.",
    "머니마켓": "수익률이 매우 낮아 인플레이션을 고려하면 실질 수익이 낮을 수 있습니다.",
}

PROFILE_FIT_TEXT: dict[tuple[str, str], str] = {
    ("안정형", "주식형"): "안정형 고객에게는 비중을 보수적으로 가져가야 하는 자산이나, 전체 포트폴리오의 일부 성장 동력으로 소액 편입을 검토할 수 있습니다.",
    ("안정형", "혼합형"): "안정형 고객이 추구하는 변동성 완화 목표에 부합하는 자산 구성입니다.",
    ("안정형", "채권형"): "안정형 고객의 핵심 자산으로 우선 검토할 만한 안정적 구성입니다.",
    ("안정형", "머니마켓"): "안정형 고객의 단기 대기자금 운용처로 적합합니다.",
    ("중립형", "주식형"): "중립형 고객에게는 성장과 안정의 균형을 위해 포트폴리오의 일부 비중으로 적합합니다.",
    ("중립형", "혼합형"): "중립형 고객의 기본 자산배분 전략에 부합하는 구성입니다.",
    ("중립형", "채권형"): "중립형 고객의 변동성 완화용 비중으로 적합합니다.",
    ("공격형", "주식형"): "공격형 고객의 성장 추구 목표에 부합하는 핵심 후보입니다.",
    ("공격형", "혼합형"): "공격형 고객에게는 일부 안전판 역할로 보조적으로 검토할 자산입니다.",
    ("공격형", "채권형"): "공격형 고객에게는 비중을 낮게 가져가는 안전판 정도로 검토 가능합니다.",
}


async def _mock_recommendations(inp: ConsultationInput) -> RecommendationsOutput:
    profile = inp.risk_profile
    nav_text = nav_facts_to_text(build_nav_facts(inp))
    market_text = (
        f"보유 펀드 실제 기준가 변동: {nav_text}" if nav_text else None
    ) or inp.market_data or "시장 데이터 미제공 — 일반적 시장 맥락 기준"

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

    weight_by_type: dict[str, float] = {}
    total_weight = 0.0
    for h in inp.holdings:
        w = h.weight_pct or 0.0
        weight_by_type[h.type] = weight_by_type.get(h.type, 0.0) + w
        total_weight += w

    recs: list[Recommendation] = []
    for i, idx in enumerate(order[:3], start=1):
        name, ftype, summary = candidates[idx]

        profile_text = PROFILE_FIT_TEXT.get(
            (profile, ftype), f"고객 성향({profile})에 맞춘 {ftype} 자산 특성을 고려했습니다."
        )

        existing_weight = weight_by_type.get(ftype, 0.0)
        if total_weight > 0:
            holdings_text = (
                f"현재 보유 펀드 중 {ftype} 비중은 {existing_weight:.0f}%p(총 {total_weight:.0f}%p 중)입니다. "
                + (
                    "기존 비중이 낮아 분산 효과를 기대할 수 있는 후보입니다."
                    if existing_weight < total_weight / 2
                    else "기존 비중이 이미 높은 편이라 중복 편입 여부를 신중히 검토해야 합니다."
                )
            )
        else:
            holdings_text = "현재 보유 펀드 정보가 없어 일반적인 분산 기준으로 검토한 후보입니다."

        risk_fit_text = FUND_TYPE_RISK_TEXT.get(
            ftype, "장기 투자 관점에서 해당 자산군의 리스크·수익 균형을 참고하세요."
        )
        caveat_text = FUND_TYPE_CAVEAT_TEXT.get(
            ftype, "환율·금리·섹터 변동에 따라 기준가가 변동할 수 있습니다."
        )

        rationale = [
            RationaleItem(category="market", text=market_text),
            RationaleItem(category="profile", text=profile_text),
            RationaleItem(category="holdings", text=holdings_text),
            RationaleItem(category="risk_fit", text=risk_fit_text),
            RationaleItem(category="caveat", text=caveat_text),
        ]

        for article in await fetch_fund_news(name, ftype):
            citation = article["title"] + (f" ({article['source']})" if article.get("source") else "")
            rationale.append(
                RationaleItem(category="news", text=citation, source_url=article.get("url", ""))
            )

        recs.append(
            Recommendation(rank=i, fund_name=name, fund_type=ftype, summary=summary, rationale=rationale)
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
    return await _mock_recommendations(inp)
