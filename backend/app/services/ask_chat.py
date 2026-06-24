"""상담사 Q&A — 생성된 멘트·추천 맥락 기반 설명."""

import json
import logging
import re

import httpx

from app.config import DISCLAIMER, settings
from app.models import AskRequest, AskResponse, ChatMessage

logger = logging.getLogger(__name__)

ASK_DISCLAIMER = (
    "※ 위 설명은 멘트 이해를 돕는 참고용이며, 새로운 투자 권유·수익 보장이 아닙니다."
)

ASK_SYSTEM = """당신은 변액보험 상담사를 돕는 '멘트·추천 해설 도우미'입니다.
상담사가 생성된 시장 요약, 고객 맞춤 설명, 상담 멘트, 펀드 추천·근거를 이해하도록
쉬운 한국어로 설명합니다.

규칙:
- 제공된 context(입력·생성 멘트·추천)만 근거로 답변. 없는 사실·수치 창작 금지.
- 고객에게 그대로 읽을 문장이 필요하면 예시 1~2문장 제시 가능.
- 투자 권유·매매 지시·수익 보장·확정 표현 금지.
- 3~8문장, bullet 가능, 전문 용어는 풀어서 설명.
- 상담사가 이해하기 어려운 부분을 질문했으므로 '왜 이렇게 썼는지' 관점으로 답변."""


def _build_context(req: AskRequest) -> str:
    parts: list[str] = []
    inp = req.consultation_input
    if inp:
        parts.append(
            f"[상담 입력] 성향={inp.risk_profile}, 목적={', '.join(inp.consultation_goals) or '없음'}, "
            f"시장={inp.market_data or '미입력'}, 기준가요약={inp.nav_trend_text or '미입력'}, "
            f"보유={', '.join(h.name for h in inp.holdings) or '미입력'}"
        )
    if req.script:
        s = req.script
        parts.append(
            f"[생성 멘트 ①]\n{s.market_summary}\n\n[②]\n{s.customer_explanation}\n\n[③]\n{s.consultation_script}"
        )
    if req.recommendations and req.recommendations.recommendations:
        lines = ["[AI 추천·근거]"]
        for r in req.recommendations.recommendations:
            lines.append(f"- {r.rank}. {r.fund_name}({r.fund_type}): {r.summary}")
            for item in r.rationale:
                lines.append(f"  · [{item.category}] {item.text}")
        parts.append("\n".join(lines))
    if not parts:
        parts.append("[맥락] 아직 멘트·추천이 생성되지 않았습니다. 일반적인 상담 원칙으로만 답변하세요.")
    return "\n\n".join(parts)


async def _chat_llm(req: AskRequest, context: str) -> str | None:
    if not settings.openai_api_key:
        return None
    messages: list[dict] = [
        {"role": "system", "content": ASK_SYSTEM},
        {
            "role": "user",
            "content": f"아래는 현재 상담 맥락입니다.\n\n{context}",
        },
    ]
    for msg in req.history[-8:]:
        messages.append({"role": msg.role, "content": msg.content})
    messages.append({"role": "user", "content": req.question})

    url = f"{settings.openai_base_url.rstrip('/')}/chat/completions"
    payload = {
        "model": settings.openai_model,
        "messages": messages,
        "temperature": 0.3,
    }
    headers = {
        "Authorization": f"Bearer {settings.openai_api_key}",
        "Content-Type": "application/json",
    }
    try:
        async with httpx.AsyncClient(timeout=60.0) as client:
            resp = await client.post(url, json=payload, headers=headers)
            resp.raise_for_status()
            return resp.json()["choices"][0]["message"]["content"].strip()
    except Exception as e:
        logger.warning("Ask LLM failed: %s", e)
        return None


def _mock_answer(req: AskRequest, context: str) -> str:
    q = req.question.strip()
    script = req.script
    recs = req.recommendations

    if not script and not recs:
        return (
            "먼저 **멘트 생성** 또는 **추천·근거 생성**을 실행해 주세요. "
            "그 결과를 바탕으로 질문하시면, 해당 문장이 왜 나왔는지·고객에게 어떻게 말하면 좋은지 구체적으로 설명해 드립니다."
        )

    parts: list[str] = []

    if re.search(r"쉽게|쉽게\s*설명|풀어|이해", q):
        parts.append(
            "**한 줄 요약:** 시장 흐름을 먼저 짚고 → 고객 보유 펀드에 연결 → 오늘 선택한 상담 목적에 맞는 말을 순서대로 하시면 됩니다."
        )
        if script:
            parts.append(
                f"①은 '{script.market_summary[:80]}…'의 핵심을 전달하는 부분이고, "
                f"②는 고객 보유 펀드에 맞춘 설명, ③은 실제로 말씀하실 상담 멘트입니다."
            )

    if re.search(r"고객|말하면|멘트|뭐라", q) and script:
        parts.append(
            "**고객에게 말할 때 팁:** 어려운 용어 대신 '최근 시장 분위기 → 고객님 펀드에 미친 영향 → 앞으로의 관점' 순으로 30초~1분씩 끊어 말씀하세요."
        )
        snippet = script.consultation_script.split("\n\n")[0][:200]
        parts.append(f"예: 「{snippet}…」처럼 차분한 톤이면 충분합니다.")

    if re.search(r"추천|근거|rationale|왜.*펀드", q) and recs and recs.recommendations:
        r0 = recs.recommendations[0]
        parts.append(
            f"**추천 이해:** 1순위 '{r0.fund_name}'은 {r0.summary}. "
            "판단 근거의 market=시장 맥락, profile=고객 성향, holdings=보유와의 관계, "
            "risk_fit=리스크 적합성, caveat=주의할 점입니다."
        )

    if re.search(r"시장|①|1번", q) and script:
        parts.append(f"**① 시장 요약:** {script.market_summary}")

    if re.search(r"맞춤|②|2번|보유", q) and script:
        parts.append(f"**② 고객 맞춤:** {script.customer_explanation}")

    if re.search(r"상담\s*멘트|③|3번|목적", q) and script:
        parts.append(
            f"**③ 상담 멘트:** 목적별로 [시장설명] 등 태그가 붙은 문장은 선택하신 상담 목적마다 다른 강조점입니다.\n"
            f"{script.consultation_script[:500]}"
        )

    if re.search(r"안정|공격|중립|성향", q):
        profile = (
            req.consultation_input.risk_profile
            if req.consultation_input
            else "중립형"
        )
        parts.append(
            f"현재 고객 성향은 **{profile}**입니다. 멘트는 변동성·분산·장기 관점의 강도가 성향에 맞게 조절되어 있습니다."
        )

    if not parts:
        parts.append(
            f"질문하신 「{q[:100]}」에 대해, 현재 생성된 자료 기준으로 설명드리면:"
        )
        if script:
            parts.append(
                "· ①②③은 각각 시장·고객 펀드·실제 상담 멘트 역할입니다.\n"
                "· 어려운 표현이 있으면 해당 문장을 복사해 다시 질문해 주세요. (예: '평균매입이 뭐예요?')"
            )
        if recs and recs.recommendations:
            parts.append(
                f"· 추천 {len(recs.recommendations)}개는 참고 후보이며, 매수 지시가 아닙니다."
            )

    return "\n\n".join(parts)


async def answer_question(req: AskRequest) -> AskResponse:
    context = _build_context(req)
    text = await _chat_llm(req, context)
    if not text:
        text = _mock_answer(req, context)
    return AskResponse(answer=text, disclaimer=ASK_DISCLAIMER)
