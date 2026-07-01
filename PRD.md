# PRD — AI 펀드 추천 어시스턴트 (AIFundRcmdAssistant)

> 작성일: 2026-07-01  
> 상태: 초안 (Draft)

---

## 1. 개요 (Overview)

### 1.1 제품 한 줄 정의
변액보험 상담사가 고객에게 **규정 준수 기반의 맞춤형 펀드 추천 및 상담 자료**를 AI로 즉시 생성·전달할 수 있는 상담 지원 시스템.

### 1.2 배경 및 문제 정의

| 현재 문제 | 영향 |
|-----------|------|
| 상담사가 시장 동향 파악 → 고객 상황 분석 → 스크립트 작성까지 수작업으로 수행 | 상담 준비에 과도한 시간 소요 |
| 상담 자료의 품질이 상담사 개인 역량에 좌우됨 | 서비스 품질 편차 발생 |
| 금융 규정(수익 보장 금지 등) 준수 여부를 매번 수작업 확인 | 컴플라이언스 리스크 |
| 고객 맞춤 Excel 자료 제작에 수십 분 소요 | 높은 운영 비용 |

### 1.3 목표
- 상담 준비 시간을 **10분 이내**로 단축
- 생성된 모든 콘텐츠에 **법적 고지 및 컴플라이언스 문구 자동 포함**
- **상담사 1인이 더 많은 고객을 커버**할 수 있도록 생산성 향상
- 고객에게 전달 가능한 **전문적인 Excel 보고서**를 자동 생성

---

## 2. 사용자 (Users)

### 2.1 주요 사용자 (Primary)
**변액보험 상담사 (Financial Advisor)**
- 보험사 소속 또는 독립 상담사
- 고객 포트폴리오를 관리하며 주기적으로 상담/리밸런싱 제안
- 시장 상황 요약, 펀드 추천 근거, 고객 전달 자료 생성이 주요 업무

### 2.2 간접 사용자 (Secondary)
**보험사 매니저/컴플라이언스 담당자**
- 상담사가 생성한 자료의 법적 준수 여부 감독
- 표준화된 자료 형식 유지 필요

**고객 (End-User)**
- AI와 직접 상호작용하지 않음
- SMS/이메일로 Excel 자료를 수신하여 상담 자료로 활용

---

## 3. 사용 시나리오 (User Journeys)

### 시나리오 A — 정기 상담 준비
1. 상담사가 증권번호 입력 → 고객 보유 펀드·수익률·위험 성향 자동 로드
2. 현재 시장 상황 입력 + 상담 목표 선택 (시장설명/리밸런싱 등)
3. AI가 3단계 상담 스크립트 생성 (1~2분 이내)
4. AI가 펀드 추천 3종 + 추천 근거 생성
5. Excel 2종 (NAV 추세 차트, 추천 근거) 자동 생성
6. SMS 또는 이메일로 고객에게 자료 전송

### 시나리오 B — 고객 문의 대응
1. 고객이 보유 펀드 수익률 하락에 대해 문의
2. 상담사가 AI Q&A 기능으로 스크립트 내용 관련 질문 입력
3. AI가 기존 생성된 스크립트·추천 내용 기반으로 설명 제공
4. 상담사가 해당 내용을 참고해 고객 응대

---

## 4. 기능 요구사항 (Functional Requirements)

### 4.1 고객 조회 (Customer Lookup)

| ID | 요구사항 | 우선순위 |
|----|----------|----------|
| FR-01 | 증권번호 입력으로 고객 프로필(보유 펀드, 수익률, 위험 성향) 조회 | P0 |
| FR-02 | 보유 펀드별 1M/3M/6M/1Y 수익률 표시 | P0 |
| FR-03 | 고객 위험 성향 표시 (안정형/중립형/공격형) | P0 |
| FR-04 | NAV 기준가 추세 차트 표시 (주간/월간 토글) | P1 |
| FR-05 | 수익률 바 차트 시각화 | P1 |

### 4.2 상담 스크립트 생성 (Script Generation)

| ID | 요구사항 | 우선순위 |
|----|----------|----------|
| FR-06 | 상담 목표 선택 (시장설명/펀드흐름/불안완화/리밸런싱/장기투자유도) | P0 |
| FR-07 | AI 기반 3단계 스크립트 생성 (시장요약/고객설명/상담스크립트) | P0 |
| FR-08 | 스크립트에 목표 태그 자동 삽입 [시장설명], [리밸런싱] 등 | P1 |
| FR-09 | 실제 NAV 변동률 수치를 스크립트에 포함 (수치 근거 확보) | P0 |
| FR-10 | 수익 보장 문구·매수 압박 문구 생성 금지 (AI 시스템 프롬프트 적용) | P0 |
| FR-11 | OpenAI API 미설정 시 목표 기반 템플릿 fallback 제공 | P1 |

### 4.3 펀드 추천 (Fund Recommendations)

