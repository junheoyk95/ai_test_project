from typing import Literal

from pydantic import BaseModel, Field

RiskProfile = Literal["안정형", "중립형", "공격형"]
FundMode = Literal["specified", "recommended"]
SendChannel = Literal["sms_link", "manual_share", "email"]
NavPeriod = Literal["1M", "3M", "6M"]
ConsultationGoal = Literal[
    "시장설명", "펀드흐름", "불안완화", "리밸런싱", "장기투자유도"
]
RationaleCategory = Literal[
    "market", "profile", "holdings", "risk_fit", "caveat", "news"
]


class FundItem(BaseModel):
    code: str = ""
    name: str


class NavPoint(BaseModel):
    date: str
    nav: float
    daily_return_pct: float | None = None


class ReturnsData(BaseModel):
    m1: float | None = Field(None, alias="1m")
    m3: float | None = Field(None, alias="3m")
    m6: float | None = Field(None, alias="6m")
    y1: float | None = Field(None, alias="1y")

    model_config = {"populate_by_name": True}


class Holding(BaseModel):
    name: str
    type: str = ""
    weight_pct: float | None = None
    returns: ReturnsData | None = None


class ConsultationInput(BaseModel):
    holdings: list[Holding] = Field(default_factory=list)
    returns: ReturnsData | None = None
    nav_trend_text: str = ""
    market_data: str = ""
    risk_profile: RiskProfile = "중립형"
    consultation_goals: list[ConsultationGoal] = Field(default_factory=list)
    fund_mode: FundMode = "specified"
    funds: list[FundItem] = Field(default_factory=list)
    nav_periods: list[NavPeriod] = Field(default_factory=lambda: ["1M", "3M", "6M"])
    nav_series: dict[str, list[NavPoint]] = Field(default_factory=dict)
    customer_phone: str = ""
    send_channel: SendChannel = "sms_link"


class ScriptOutput(BaseModel):
    market_summary: str
    customer_explanation: str
    consultation_script: str
    disclaimer: str


class RationaleItem(BaseModel):
    category: RationaleCategory
    text: str
    source_url: str = ""


class Recommendation(BaseModel):
    rank: int
    fund_name: str
    fund_type: str
    summary: str
    rationale: list[RationaleItem]


class RecommendationsOutput(BaseModel):
    recommendations: list[Recommendation]
    disclaimer: str


class FileMeta(BaseModel):
    file_id: str
    filename: str
    download_url: str
    expires_at: str


class SendRequest(BaseModel):
    customer_phone: str = ""
    customer_email: str = ""
    file_ids: list[str] = Field(default_factory=list)
    send_channel: SendChannel = "sms_link"
    consultation_input: ConsultationInput | None = None


class SendResponse(BaseModel):
    success: bool
    message: str
    urls: list[str] = Field(default_factory=list)
    message_id: str | None = None
    phone_masked: str = ""


class ChatMessage(BaseModel):
    role: Literal["user", "assistant"]
    content: str


class AskRequest(BaseModel):
    question: str = Field(..., min_length=1, max_length=2000)
    consultation_input: ConsultationInput | None = None
    script: ScriptOutput | None = None
    recommendations: RecommendationsOutput | None = None
    history: list[ChatMessage] = Field(default_factory=list, max_length=20)


class AskResponse(BaseModel):
    answer: str
    disclaimer: str


class CustomerInfo(BaseModel):
    sec_number: str
    name: str
    holdings: list[Holding]
    returns: ReturnsData | None = None
    nav_trend_text: str
    market_data: str
    risk_profile: RiskProfile
    contact_phone: str = ""
    contact_email: str = ""


class CustomerQueryRequest(BaseModel):
    sec_number: str = Field(..., min_length=1, max_length=50)


class CustomerQueryResponse(BaseModel):
    customer: CustomerInfo
