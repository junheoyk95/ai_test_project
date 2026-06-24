# AI 펀드추천 어시스턴트 (AI Fund Rcmd Assistant)

변액보험 상담사용 보조 시스템 — 상담 멘트(3단), AI 펀드 추천·근거, 기준가 엑셀(차트), 고객 휴대폰 전송(SMS 링크 stub).

## 기능

- **상담 멘트**: 시장 요약 · 고객 맞춤 · 상담 멘트 (성향·목적 반영)
- **AI 추천**: 최대 3개 + 구조화된 판단 근거
- **엑셀**: 1M/3M/6M 기준가 시트 + 선 그래프 / 추천·근거 4시트
- **전송**: 서명 URL + SMS stub + 이메일 첨부
- **AI 질문**: 생성된 멘트·추천 맥락 기반 Q&A (`POST /api/ask`)

## 빠른 시작

### Backend

```bash
cd backend
python -m venv .venv
.venv\Scripts\activate   # Windows
pip install -r requirements.txt
copy .env.example .env
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

API 문서: http://127.0.0.1:8000/docs

`OPENAI_API_KEY`가 없으면 **Mock 멘트·추천**이 동작합니다.

- 이메일 전송을 위한 SMTP 설정은 `.env`에서 구성해야 합니다.
- Gmail을 사용할 경우 `SMTP_USERNAME`에 Gmail 주소를 입력하고, `SMTP_PASSWORD`에는 앱 비밀번호를 입력하세요.
- Gmail 앱 비밀번호는 2단계 인증이 활성화된 계정에서 생성할 수 있습니다.

### UI (권장 — Node 없이)

서버 실행 후 브라우저에서 **http://127.0.0.1:8000/** 접속 (내장 HTML UI)

### Frontend (선택 — Node.js 필요)

```bash
cd frontend
npm install
npm run dev
```

브라우저: http://localhost:5173

## 면책

모든 출력·엑셀·SMS에 다음 문구가 포함됩니다:

> 본 내용은 일반적인 시장·펀드 설명 및 상담 참고용이며, 투자 권유·수익 보장·매매 지시가 아닙니다. 투자 결정은 고객 본인의 판단과 책임입니다.

## 2차 확장

- 실시간 펀드 기준가 API (`NavProvider`)
- SMS 연동 (무료 Textbelt / Twilio / stub) (`app/services/message_provider.py`)
- 이메일 첨부 발송 (`app/services/email_provider.py`)
- 카카오 알림톡