| ID | 요구사항 | 우선순위 |
|----|----------|----------|
| FR-12 | 최대 3종 펀드 추천 (순위 포함) | P0 |
| FR-13 | 추천 근거 6개 카테고리 제공 (시장/프로필/보유현황/위험적합성/유의사항/뉴스) | P0 |
| FR-14 | 구글 뉴스 RSS로 관련 뉴스 2건 실시간 연동 | P1 |
| FR-15 | 지정 펀드 모드 / AI 추천 모드 선택 가능 | P1 |
| FR-16 | 펀드 유형 표시 (주식형/혼합형/채권형/머니마켓) | P0 |

### 4.4 Excel 내보내기 (Export)

| ID | 요구사항 | 우선순위 |
|----|----------|----------|
| FR-17 | NAV 추세 Excel 생성 (1M/3M/6M 시트 + 꺾은선 차트) | P0 |
| FR-18 | 추천 근거 Excel 생성 (추천요약/상세근거/뉴스링크/입력요약/고지사항 시트) | P0 |
| FR-19 | 생성 파일 72시간 만료 토큰 기반 다운로드 URL 제공 | P0 |
| FR-20 | 직접 스트리밍 다운로드 엔드포인트 제공 | P1 |

### 4.5 고객 전달 (Customer Delivery)

| ID | 요구사항 | 우선순위 |
|----|----------|----------|
| FR-21 | SMS로 다운로드 링크 전송 (Textbelt/Twilio 지원) | P0 |
| FR-22 | 이메일로 Excel 첨부 파일 전송 (SMTP/Gmail 지원) | P0 |
| FR-23 | 수동 공유용 URL 생성 (manual_share) | P1 |
| FR-24 | 전화번호 마스킹 표시 (010-****-1234) | P0 |
| FR-25 | 동일 번호 60초 재전송 방지 (rate limit) | P1 |
| FR-26 | 전송 이력 로그 기록 (JSONL, PII 해시 처리) | P1 |

### 4.6 AI Q&A 헬퍼

| ID | 요구사항 | 우선순위 |
|----|----------|----------|
| FR-27 | 생성된 스크립트·추천 내용 기반 Q&A 지원 | P1 |
| FR-28 | 다회 대화 맥락 유지 (multi-turn) | P1 |
| FR-29 | 새 추천 생성 금지 (설명 전용) | P0 |

---

## 5. 비기능 요구사항 (Non-Functional Requirements)

### 5.1 성능
- 스크립트 생성: **30초 이내** (OpenAI API 응답 포함)
- Excel 생성: **10초 이내**
- 고객 조회: **2초 이내**

### 5.2 가용성 / 안정성
- OpenAI API 장애 시 fallback mock 응답으로 **무중단 서비스**
- 파일 스토리지 실패 시 직접 다운로드 스트림으로 대체

### 5.3 보안
- 전화번호 SHA-256 해시로 로그 저장 (PII 비노출)
- 파일 다운로드: UUID + 토큰 기반 인증
- SMTP 자격증명 환경변수 분리
- 생성 콘텐츠에 수익 보장/매수 압박 문구 생성 시스템적 차단

### 5.4 컴플라이언스
- 모든 출력물에 **법적 고지 문구 (disclaimer) 자동 포함**
- 스크립트·추천에 이익 보장 표현 금지
- 입력된 사실(NAV, 수익률)만 근거로 사용, AI 할루시네이션 최소화

### 5.5 확장성
- NAV 공급원 교체 가능 (인터페이스 추상화: `NavProvider`)
- SMS 게이트웨이 교체 가능 (Textbelt → Twilio → 카카오알림톡)
- LLM 모델 환경변수로 교체 가능 (`OPENAI_MODEL`)
- 데이터 저장: 경량 SQLite DB (`backend/db.sqlite3`) 기반으로 고객·펀드·NAV 데이터를 로컬 저장

---

## 6. API 설계 (API Design)

| 엔드포인트 | 메서드 | 기능 |
|-----------|--------|------|
| `/api/health` | GET | 서버 상태 + LLM 설정 확인 |
| `/api/customer/query` | POST | 증권번호로 고객 조회 |
| `/api/customer/list-sec-numbers` | GET | 데모 고객 목록 |
| `/api/funds` | GET | 펀드 목록 |
| `/api/nav-series` | GET | 펀드별 NAV 시계열 |
| `/api/generate/script` | POST | AI 상담 스크립트 생성 |
| `/api/generate/recommendations` | POST | AI 펀드 추천 생성 |
| `/api/ask` | POST | Q&A 헬퍼 |
| `/api/export/nav-trend` | POST | NAV 추세 Excel 저장 |
| `/api/export/nav-trend/download` | POST | NAV 추세 Excel 직접 다운로드 |
| `/api/export/recommendation-rationale` | POST | 추천 근거 Excel 저장 |
| `/api/export/recommendation-rationale/download` | POST | 추천 근거 Excel 직접 다운로드 |
| `/api/files/{file_id}` | GET | 토큰 기반 파일 다운로드 |
| `/api/send-to-customer` | POST | SMS/이메일/수동 전달 |
| `/api/disclaimer` | GET | 법적 고지 문구 |

