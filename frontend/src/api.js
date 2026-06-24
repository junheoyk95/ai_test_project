const API = import.meta.env.VITE_API_URL || "";

export async function post(path, body) {
  const res = await fetch(`${API}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(body),
  });
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    let msg = err.detail || res.statusText || "요청 실패";
    if (Array.isArray(msg)) {
      msg = msg.map((x) => (typeof x === "object" ? x.msg : String(x))).join("; ");
    }
    throw new Error(msg);
  }
  const ct = res.headers.get("content-type") || "";
  if (ct.includes("spreadsheet") || ct.includes("octet-stream")) {
    const blob = await res.blob();
    const disp = res.headers.get("Content-Disposition") || "";
    const m = disp.match(/filename="?([^"]+)"?/);
    return { blob, filename: m ? m[1] : "download.xlsx" };
  }
  return res.json();
}

export async function get(path) {
  const res = await fetch(`${API}${path}`);
  if (!res.ok) {
    const err = await res.json().catch(() => ({}));
    let msg = err.detail || res.statusText || "요청 실패";
    if (Array.isArray(msg)) {
      msg = msg.map((x) => (typeof x === "object" ? x.msg : String(x))).join("; ");
    }
    throw new Error(msg);
  }
  return res.json();
}

export function buildPayload(state) {
  return {
    holdings: state.holdings,
    returns: state.returns,
    nav_trend_text: state.navTrendText,
    market_data: state.marketData,
    risk_profile: state.riskProfile,
    consultation_goals: state.goals,
    fund_mode: state.fundMode,
    funds: state.funds,
    nav_periods: state.navPeriods,
    nav_series: state.navSeries,
    customer_phone: state.phone.replace(/-/g, ""),
    customer_email: state.customer_email,
    send_channel: state.sendChannel,
  };
}

export function downloadBlob(blob, filename) {
  const url = URL.createObjectURL(blob);
  const a = document.createElement("a");
  a.href = url;
  a.download = filename;
  a.click();
  URL.revokeObjectURL(url);
}
