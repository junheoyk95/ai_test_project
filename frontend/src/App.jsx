import { useEffect, useState } from "react";
import { get, post, buildPayload, downloadBlob } from "./api";

const DISCLAIMER =
  "본 내용은 일반적인 시장·펀드 설명 및 상담 참고용이며, 투자 권유·수익 보장·매매 지시가 아닙니다. 투자 결정은 고객 본인의 판단과 책임입니다.";

const GOALS = [
  "시장설명",
  "펀드흐름",
  "불안완화",
  "리밸런싱",
  "장기투자유도",
];

const PERIODS = ["1M", "3M", "6M"];

const TONE_HINT = {
  안정형: "변동성 완화·자산 분산·장기 유지 톤",
  중립형: "균형·목표·기간 재확인 톤",
  공격형: "성장·장기 관점 (무모한 표현 없음)",
};

const initialState = {
  holdings: [
    {
      name: "글로벌성장형",
      type: "주식형",
      weight_pct: 40,
      returns: { "1m": -1.2, "3m": -2.0, "6m": 3.5, "1y": 8.2 },
    },
    {
      name: "안정채권혼합",
      type: "혼합형",
      weight_pct: 35,
      returns: { "1m": 0.2, "3m": 0.5, "6m": 1.1, "1y": 2.8 },
    },
    {
      name: "글로벌밸류형",
      type: "주식형",
      weight_pct: 25,
      returns: { "1m": 0.8, "3m": 1.9, "6m": 4.2, "1y": 9.0 },
    },
  ],
  returns: { "1m": -1.2, "3m": -2.0, "6m": 3.5, "1y": 8.2 },
  navTrendText: "2월 중순 저점 이후 3월 소폭 반등",
  marketData: "미국 기술주 반등, 금리 안정 기대",
  riskProfile: "안정형",
  goals: ["불안완화", "장기투자유도"],
  fundMode: "specified",
  funds: [{ code: "", name: "글로벌성장형" }],
  navPeriods: ["1M", "3M", "6M"],
  navSeries: {},
  phone: "01012345678",
  customer_email: "sos100izt@gmail.com",
  sendChannel: "email",
};

