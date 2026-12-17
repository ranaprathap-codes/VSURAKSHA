"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { apiRequest } from "@/lib/api";
import { ErrorState, LoadingState } from "@/components/State";

// Normalized SVG coordinates (viewBox 0 0 600 660) anchored on accurate geographic India proportions.
const STATE_ANCHORS = {
  "IN-JK": { x: 205, y: 88, path: "M165 62 L212 46 L252 72 L236 112 L182 114 L158 88 Z" },
  "IN-LA": { x: 256, y: 74, path: "M212 46 L282 40 L318 76 L278 112 L236 112 L252 72 Z" },
  "IN-HP": { x: 222, y: 128, path: "M192 114 L244 112 L252 146 L210 154 L190 136 Z" },
  "IN-PB": { x: 184, y: 148, path: "M162 124 L202 122 L210 156 L174 172 L152 154 Z" },
  "IN-CH": { x: 202, y: 158 },
  "IN-UK": { x: 254, y: 154, path: "M232 134 L282 138 L288 172 L244 176 L228 156 Z" },
  "IN-HR": { x: 196, y: 184, path: "M176 164 L218 162 L222 204 L182 206 L168 184 Z" },
  "IN-DL": { x: 214, y: 194 },
  "IN-RJ": { x: 142, y: 242, path: "M72 212 L148 176 L192 204 L196 276 L142 308 L78 268 Z" },
  "IN-UP": { x: 274, y: 214, path: "M218 172 L292 178 L342 222 L322 262 L246 254 L222 212 Z" },
  "IN-BR": { x: 368, y: 234, path: "M336 218 L406 216 L414 256 L342 262 L330 236 Z" },
  "IN-SK": { x: 416, y: 194, path: "M408 182 L426 182 L426 208 L408 208 Z" },
  "IN-AR": { x: 504, y: 176, path: "M458 176 L516 144 L564 170 L536 204 L468 196 Z" },
  "IN-AS": { x: 484, y: 212, path: "M438 200 L520 190 L528 214 L486 236 L442 222 Z" },
  "IN-NL": { x: 534, y: 218, path: "M522 200 L548 204 L544 234 L520 232 Z" },
  "IN-MN": { x: 532, y: 248, path: "M518 234 L544 234 L542 266 L516 262 Z" },
  "IN-MZ": { x: 518, y: 282, path: "M508 264 L530 266 L526 308 L506 304 Z" },
  "IN-TR": { x: 492, y: 268, path: "M480 256 L504 256 L502 286 L480 282 Z" },
  "IN-ML": { x: 468, y: 236, path: "M442 224 L494 226 L494 246 L444 244 Z" },
  "IN-WB": { x: 404, y: 284, path: "M392 214 L424 222 L430 318 L382 326 L380 278 Z" },
  "IN-JH": { x: 356, y: 278, path: "M328 260 L388 258 L386 304 L334 304 Z" },
  "IN-OR": { x: 344, y: 340, path: "M314 306 L384 306 L378 368 L314 382 L298 344 Z" },
  "IN-CG": { x: 292, y: 320, path: "M274 268 L324 274 L314 374 L276 374 L268 318 Z" },
  "IN-MP": { x: 224, y: 286, path: "M162 256 L266 248 L280 316 L186 322 L156 292 Z" },
  "IN-GJ": { x: 104, y: 312, path: "M46 286 L136 282 L154 334 L118 364 L66 346 L44 316 Z" },
  "IN-DH": { x: 124, y: 346 },
  "IN-MH": { x: 178, y: 386, path: "M124 342 L262 332 L272 404 L182 442 L134 416 Z" },
  "IN-TG": { x: 238, y: 416, path: "M212 384 L272 382 L274 440 L214 444 Z" },
  "IN-AP": { x: 254, y: 472, path: "M218 442 L302 418 L272 512 L226 516 L208 474 Z" },
  "IN-GA": { x: 146, y: 454 },
  "IN-KA": { x: 184, y: 492, path: "M144 436 L214 438 L224 516 L182 546 L146 502 Z" },
  "IN-KL": { x: 182, y: 568, path: "M160 526 L192 538 L206 606 L182 612 L162 562 Z" },
  "IN-TN": { x: 228, y: 562, path: "M196 516 L256 512 L248 588 L208 614 L194 558 Z" },
  "IN-PY": { x: 248, y: 544 },
  "IN-LD": { x: 112, y: 576 },
  "IN-AN": { x: 474, y: 544, path: "M466 494 L484 494 L482 596 L466 594 Z" },
};

