"""상담 목적별 멘트 조각 (Mock·프롬프트 보조)."""

from app.models import ConsultationInput

GOAL_SCRIPT: dict[str, dict[str, str]] = {
    "시장설명": {
        "안정형": "고객님, 최근 시장 흐름은 글로벌 경기와 금리 기대가 자산군별로 다르게 반영되고 있습니다. 단기 등락보다는 현재 방향성과 중장기 전망을 중심으로 설명드리겠습니다.",
        "중립형": "고객님, 현재 시장은 단기 이슈와 중장기 추세가 함께 움직이고 있습니다. 투자 기간을 고려해 시장 변화를 해석하는 것이 중요합니다.",
        "공격형": "고객님, 성장과 기술 섹터가 주도하는 흐름이 나타나고 있습니다. 기회 요인과 함께 변동성도 함께 참고하시면 좋겠습니다.",
    },
    "펀드흐름": {
        "안정형": "현재 보유하신 펀드는 단기 등락이 있으나 중기 방향은 분산과 안정성에 초점을 맞추고 있습니다. 이런 점을 기준으로 설명드릴 수 있습니다.",
        "중립형": "고객님이 보유하신 펀드는 시장 요인에 따라 어떤 영향을 받는지 쉽게 정리해 드리겠습니다. 주요 수익률 흐름과 테마를 연결해 설명드리는 방식입니다.",
        "공격형": "고객님, 보유하신 펀드 흐름은 성장·지역 테마와 밀접하게 연결되어 있습니다. 현재 피드백 드리는 부분은 장기 관점에서의 대응입니다.",
    },
    "불안완화": {
        "안정형": "고객님, 단기 하락이 있어도 목표와 기간을 먼저 확인하는 것이 중요합니다. 지금 상황이 즉시 판단해야 할 상태인지 차분히 짚어드리겠습니다.",
        "중립형": "고객님, 시장과 펀드의 변동은 정상 범위일 수 있습니다. 무리한 조기 환매보다는 전체 포트폴리오를 고려하는 편이 좋습니다.",
        "공격형": "고객님, 변동성이 있음을 인정하면서도 투자 기간 안에서 감내 가능한 범위인지 함께 점검해 보겠습니다.",
    },
    "리밸런싱": {
        "안정형": "고객님, 현재 포트폴리오 비중을 점검하고 분산을 유지하는 방식으로 조정하는 것이 도움이 될 수 있습니다. 급격한 변화보다는 안정적인 접근을 권해드립니다.",
        "중립형": "고객님, 목표 비중 대비 현재 편차를 함께 확인하시고 점진적으로 조정하는 방향이 좋습니다. 한 번에 크게 바꾸기보다 단계적으로 검토하는 것이 안전합니다.",
        "공격형": "고객님, 성장 비중을 유지하면서도 단계적으로 보완하는 리밸런싱을 검토하시면 좋겠습니다. 한 번에 크게 바꾸기보다는 신중히 접근하는 편이 좋습니다.",
    },
    "장기투자유도": {
        "안정형": "고객님, 장기 적립과 분산 투자 관점에서는 시간이 리스크를 줄여줄 수 있습니다. 이런 부분을 중심으로 안정적인 관점을 전달드릴게요.",
        "중립형": "고객님, 평균매입과 복리 효과는 단기 성과보다 기간이 길수록 의미가 커집니다. 장기 관점에서 꾸준히 이어가는 것이 유리할 수 있습니다.",
        "공격형": "고객님, 성장 구간에서는 장기 보유와 추가 적립이 유리할 수 있습니다. 다만 여유 자금과 기간을 함께 고려하는 것이 중요합니다.",
    },
}

GOAL_MARKET_HINT: dict[str, str] = {
    "시장설명": "상담에서는 최근 시장 환경을 먼저 짚고 보유 펀드로 연결하시면 흐름이 자연스럽습니다.",
}

GOAL_CUSTOMER_HINT: dict[str, str] = {
    "펀드흐름": "보유 펀드의 최근 기준가·수익률 흐름을 시장 맥락과 연결해 설명하시면 좋습니다.",
}


def build_goal_consultation_script(inp: ConsultationInput) -> str:
    """선택된 상담 목적마다 문장을 생성해 ③ 상담 멘트에 반영."""
    goals = inp.consultation_goals or ["장기투자유도"]
    profile = inp.risk_profile
    lines: list[str] = []

    for goal in goals:
        by_profile = GOAL_SCRIPT.get(goal, {})
        line = by_profile.get(profile) or by_profile.get("중립형")
        if line:
            lines.append(f"[{goal}] {line}")

    if not lines:
        lines.append(
            "[장기투자유도] 장기 적립 관점에서 시간 분산 투자(평균매입) 효과를 기대할 수 있다고 안내해 주세요."
        )

    intro = (
        "오늘 선택하신 상담 목적에 맞춰 아래 순서로 말씀드리시면 됩니다. "
        f"(목적: {', '.join(goals)})"
    )
    return intro + "\n\n" + "\n\n".join(lines)


def enrich_market_summary(base: str, inp: ConsultationInput) -> str:
    if "시장설명" in inp.consultation_goals:
        hint = GOAL_MARKET_HINT["시장설명"]
        if hint not in base:
            return base + " " + hint
    return base


def enrich_customer_explanation(base: str, inp: ConsultationInput) -> str:
    if "펀드흐름" in inp.consultation_goals:
        hint = GOAL_CUSTOMER_HINT["펀드흐름"]
        if hint not in base:
            return base + " " + hint
    return base