export default function App() {
  const [state, setState] = useState(initialState);
  const [script, setScript] = useState(null);
  const [recs, setRecs] = useState(null);
  const [fileIds, setFileIds] = useState([]);
  const [shareUrls, setShareUrls] = useState([]);
  const [loading, setLoading] = useState("");
  const [status, setStatus] = useState("");
  const [showModal, setShowModal] = useState(false);
  const [chatHistory, setChatHistory] = useState([]);
  const [askInput, setAskInput] = useState("");
  const [askLoading, setAskLoading] = useState(false);
  const [secNumber, setSecNumber] = useState("");
  const [customerLoading, setCustomerLoading] = useState(false);
  const [sampleSecNumbers, setSampleSecNumbers] = useState([]);
  const [navPoints, setNavPoints] = useState([]);
  const [selectedHoldingIndex, setSelectedHoldingIndex] = useState(0);
  const [navFrequency, setNavFrequency] = useState("daily");

  const payload = () => buildPayload(state);

  const updateHolding = (index, key, value) => {
    setState((s) => {
      const next = [...s.holdings];
      next[index] = { ...next[index], [key]: value };
      return { ...s, holdings: next };
    });
  };

  const updateHoldingReturn = (index, period, value) => {
    setState((s) => {
      const next = [...s.holdings];
      const current = next[index] || {};
      next[index] = {
        ...current,
        returns: {
          ...(current.returns || {}),
          [period]: value === "" ? null : +value,
        },
      };
      return { ...s, holdings: next };
    });
  };

  const addHolding = () => {
    setState((s) => {
      if (s.holdings.length >= 3) return s;
      return {
        ...s,
        holdings: [
          ...s.holdings,
          {
            name: "",
            type: "",
            weight_pct: 0,
            returns: { "1m": null, "3m": null, "6m": null, "1y": null },
          },
        ],
      };
    });
  };

  const removeHolding = (index) => {
    setState((s) => ({
      ...s,
      holdings: s.holdings.filter((_, i) => i !== index),
    }));
  };

  const getReturnBarWidth = (value) => {
    if (value == null) return 0;
    return Math.min(Math.abs(value) * 6, 100);
  };

  const renderFundChart = (holding) => {
    const periods = ["1m", "3m", "6m", "1y"];
    return (
      <div className="fund-chart">
        {periods.map((period) => {
          const value = holding.returns?.[period];
          const width = getReturnBarWidth(value);
          const positive = value != null && value >= 0;
          return (
            <div className="fund-chart-row" key={period}>
              <span className="fund-chart-label">{period.toUpperCase()}</span>
              <div className="fund-chart-track">
                <div
                  className={`fund-chart-fill ${positive ? "up" : "down"}`}
                  style={{ width: `${width}%` }}
                />
              </div>
              <span className="fund-chart-value">
                {value == null ? "-" : `${value > 0 ? "+" : ""}${value}%`}
              </span>
            </div>
          );
        })}
      </div>
    );
  };

  const QUICK_ASKS = [
    "생성된 상담 멘트를 쉽게 설명해 주세요",
    "고객에게 실제로 어떻게 말하면 좋을까요?",
    "추천 펀드와 판단 근거가 무슨 뜻인가요?",
    "③ 상담 멘트에 붙은 [목적] 태그는 무엇인가요?",
  ];

  const askAi = async (questionText) => {
    const q = (questionText ?? askInput).trim();
    if (!q) {
      setStatus("질문을 입력하세요.");
      return;
    }
    setAskLoading(true);
    const userMsg = { role: "user", content: q };
    setChatHistory((h) => [...h, userMsg]);
    setAskInput("");
    try {
      const res = await post("/api/ask", {
        question: q,
        consultation_input: payload(),
        script,
        recommendations: recs,
        history: chatHistory,
      });
      const answer = res.disclaimer
        ? `${res.answer}\n\n${res.disclaimer}`
        : res.answer;
      setChatHistory((h) => [...h, { role: "assistant", content: answer }]);
      setStatus("답변 완료", true);
    } catch (e) {
      setChatHistory((h) => h.slice(0, -1));
      setStatus(e.message || "질문 처리 실패");
    } finally {
      setAskLoading(false);
    }
  };

  const set = (key, val) => setState((s) => ({ ...s, [key]: val }));

  const toggleGoal = (g) => {
    setState((s) => ({
      ...s,
      goals: s.goals.includes(g)
        ? s.goals.filter((x) => x !== g)
        : [...s.goals, g],
    }));
  };

  const togglePeriod = (p) => {
    setState((s) => ({
      ...s,
      navPeriods: s.navPeriods.includes(p)
        ? s.navPeriods.filter((x) => x !== p)
        : [...s.navPeriods, p],
    }));
  };

  const run = async (label, fn) => {
    setLoading(label);
    setStatus("");
    try {
      await fn();
    } catch (e) {
      setStatus(e.message || "오류가 발생했습니다.");
    } finally {
      setLoading("");
    }
  };

  const queryCustomer = async () => {
    const num = secNumber.trim();
    if (!num) {
      setStatus("증권번호를 입력하세요.");
      return;
    }
    setCustomerLoading(true);
    try {
      const res = await post("/api/customer/query", { sec_number: num });
      const cust = res.customer;
      setState((s) => ({
        ...s,
        holdings: cust.holdings,
        returns: cust.returns,
        navTrendText: cust.nav_trend_text,
        marketData: cust.market_data,
        riskProfile: cust.risk_profile,
        phone: cust.contact_phone,
        customer_email: cust.contact_email,
      }));
      setStatus(`고객 정보 로드: ${cust.name} (${cust.sec_number})`, true);
    } catch (e) {
      setStatus(e.message || "고객 조회 실패");
    } finally {
      setCustomerLoading(false);
    }
  };

  useEffect(() => {
    const loadSampleSecNumbers = async () => {
      try {
        const res = await get("/api/customer/list-sec-numbers");
        setSampleSecNumbers(res.sec_numbers || []);
      } catch (e) {
        console.warn("샘플 증권번호 불러오기 실패", e);
      }
    };
    loadSampleSecNumbers();
  }, []);

  useEffect(() => {
    if (!state.holdings.length) {
      setSelectedHoldingIndex(0);
      setNavPoints([]);
      return;
    }
    if (selectedHoldingIndex >= state.holdings.length) {
      setSelectedHoldingIndex(state.holdings.length - 1);
      return;
    }
    const selected = state.holdings[selectedHoldingIndex];
    if (!selected?.name) {
      setNavPoints([]);
      return;
    }

    const loadNav = async () => {
      try {
        const res = await get(
          `/api/nav-series?fund_name=${encodeURIComponent(
            selected.name
          )}&period=6M&frequency=${navFrequency}`
        );
        setNavPoints(res.points || []);
      } catch (e) {
        setNavPoints([]);
      }
    };
    loadNav();
  }, [state.holdings, selectedHoldingIndex, navFrequency]);

  const selectedHolding = state.holdings[selectedHoldingIndex] || state.holdings[0];

  const formatPercent = (value) =>
    value == null ? "-" : `${value > 0 ? "+" : ""}${value.toFixed(1)}%`;

  const renderNavChart = () => {
    if (!navPoints.length) {
      return <div className="chart-placeholder">기준가 데이터를 불러오거나 펀드를 선택해 주세요.</div>;
    }

    const navs = navPoints.map((p) => p.nav);
    const minNav = Math.min(...navs);
    const maxNav = Math.max(...navs);
    const yRange = maxNav - minNav || 1;
    const denom = navPoints.length > 1 ? navPoints.length - 1 : 1;
    const points = navPoints
      .map(
        (p, idx) => `${(idx / denom) * 100},${100 - ((p.nav - minNav) / yRange) * 90}`
      )
      .join(" ");

    return (
      <div className="nav-chart">
        <div className="nav-chart-meta">
          <span>{selectedHolding?.name || "선택된 펀드 없음"}</span>
          <span>{navFrequency === "daily" ? "일별" : navFrequency === "weekly" ? "주별" : "월별"}</span>
        </div>
        <svg viewBox="0 0 100 100" preserveAspectRatio="none">
          <polyline fill="none" stroke="#3b82f6" strokeWidth="1.5" points={points} />
          {navPoints.map((point, idx) => (
            <circle
              key={point.date + idx}
              cx={(idx / denom) * 100}
              cy={100 - ((point.nav - minNav) / yRange) * 90}
              r="1.5"
              fill="#3b82f6"
            />
          ))}
        </svg>
        <div className="nav-chart-footer">
          <span>{navPoints[0]?.date}</span>
          <span>{navPoints[navPoints.length - 1]?.date}</span>
        </div>
      </div>
    );
  };

  const renderSelectedReturnChart = () => {
    if (!selectedHolding) {
      return <div className="chart-placeholder">보유 펀드를 선택해 주세요.</div>;
    }
    return renderFundChart(selectedHolding);
  };

  const generateScript = () =>
    run("멘트", async () => {
      const data = await post("/api/generate/script", payload());
      setScript(data);
    });

  const generateRecs = () =>
    run("추천", async () => {
      const data = await post("/api/generate/recommendations", payload());
      setRecs(data);
      if (state.fundMode === "recommended" && data.recommendations?.length) {
        set("funds", data.recommendations.map((r) => ({ code: "", name: r.fund_name })));
      }
    });

  const downloadNav = () =>
    run("엑셀", async () => {
      const { blob, filename } = await post(
        "/api/export/nav-trend/download",
        payload()
      );
      downloadBlob(blob, filename);
      const meta = await post("/api/export/nav-trend", payload());
      setFileIds((ids) => [...new Set([...ids, meta.file_id])]);
      setShareUrls((u) => [...new Set([...u, meta.download_url])]);
      setStatus(`기준가 엑셀 저장: ${filename}`);
    });

  const downloadRationale = () =>
    run("엑셀", async () => {
      const { blob, filename } = await post(
        "/api/export/recommendation-rationale/download",
        payload()
      );
      downloadBlob(blob, filename);
      const meta = await post("/api/export/recommendation-rationale", payload());
      setFileIds((ids) => [...new Set([...ids, meta.file_id])]);
      setShareUrls((u) => [...new Set([...u, meta.download_url])]);
      setStatus(`추천 근거 엑셀 저장: ${filename}`);
    });

  const confirmSend = () => setShowModal(true);

  const sendToCustomer = () =>
    run("전송", async () => {
      const res = await post("/api/send-to-customer", {
        customer_phone: state.phone.replace(/-/g, ""),
        customer_email: state.customer_email,
        file_ids: fileIds,
        send_channel: state.sendChannel,
        consultation_input: payload(),
      });
      setShareUrls(res.urls || []);
      setStatus(res.message);
      setShowModal(false);
    });

  const copyLinks = () => {
    const text = shareUrls.join("\n");
    navigator.clipboard?.writeText(text);
    setStatus("링크가 클립보드에 복사되었습니다.");
  };

  return (
    <div className="app">
      <header>
        <h1>AI 펀드추천 어시스턴트</h1>
        <p>변액보험 상담사용 — 멘트·기준가 엑셀·추천 근거·고객 전송</p>
      </header>

      <div className="disclaimer-banner">{DISCLAIMER}</div>

      <section>
        <h2>0. 고객 조회</h2>
        <div className="grid-2">
          <div>
            <label>증권번호</label>
            <input
              value={secNumber}
              onChange={(e) => setSecNumber(e.target.value)}
              placeholder="예: 100000001"
            />
          </div>
        </div>
        {sampleSecNumbers.length > 0 && (
          <p className="hint">
            사용 가능한 샘플 증권번호: {sampleSecNumbers.join(" , ")}
          </p>
        )}
        <div className="btn-row">
          <button
            className="primary"
            disabled={customerLoading}
            onClick={queryCustomer}
          >
            {customerLoading ? "조회 중…" : "고객 정보 로드"}
          </button>
        </div>
        {status && !loading && (
          <p className={`status ${status.includes("실패") || status.includes("오류") ? "error" : "ok"}`}>
            {status}
          </p>
        )}
      </section>

      <section>
        <h2>1. 고객·보유 정보</h2>
        <div className="card" style={{ marginBottom: "1rem" }}>
          <div className="card-header">
            <strong>고객 가입 펀드 목록</strong>
          </div>
          <div>
            {state.holdings.length === 0 ? (
              <p>가입한 펀드 정보가 없습니다.</p>
            ) : (
              <ul>
                {state.holdings.map((holding, index) => (
                  <li key={index}>
                    {holding.name || "이름 없음"} · {holding.type || "유형 없음"} · 비중 {holding.weight_pct ?? 0}%
                  </li>
                ))}
              </ul>
            )}
          </div>
        </div>
        <div className="card" style={{ marginBottom: "1rem" }}>
          <div className="card-header">
            <strong>선택한 펀드 차트</strong>
          </div>
          <div className="grid-2">
            <div>
              <label>펀드 선택</label>
              <select
                value={selectedHoldingIndex}
                onChange={(e) => setSelectedHoldingIndex(Number(e.target.value))}
              >
                {state.holdings.map((holding, index) => (
                  <option key={index} value={index}>
                    {holding.name || `펀드 ${index + 1}`}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label>조회 단위</label>
              <select
                value={navFrequency}
                onChange={(e) => setNavFrequency(e.target.value)}
              >
                <option value="daily">일별</option>
                <option value="weekly">주별</option>
                <option value="monthly">월별</option>
              </select>
            </div>
          </div>
          <div className="fund-chart-box" style={{ marginTop: "1rem" }}>
            <h4>기준가 추이</h4>
            {renderNavChart()}
          </div>
          <div className="fund-chart-box" style={{ marginTop: "1rem" }}>
            <h4>선택 펀드 수익률</h4>
            {renderSelectedReturnChart()}
          </div>
        </div>
        {state.holdings.map((holding, index) => (
          <div key={index} className="card" style={{ marginBottom: "1rem" }}>
            <div className="card-header">
              <strong>보유 펀드 {index + 1}</strong>
              {state.holdings.length > 1 && (
                <button type="button" onClick={() => removeHolding(index)}>
                  삭제
                </button>
              )}
            </div>
            <div className="grid-2">
              <div>
                <label>펀드명</label>
                <input
                  value={holding.name || ""}
                  onChange={(e) => updateHolding(index, "name", e.target.value)}
                />
              </div>
              <div>
                <label>펀드 유형</label>
                <input
                  value={holding.type || ""}
                  onChange={(e) => updateHolding(index, "type", e.target.value)}
                />
              </div>
              <div>
                <label>비중 (%)</label>
                <input
                  type="number"
                  step="1"
                  value={holding.weight_pct ?? ""}
                  onChange={(e) =>
                    updateHolding(index, "weight_pct", e.target.value === "" ? 0 : +e.target.value)
                  }
                />
              </div>
              <div>
                <label>수익률 1Y (%)</label>
                <input
                  type="number"
                  step="0.1"
                  value={holding.returns?.["1y"] ?? ""}
                  onChange={(e) => updateHoldingReturn(index, "1y", e.target.value)}
                />
              </div>
            </div>
            <div className="fund-chart-box">
              <h4>펀드별 수익률 그래프</h4>
              {renderFundChart(holding)}
            </div>
          </div>
        ))}
        <button type="button" className="secondary" onClick={addHolding}>
          + 펀드 추가하기 (최대 3개)
        </button>

        <div style={{ marginTop: "0.75rem" }}>
          <label>기준가 추이 요약</label>
          <textarea
            value={state.navTrendText}
            onChange={(e) => set("navTrendText", e.target.value)}
          />
        </div>
        <div style={{ marginTop: "0.75rem" }}>
          <label>글로벌 시장 요약</label>
          <textarea
            value={state.marketData}
            onChange={(e) => set("marketData", e.target.value)}
          />
        </div>
      </section>

      <section>
        <h2>2. 상담 설정</h2>
        <div className="grid-2">
          <div>
            <label>고객 성향</label>
            <select
              value={state.riskProfile}
              onChange={(e) => set("riskProfile", e.target.value)}
            >
              <option>안정형</option>
              <option>중립형</option>
              <option>공격형</option>
            </select>
            <p className="tone-hint">{TONE_HINT[state.riskProfile]}</p>
          </div>
        </div>
        <label style={{ marginTop: "0.5rem" }}>상담 목적</label>
        <div className="check-row">
          {GOALS.map((g) => (
            <label key={g}>
              <input
                type="checkbox"
                checked={state.goals.includes(g)}
                onChange={() => toggleGoal(g)}
              />
              {g}
            </label>
          ))}
        </div>
        <div className="btn-row">
          <button
            className="primary"
            disabled={!!loading}
            onClick={generateScript}
          >
            {loading === "멘트" ? "생성 중…" : "멘트 생성"}
          </button>
        </div>
      </section>

      <section>
        <h2>3. 펀드·자료</h2>
        <div className="check-row">
          <label>
            <input
              type="radio"
              name="mode"
              checked={state.fundMode === "specified"}
              onChange={() => set("fundMode", "specified")}
            />
            지정 펀드
          </label>
          <label>
            <input
              type="radio"
              name="mode"
              checked={state.fundMode === "recommended"}
              onChange={() => set("fundMode", "recommended")}
            />
            AI 추천
          </label>
        </div>
        <div style={{ marginTop: "0.5rem" }}>
          <label>대상 펀드명</label>
          <input
            value={state.funds[0]?.name || ""}
            onChange={(e) =>
              set("funds", [{ code: "", name: e.target.value }])
            }
          />
        </div>
        <label style={{ marginTop: "0.5rem" }}>기준가 기간</label>
        <div className="check-row">
          {PERIODS.map((p) => (
            <label key={p}>
              <input
                type="checkbox"
                checked={state.navPeriods.includes(p)}
                onChange={() => togglePeriod(p)}
              />
              {p}
            </label>
          ))}
        </div>
        <div className="btn-row">
          <button
            className="primary"
            disabled={!!loading}
            onClick={generateRecs}
          >
            {loading === "추천" ? "생성 중…" : "추천·근거 생성"}
          </button>
          <button
            className="secondary"
            disabled={!!loading}
            onClick={downloadNav}
          >
            기준가 엑셀 다운로드
          </button>
          <button
            className="secondary"
            disabled={!!loading}
            onClick={downloadRationale}
          >
            추천근거 엑셀 다운로드
          </button>
        </div>
      </section>

      {script && (
        <section>
          <h2>4. 고객 전달용 상담 멘트</h2>
          <p className="status ok" style={{ marginBottom: "0.75rem" }}>
            상담사가 그대로 읽거나 고객에게 전달하기 좋은 문장으로 구성됩니다.
          </p>
          <div className="cards">
            <div className="card">
              <h3>① 시장 요약</h3>
              <p>{script.market_summary}</p>
            </div>
            <div className="card">
              <h3>② 고객 맞춤 설명</h3>
              <p>{script.customer_explanation}</p>
            </div>
            <p className="status ok">
              반영된 상담 목적: {state.goals.join(", ") || "(미선택)"}
            </p>
            <div className="card">
              <h3>③ 상담 멘트 ({state.riskProfile})</h3>
              <p style={{ whiteSpace: "pre-wrap" }}>{script.consultation_script}</p>
            </div>
          </div>
        </section>
      )}

      <section>
        <h2>4. AI 질문 (멘트·추천 이해하기)</h2>
        <p className="chat-hint">
          생성된 멘트·추천이 어려울 때 질문하세요. 멘트 생성 후 질문하면 더
          정확히 답합니다.
        </p>
        <div className="quick-btns">
          {QUICK_ASKS.map((q) => (
            <button
              key={q}
              type="button"
              className="secondary"
              disabled={askLoading}
              onClick={() => askAi(q)}
            >
              {q.length > 18 ? q.slice(0, 16) + "…" : q}
            </button>
          ))}
        </div>
        <div className="chat-box">
          {chatHistory.length === 0 ? (
            <p className="chat-hint" style={{ margin: 0 }}>
              질문을 입력하거나 빠른 질문을 눌러 보세요.
            </p>
          ) : (
            chatHistory.map((m, i) => (
              <div key={i} className={`chat-msg ${m.role}`}>
                <div className="role-label">{m.role === "user" ? "나" : "AI"}</div>
                {m.content}
              </div>
            ))
          )}
        </div>
        <div className="chat-input-row">
          <input
            value={askInput}
            onChange={(e) => setAskInput(e.target.value)}
            onKeyDown={(e) => e.key === "Enter" && !askLoading && askAi()}
            placeholder="예: 평균매입이 무슨 뜻인가요?"
            disabled={askLoading}
          />
          <button
            className="primary"
            disabled={askLoading}
            onClick={() => askAi()}
          >
            {askLoading ? "답변 중…" : "질문"}
          </button>
        </div>
        <p className="chat-hint">
          ※ 멘트 이해 도움용이며, 새로운 투자 권유가 아닙니다.
        </p>
      </section>

      {recs?.recommendations?.length > 0 && (
        <section>
          <h2>AI 추천 및 판단 근거</h2>
          {recs.recommendations.map((r) => (
            <div className="rec-item" key={r.rank}>
              <strong>
                {r.rank}. {r.fund_name}
              </strong>{" "}
              <span style={{ color: "var(--muted)" }}>({r.fund_type})</span>
              <p style={{ margin: "0.25rem 0" }}>{r.summary}</p>
              <ul>
                {r.rationale.map((item, i) => (
                  <li key={i}>
                    [{item.category}] {item.text}
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </section>
      )}

      <section>
        <h2>6. 엑셀·고객 전송</h2>
        <div className="grid-2">
          <div>
            <label>고객 휴대폰</label>
            <input
              value={state.phone}
              onChange={(e) => set("phone", e.target.value)}
              placeholder="01012345678"
            />
          </div>
          <div>
            <label>고객 이메일 (이메일 전송 시만)</label>
            <input
              value={state.customer_email}
              onChange={(e) => set("customer_email", e.target.value)}
              placeholder="customer@example.com"
            />
          </div>
        </div>
        <div className="grid-2">
          <div>
            <label>전송 채널</label>
            <select
              value={state.sendChannel}
              onChange={(e) => set("sendChannel", e.target.value)}
            >
              <option value="email">이메일 첨부 전송</option>
            </select>
          </div>
        </div>
        <div className="btn-row">
          <button
            className="success"
            disabled={!!loading}
            onClick={confirmSend}
          >
            고객에게 보내기
          </button>
          <button
            className="secondary"
            disabled={!shareUrls.length}
            onClick={copyLinks}
          >
            링크 복사
          </button>
        </div>
        {shareUrls.map((u, i) => (
          <div className="url-box" key={i}>
            {u}
          </div>
        ))}
        {status && (
          <p className={`status ${status.includes("오류") ? "error" : "ok"}`}>
            {status}
          </p>
        )}
      </section>

      {showModal && (
        <div className="modal-backdrop">
          <div className="modal">
            <h3>전송 확인</h3>
            <p>
              {state.sendChannel === "email"
                ? "아래 이메일로 자료를 전송합니다."
                : "수동 공유 링크를 생성합니다. 복사하여 고객에게 전달하세요."}
              {state.sendChannel === "email" ? (
                <>
                  <br />
                  <strong>{state.customer_email}</strong>
                </>
              ) : null}
            </p>
            <p style={{ fontSize: "0.82rem", color: "var(--muted)" }}>
              {DISCLAIMER}
            </p>
            <div className="btn-row">
              <button className="secondary" onClick={() => setShowModal(false)}>
                취소
              </button>
              <button
                className="success"
                disabled={!!loading}
                onClick={sendToCustomer}
              >
                {loading === "전송" ? "처리 중…" : "확인·전송"}
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