export default function IndiaThreatMap3D() {
  const [data, setData] = useState(null);
  const [status, setStatus] = useState("loading");
  const [error, setError] = useState(null);
  const [category, setCategory] = useState("");
  const [days, setDays] = useState(30);
  const [is3D, setIs3D] = useState(true);
  const [yaw, setYaw] = useState(-6);
  const [selectedCode, setSelectedCode] = useState("IN-MH");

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
    return Math.max(1, ...(data?.regions || []).map((r) => r.verified_report_count));
  }, [data]);

  const selectedRegion = regionMap[selectedCode] || {
    region_code: selectedCode,
    state_name: selectedCode,
    verified_report_count: 0,
    last_7d_count: 0,
    trend_delta_7d: 0,
    top_category: null,
  };

  return (
    <div className="vs-card vs-card-padding">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
        <div>
          <div className="flex items-center gap-2">
            <h2>3D India Verified Threat Map</h2>
            <span className="vs-pill vs-pill-verified">Live DB Telemetry · Non-Synthetic</span>
          </div>
          <p className="text-xs text-[var(--vs-text-secondary)] mt-1">
            Aggregates only human-verified public reports &amp; threats by state/UT. Zero fabricated alerts.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <select aria-label="Filter threat category" value={category} onChange={(e) => setCategory(e.target.value)} className="text-xs border border-[var(--vs-border)] rounded-lg px-2 py-1.5 bg-white">
            <option value="">All categories</option>
            <option value="upi_payment_fraud">UPI &amp; Payment Fraud</option>
            <option value="phishing">Phishing</option>
            <option value="impersonation">Impersonation</option>
            <option value="fake_support">Fake Support</option>
            <option value="investment_fraud">Investment Fraud</option>
          </select>
          <select aria-label="Filter time window" value={days} onChange={(e) => setDays(Number(e.target.value))} className="text-xs border border-[var(--vs-border)] rounded-lg px-2 py-1.5 bg-white">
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

      {status === "loading" && <LoadingState label="Loading verified India regional telemetry" />}
      {status === "error" && <ErrorState title="Could not load India map telemetry" description={error.message} onRetry={load} />}
      {status === "success" && (
        <div className="vs-grid-2" style={{ alignItems: "start" }}>
          <div>
            <div className="vs-stage-3d p-4">
              {is3D && (
                <div className="flex items-center justify-between text-xs text-[var(--vs-text-secondary)] mb-2">
                  <span>3D Tilt Angle ({yaw}°)</span>
                  <input
                    aria-label="3D map rotation"
                    type="range"
                    min={-18}
                    max={18}
                    value={yaw}
                    onChange={(e) => setYaw(Number(e.target.value))}
                  />
                </div>
              )}
              <div
                className="vs-stage-3d-inner"
                style={{
                  transform: is3D
                    ? `rotateX(36deg) rotateZ(${yaw}deg) scale(0.95)`
                    : "rotateX(0deg) rotateZ(0deg) scale(1)",
                }}
              >
                <svg viewBox="0 0 600 650" role="img" aria-label="Interactive 3D India Threat Map" style={{ width: "100%", height: "auto", maxHeight: 440 }}>
                  <defs>
                    <linearGradient id="stateActive" x1="0" y1="0" x2="1" y2="1">
                      <stop offset="0%" stopColor="#dbeafe" />
                      <stop offset="100%" stopColor="#bfdbfe" />
                    </linearGradient>
                    <linearGradient id="stateSelected" x1="0" y1="0" x2="1" y2="1">
                      <stop offset="0%" stopColor="#93c5fd" />
                      <stop offset="100%" stopColor="#c4b5fd" />
                    </linearGradient>
                  </defs>
                  {Object.entries(STATE_ANCHORS).map(([code, anchor]) => {
                    const reg = regionMap[code];
                    const count = reg?.verified_report_count || 0;
                    const isSel = selectedCode === code;
                    const barHeight = count > 0 ? Math.max(14, Math.round((count / maxCount) * 72)) : 4;
                    const fillColor = isSel
                      ? "url(#stateSelected)"
                      : count > 0
                        ? "url(#stateActive)"
                        : "#f1f5f9";
                    return (
                      <g
                        key={code}
                        onClick={() => setSelectedCode(code)}
                        style={{ cursor: "pointer" }}
                      >
                        {anchor.path ? (
                          <path
                            d={anchor.path}
                            fill={fillColor}
                            stroke={isSel ? "#2563eb" : "#94a3b8"}
                            strokeWidth={isSel ? 2.2 : 1.1}
                          />
                        ) : (
                          <circle
                            cx={anchor.x}
                            cy={anchor.y}
                            r={isSel ? 9 : 6.5}
                            fill={isSel ? "#2563eb" : count > 0 ? "#0891b2" : "#cbd5e1"}
                            stroke="#ffffff"
                            strokeWidth={1.5}
                          />
                        )}
                        {/* Extruded 3D telemetry bar proportional to verified count */}
                        <rect
                          x={anchor.x - 4}
                          y={anchor.y - barHeight}
                          width={8}
                          height={barHeight}
                          rx={3}
                          fill={count > 0 ? (isSel ? "#7c3aed" : "#2563eb") : "#cbd5e1"}
                          opacity={count > 0 ? 0.9 : 0.45}
                        />
                        {(count > 0 || isSel) && (
                          <circle
                            cx={anchor.x}
                            cy={anchor.y - barHeight}
                            r={4.5}
                            fill={count > 0 ? "#0d9488" : "#64748b"}
                          />
                        )}
                      </g>
                    );
                  })}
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
            <div className="p-4 rounded-xl border border-[var(--vs-border)] bg-white">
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

            <div className="p-4 rounded-xl border border-[var(--vs-border)] bg-white">
              <h3 className="text-sm font-bold mb-2">Select State / UT</h3>
              <div style={{ maxHeight: 240, overflowY: "auto" }} className="grid gap-1.5">
                {(data.regions || []).map((r) => (
                  <button
                    key={r.region_code}
                    type="button"
                    onClick={() => setSelectedCode(r.region_code)}
                    className="flex items-center justify-between px-3 py-2 rounded-lg text-left text-xs border"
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