---

## 7. 데이터 모델 (Data Models)

### 주요 입력: `ConsultationInput`
```
holdings[]          — 보유 펀드 목록 (이름, 유형, 비중)
returns             — 집계 수익률 (1M/3M/6M/1Y)
nav_trend_text      — NAV 추세 정성 요약
market_data         — 시장 현황 텍스트
risk_profile        — 안정형 | 중립형 | 공격형
consultation_goals  — 선택된 상담 목표 목록
fund_mode           — specified | recommended
funds[]             — 추천 대상 펀드
nav_periods         — ["1M", "3M", "6M"]
nav_series          — 펀드별 NAV 시계열 데이터
customer_phone      — 고객 전화번호
send_channel        — sms_link | email | manual_share
```

### 주요 출력
| 모델 | 필드 |
|------|------|
| `ScriptOutput` | market_summary, customer_explanation, consultation_script, disclaimer |
| `RecommendationsOutput` | recommendations[], disclaimer |
| `FileMeta` | file_id, filename, download_url, expires_at |
| `AskResponse` | answer, disclaimer |

---

## 8. 기술 스택 (Tech Stack)

| 레이어 | 기술 |
|--------|------|
| 백엔드 프레임워크 | FastAPI 0.115.6 + Uvicorn |
| 데이터베이스 | SQLite (`backend/db.sqlite3`) |
| AI | OpenAI API (gpt-4o-mini), fallback mock |
| 데이터 직렬화 | Pydantic v2 |
| Excel 생성 | openpyxl |
| HTTP 클라이언트 | httpx (async) |
| SMS | Textbelt / Twilio |
| 이메일 | SMTP (Gmail TLS 지원) |
| 뉴스 | Google News RSS |
| 파일 스토리지 | 로컬 파일시스템 + JSON 메타데이터 |
| 프론트엔드 | 내장 HTML5 SPA (Vanilla JS, SVG 차트) |

---

## 9. 환경 설정 (Configuration)

```env
# LLM
OPENAI_API_KEY=
OPENAI_BASE_URL=https://api.openai.com/v1
OPENAI_MODEL=gpt-4o-mini

# SMS
SMS_PROVIDER=textbelt          # textbelt | twilio
TEXTBELT_API_KEY=textbelt
TWILIO_ACCOUNT_SID=
TWILIO_AUTH_TOKEN=
TWILIO_FROM_NUMBER=

# Email
SMTP_HOST=smtp.gmail.com
SMTP_PORT=587
SMTP_USERNAME=
SMTP_PASSWORD=                 # Gmail 앱 비밀번호
SMTP_FROM_EMAIL=
SMTP_USE_TLS=true

# 서버
BASE_URL=http://localhost:8000
LINK_EXPIRE_HOURS=72
CORS_ORIGINS=http://localhost:5173
```

---

## 10. 현재 한계 및 향후 개선사항 (Known Gaps & Roadmap)

| 항목 | 현황 | 개선 방향 |
|------|------|-----------|
| 고객 데이터 | 하드코딩 5건 데모 데이터 | 실제 보험사 DB/API 연동 |
| NAV 데이터 | 샘플 JSON + 절차적 생성 | 실시간 NAV API 연동 |
| SMS 채널 | Textbelt(글로벌) / Twilio | 카카오알림톡, 네이버클라우드 지원 |
| 파일 스토리지 | 로컬 파일시스템 | S3 / Azure Blob 등 오브젝트 스토리지 |
| 인증 | 없음 | 상담사 로그인 / 권한 관리 |
| 감사 로그 | JSONL 로컬 | 중앙 집중식 감사 로그 시스템 |
| 다국어 | 한국어 전용 | 영어 등 다국어 확장 |

---

## 11. 성공 지표 (Success Metrics)

| 지표 | 목표 |
|------|------|
| 상담 준비 시간 | 기존 대비 70% 이상 단축 (→ 10분 이내) |
| 스크립트 생성 성공률 | 99% 이상 (fallback 포함) |
| 컴플라이언스 위반 건수 | 0건 (금지 문구 시스템 차단) |
| 고객 자료 전달 성공률 | SMS 95% / 이메일 99% |
| 상담사 만족도 | 4.0/5.0 이상 |

---

## 12. 릴리즈 범위 (In Scope / Out of Scope)

### In Scope (현재 구현)
- 고객 조회 (데모 데이터)
- AI 상담 스크립트 생성
- AI 펀드 추천 + 뉴스 연동
- NAV 추세 Excel + 추천 근거 Excel 생성
- SMS/이메일/수동 고객 전달
- AI Q&A 헬퍼

### Out of Scope (현재 미구현)
- 실제 고객 DB 연동
- 실시간 NAV API 연동
- 상담사 인증/권한 시스템
- 카카오알림톡
- 모바일 앱
- 관리자 대시보드
