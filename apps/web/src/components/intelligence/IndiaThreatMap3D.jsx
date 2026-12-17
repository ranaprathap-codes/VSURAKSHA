"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { apiRequest } from "@/lib/api";
import { ErrorState, LoadingState } from "@/components/State";
import { INDIA_MAP_VIEWBOX, INDIA_STATE_PATHS } from "./indiaMapPaths";

const MICRO_UTS = new Set(["IN-CH", "IN-DL", "IN-DH", "IN-GA", "IN-LD", "IN-PY"]);

export default function IndiaThreatMap3D() {
  const [data, setData] = useState(null);
  const [status, setStatus] = useState("loading");
  const [error, setError] = useState(null);
  const [category, setCategory] = useState("");
  const [days, setDays] = useState(30);
  const [is3D, setIs3D] = useState(true);
  const [yaw, setYaw] = useState(-6);
  const [selectedCode, setSelectedCode] = useState("IN-MH");
  const [hoveredCode, setHoveredCode] = useState("");

  const load = useCallback(async () => {
    setStatus("loading");
    setError(null);
    try {
      const qs = new URLSearchParams({ days: String(days) });
      if (category) qs.set("category", category);
      const res = await apiRequest(`/api/v1/threats/map?${qs.toString()}`);
      setData(res.data);
      setStatus("success");
    } catch (err) {
      setError(err);
      setStatus("error");
    }
  }, [category, days]);

  useEffect(() => {
    load();
  }, [load]);

  const regionMap = useMemo(() => {
    const map = {};
    for (const r of data?.regions || []) {
      map[r.region_code] = r;
    }
    return map;
  }, [data]);

  const maxCount = useMemo(() => {
    const counts = (data?.regions || []).map((r) => r.verified_report_count || 0);
    return Math.max(1, ...counts);
  }, [data]);

  const activeCode = hoveredCode || selectedCode;
  const selectedRegion = regionMap[activeCode] || regionMap[selectedCode] || data?.regions?.[0] || {
    region_code: selectedCode,
    state_name: "Maharashtra",
    verified_report_count: 0,
    last_7d_count: 0,
    trend_delta_7d: 0,
    top_category: null,
  };

  return (
    <div className="vs-card vs-card-padding vs-fade-up">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
        <div>
          <div className="flex flex-wrap items-center gap-2">
            <h2>3D India Verified Threat Map</h2>
            <span className="vs-pill vs-pill-verified">
              <span className="vs-pulse-dot" aria-hidden="true" /> Live DB Telemetry · Non-Synthetic
            </span>
          </div>
          <p className="text-xs text-[var(--vs-text-secondary)] mt-1">
            Geographically accurate 36-state/UT telemetry aggregating only human-verified public reports &amp; threats. Zero fabricated alerts.
          </p>
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <select
            aria-label="Filter threat category"
            className="text-xs border border-[var(--vs-border)] rounded-lg px-2.5 py-1.5 bg-white"
            value={category}
            onChange={(e) => setCategory(e.target.value)}
          >
            <option value="">All categories</option>
            <option value="upi_payment_fraud">UPI &amp; Payment Fraud</option>
            <option value="phishing">Phishing</option>
            <option value="impersonation">Impersonation</option>
            <option value="fake_support">Fake Support</option>
            <option value="investment_fraud">Investment Fraud</option>
          </select>

          <select
            aria-label="Filter time window"
            className="text-xs border border-[var(--vs-border)] rounded-lg px-2.5 py-1.5 bg-white"
            value={days}
            onChange={(e) => setDays(Number(e.target.value))}
          >
            <option value={7}>Last 7 days</option>
            <option value={30}>Last 30 days</option>
            <option value={90}>Last 90 days</option>
            <option value={365}>Last 12 months</option>
          </select>

          <button
            type="button"
            className="vs-button vs-button-secondary"
            style={{ minHeight: 34, fontSize: 12 }}
            onClick={() => setIs3D((v) => !v)}
          >
            {is3D ? "Switch to 2D Flat" : "Switch to 3D Isometric"}
          </button>
        </div>
      </div>

      {status === "loading" && <LoadingState label="Querying verified threat telemetry across India" />}
      {status === "error" && (
        <ErrorState title="Unable to load threat map telemetry" description={error.message} onRetry={load} />
      )}

      {status === "success" && data && (
        <div className="vs-grid-2" style={{ alignItems: "start" }}>
          <div>
            <div className="vs-stage-3d p-4">
              {is3D && (
                <div className="flex flex-wrap items-center justify-between gap-2 text-xs text-[var(--vs-text-secondary)] mb-2">
                  <span>3D Tilt Angle ({yaw}°)</span>
                  <div className="flex items-center gap-2">
                    <input
                      aria-label="3D map rotation"
                      type="range"
                      min={-18}
                      max={18}
                      value={yaw}
                      onChange={(e) => setYaw(Number(e.target.value))}
                    />
                    <button
                      type="button"
                      className="text-[11px] font-semibold text-[var(--vs-color-primary)] hover:underline"
                      onClick={() => setYaw(-6)}
                    >
                      Reset
                    </button>
                  </div>
                </div>
              )}

              <div
                className="vs-stage-3d-inner"
                style={{
                  transform: is3D
                    ? `rotateX(34deg) rotateZ(${yaw}deg) scale(0.95)`
                    : "rotateX(0deg) rotateZ(0deg) scale(1)",
                }}
              >
                <svg
                  viewBox={INDIA_MAP_VIEWBOX}
                  role="img"
                  aria-label="Interactive 3D India Threat Map"
                  style={{ width: "100%", height: "auto", maxHeight: 490 }}
                >
                  <defs>
                    <linearGradient id="indiaPlateauShadow" x1="0" y1="0" x2="1" y2="1">
                      <stop offset="0%" stopColor="#cbd5e1" stopOpacity="0.45" />
                      <stop offset="100%" stopColor="#94a3b8" stopOpacity="0.25" />
                    </linearGradient>
                    <linearGradient id="stateBase" x1="0" y1="0" x2="1" y2="1">
                      <stop offset="0%" stopColor="#ffffff" />
                      <stop offset="100%" stopColor="#eef2f8" />
                    </linearGradient>
                    <linearGradient id="stateActive" x1="0" y1="0" x2="1" y2="1">
                      <stop offset="0%" stopColor="#dbeafe" />
                      <stop offset="100%" stopColor="#a5f3fc" />
                    </linearGradient>
                    <linearGradient id="stateSelected" x1="0" y1="0" x2="1" y2="1">
                      <stop offset="0%" stopColor="#93c5fd" />
                      <stop offset="100%" stopColor="#c4b5fd" />
                    </linearGradient>
                    <linearGradient id="pillarGrad" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="0%" stopColor="#7c3aed" />
                      <stop offset="100%" stopColor="#2563eb" />
                    </linearGradient>
                    <filter id="pillarGlow" x="-40%" y="-40%" width="180%" height="180%">
                      <feDropShadow dx="0" dy="3" stdDeviation="3" floodColor="#2563eb" floodOpacity="0.35" />
                    </filter>
                  </defs>

                  {/* Extruded 3D tectonic plateau depth layer */}
                  {is3D && (
                    <g transform="translate(8, 13)" opacity="0.72" aria-hidden="true">
                      {Object.entries(INDIA_STATE_PATHS).map(([code, geom]) => (
                        <path key={`shadow-${code}`} d={geom.d} fill="url(#indiaPlateauShadow)" stroke="none" />
                      ))}
                    </g>
                  )}

                  {/* Geographic State & UT Polygons */}
                  <g>
                    {Object.entries(INDIA_STATE_PATHS).map(([code, geom]) => {
                      const reg = regionMap[code];
                      const count = reg?.verified_report_count || 0;
                      const isSel = selectedCode === code;
                      const isHov = hoveredCode === code;
                      const fillColor = isSel
                        ? "url(#stateSelected)"
                        : isHov
                          ? "#e0e7ff"
                          : count > 0
                            ? "url(#stateActive)"
                            : "url(#stateBase)";
                      return (
                        <path
                          key={code}
                          d={geom.d}
                          fill={fillColor}
                          stroke={isSel ? "#2563eb" : isHov ? "#6366f1" : "#94a3b8"}
                          strokeWidth={isSel ? 2.1 : isHov ? 1.6 : 0.9}
                          strokeLinejoin="round"
                          onMouseEnter={() => setHoveredCode(code)}
                          onMouseLeave={() => setHoveredCode("")}
                          onClick={() => setSelectedCode(code)}
                          style={{
                            cursor: "pointer",
                            transition: "fill 0.2s ease, stroke 0.2s ease",
                          }}
                        >
                          <title>
                            {reg?.state_name || code} ({code}): {count} verified
                          </title>
                        </path>
                      );
                    })}
                  </g>

                  {/* Telemetry Pillars & Micro-UT Pins */}
                  <g>
                    {Object.entries(INDIA_STATE_PATHS).map(([code, geom]) => {
                      const reg = regionMap[code];
                      const count = reg?.verified_report_count || 0;
                      const isSel = selectedCode === code;
                      const isMicro = MICRO_UTS.has(code);
                      if (count === 0 && !isSel && !isMicro) return null;

                      const barHeight = count > 0 ? Math.max(18, Math.round((count / maxCount) * 86)) : 0;
                      return (
                        <g
                          key={`pin-${code}`}
                          onMouseEnter={() => setHoveredCode(code)}
                          onMouseLeave={() => setHoveredCode("")}
                          onClick={() => setSelectedCode(code)}
                          style={{ cursor: "pointer" }}
                        >
                          {isMicro && count === 0 && (
                            <circle
                              cx={geom.cx}
                              cy={geom.cy}
                              r={isSel ? 7.5 : 5}
                              fill={isSel ? "#7c3aed" : "#0891b2"}
                              stroke="#ffffff"
                              strokeWidth={1.6}
                              opacity={0.85}
                            />
                          )}
                          {isSel && (
                            <circle
                              cx={geom.cx}
                              cy={geom.cy}
                              r={14}
                              fill="none"
                              stroke="#7c3aed"
                              strokeWidth={1.8}
                              opacity={0.6}
                            />
                          )}
                          {barHeight > 0 && (
                            <g filter="url(#pillarGlow)">
                              <rect
                                x={geom.cx - 4.5}
                                y={geom.cy - barHeight}
                                width={9}
                                height={barHeight}
                                rx={4}
                                fill="url(#pillarGrad)"
                              />
                              <circle
                                cx={geom.cx}
                                cy={geom.cy - barHeight}
                                r={5.5}
                                fill="#0d9488"
                                stroke="#ffffff"
                                strokeWidth={1.6}
                              />
                            </g>
                          )}
                        </g>
                      );
                    })}
                  </g>
                </svg>
              </div>
            </div>

            <div className="flex flex-wrap gap-2 mt-3 text-xs text-[var(--vs-text-secondary)]">
              <span className="vs-pill">Total verified regional reports: {data.total_verified_regional_reports}</span>
              <span className="vs-pill vs-pill-network">Public verified threats: {data.total_public_verified_threats}</span>
              <span className="vs-pill">
                Freshness: {data.freshness_timestamp ? new Date(data.freshness_timestamp).toLocaleString() : "Up to date"}
              </span>
            </div>
          </div>

          <div className="grid gap-3">
            <div className="p-4 rounded-xl border border-[var(--vs-border)] bg-white/90">
              <div className="flex items-center justify-between gap-2">
                <div>
                  <span className="vs-pill">{selectedRegion.region_code}</span>
                  <h3 className="text-base font-bold mt-2">{selectedRegion.state_name}</h3>
                </div>
                <span className="vs-pill vs-pill-ai">
                  {selectedRegion.verified_report_count} verified
                </span>
              </div>
              <dl className="vs-report-fields" style={{ marginTop: 14, marginBottom: 0 }}>
                <div>
                  <dt>Last 7 Days</dt>
                  <dd>{selectedRegion.last_7d_count}</dd>
                </div>
                <div>
                  <dt>7d Trend Delta</dt>
                  <dd>{selectedRegion.trend_delta_7d >= 0 ? `+${selectedRegion.trend_delta_7d}` : selectedRegion.trend_delta_7d}</dd>
                </div>
                <div>
                  <dt>Top Category</dt>
                  <dd>{selectedRegion.top_category || "None recorded"}</dd>
                </div>
                <div>
                  <dt>Latest Verified</dt>
                  <dd>{selectedRegion.latest_published_at ? new Date(selectedRegion.latest_published_at).toLocaleDateString() : "—"}</dd>
                </div>
              </dl>
            </div>

            <div className="p-4 rounded-xl border border-[var(--vs-border)] bg-white/90">
              <h3 className="text-sm font-bold mb-2">Select State / UT (All 36)</h3>
              <div style={{ maxHeight: 260, overflowY: "auto" }} className="grid gap-1.5 pr-1">
                {(data.regions || []).map((r) => (
                  <button
                    key={r.region_code}
                    type="button"
                    onClick={() => setSelectedCode(r.region_code)}
                    className="flex items-center justify-between px-3 py-2 rounded-lg text-left text-xs border transition"
                    style={{
                      borderColor: selectedCode === r.region_code ? "var(--vs-color-primary)" : "var(--vs-border)",
                      background: selectedCode === r.region_code ? "#eff6ff" : "#ffffff",
                    }}
                  >
                    <span><strong>{r.state_name}</strong> ({r.region_code})</span>
                    <span className="vs-pill">{r.verified_report_count}</span>
                  </button>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
