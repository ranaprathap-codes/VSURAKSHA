"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { apiRequest } from "@/lib/api";
import { EmptyState, ErrorState, LoadingState } from "@/components/State";

const KIND_COLORS = {
  threat: "#dc4c4c",
  campaign: "#7c3aed",
  organization: "#0d9488",
  report: "#2563eb",
  indicator: "#0891b2",
};

export default function ThreatGraphCanvas() {
  const [graph, setGraph] = useState(null);
  const [status, setStatus] = useState("loading");
  const [error, setError] = useState(null);
  const [filterKind, setFilterKind] = useState("all");
  const [selectedNodeId, setSelectedNodeId] = useState("");
  const [zoom, setZoom] = useState(1);

  const load = useCallback(async () => {
    setStatus("loading");
    setError(null);
    try {
      let res;
      try {
        res = await apiRequest("/api/v1/intelligence/graph", { authenticated: true });
      } catch {
        res = await apiRequest("/api/v1/intelligence/graph");
      }
      setGraph(res.data);
      if (res.data?.nodes?.[0]?.id) {
        setSelectedNodeId((prev) => prev || res.data.nodes[0].id);
      }
      setStatus("success");
    } catch (err) {
      setError(err);
      setStatus("error");
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  const positioned = useMemo(() => {
    const rawNodes = (graph?.nodes || []).filter((n) => filterKind === "all" || n.kind === filterKind);
    const idSet = new Set(rawNodes.map((n) => n.id));
    const rawLinks = (graph?.links || []).filter((l) => idSet.has(l.source) && idSet.has(l.target));

    const groups = { threat: [], campaign: [], organization: [], report: [], indicator: [] };
    for (const n of rawNodes) {
      (groups[n.kind] || groups.threat).push(n);
    }

    const coords = {};
    const rings = [
      { kind: "campaign", cx: 340, cy: 210, r: 0 },
      { kind: "threat", cx: 340, cy: 210, r: 105 },
      { kind: "organization", cx: 340, cy: 210, r: 165 },
      { kind: "report", cx: 340, cy: 210, r: 195 },
      { kind: "indicator", cx: 340, cy: 210, r: 220 },
    ];

    for (const ring of rings) {
      const list = groups[ring.kind];
      list.forEach((n, idx) => {
        if (ring.r === 0 && list.length === 1) {
          coords[n.id] = { x: ring.cx, y: ring.cy };
        } else {
          const angle = ((idx + 0.5) / Math.max(1, list.length)) * Math.PI * 2 + rings.indexOf(ring) * 0.6;
          coords[n.id] = {
            x: Math.round(ring.cx + Math.cos(angle) * Math.max(60, ring.r)),
            y: Math.round(ring.cy + Math.sin(angle) * Math.max(45, ring.r * 0.78)),
          };
        }
      });
    }
    return { nodes: rawNodes, links: rawLinks, coords };
  }, [graph, filterKind]);

  const selectedNode = useMemo(
    () => (graph?.nodes || []).find((n) => n.id === selectedNodeId) || null,
    [graph, selectedNodeId],
  );

  return (
    <div className="vs-card vs-card-padding">
      <div className="flex flex-wrap items-center justify-between gap-3 mb-4">
        <div>
          <div className="flex items-center gap-2">
            <h2>Interactive Threat Correlation Graph</h2>
            {graph?.meta?.staff_enriched && <span className="vs-pill vs-pill-ai">Analyst Enriched View</span>}
          </div>
          <p className="text-xs text-[var(--vs-text-secondary)] mt-1">
            Explore real connections across verified threats, campaigns, Solution Exchange organizations, reports, and indicators.
          </p>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          {["all", "threat", "campaign", "organization", "report", "indicator"].map((k) => (
            <button
              key={k}
              type="button"
              onClick={() => setFilterKind(k)}
              className={`vs-pill ${filterKind === k ? "vs-pill-ai" : ""}`}
              style={{ cursor: "pointer", border: "1px solid var(--vs-border)" }}
            >
              {k}
            </button>
          ))}
          <input
            aria-label="Graph zoom"
            type="range"
            min={0.75}
            max={1.45}
            step={0.05}
            value={zoom}
            onChange={(e) => setZoom(Number(e.target.value))}
          />
        </div>
      </div>

      {status === "loading" && <LoadingState label="Building Threat Graph from database" />}
      {status === "error" && <ErrorState title="Could not load Threat Graph" description={error.message} onRetry={load} />}
      {status === "success" && (
        positioned.nodes.length === 0 ? (
          <EmptyState title="No connected threat nodes" description="Verified threats, campaigns, and indicators will populate here." />
        ) : (
          <div className="vs-grid-2" style={{ alignItems: "start" }}>
            <div className="rounded-xl border border-[var(--vs-border)] bg-[#fafcff] overflow-hidden">
              <svg viewBox="0 0 680 420" role="img" aria-label="Interactive Threat Graph" style={{ width: "100%", height: "auto", maxHeight: 400 }}>
                <g transform={`translate(${340 * (1 - zoom)} ${210 * (1 - zoom)}) scale(${zoom})`}>
                  {positioned.links.map((lk, i) => {
                    const s = positioned.coords[lk.source];
                    const t = positioned.coords[lk.target];
                    if (!s || !t) return null;
                    const active = lk.source === selectedNodeId || lk.target === selectedNodeId;
                    return (
                      <line
                        key={`${lk.source}-${lk.target}-${i}`}
                        x1={s.x}
                        y1={s.y}
                        x2={t.x}
                        y2={t.y}
                        stroke={active ? "#2563eb" : "#cbd5e1"}
                        strokeWidth={active ? 2.2 : 1.2}
                        strokeDasharray={active ? undefined : "4 3"}
                      />
                    );
                  })}
                  {positioned.nodes.map((node) => {
                    const pos = positioned.coords[node.id];
                    if (!pos) return null;
                    const color = KIND_COLORS[node.kind] || "#2563eb";
                    const isSel = node.id === selectedNodeId;
                    return (
                      <g key={node.id} onClick={() => setSelectedNodeId(node.id)} style={{ cursor: "pointer" }}>
                        <circle
                          cx={pos.x}
                          cy={pos.y}
                          r={isSel ? 17 : 13}
                          fill="#ffffff"
                          stroke={color}
                          strokeWidth={isSel ? 3.5 : 2.2}
                        />
                        <circle cx={pos.x} cy={pos.y} r={6} fill={color} />
                        <text
                          x={pos.x}
                          y={pos.y + 25}
                          textAnchor="middle"
                          fontSize="9.5"
                          fontWeight={isSel ? "700" : "500"}
                          fill="#1e293b"
                        >
                          {node.label.slice(0, 22)}
                        </text>
                      </g>
                    );
                  })}
                </g>
              </svg>
            </div>

            <div className="p-4 rounded-xl border border-[var(--vs-border)] bg-white grid gap-3">
              <div className="flex items-center justify-between">
                <h3 className="text-sm font-bold">Node Inspector</h3>
                <span className="vs-pill">{positioned.nodes.length} nodes · {positioned.links.length} links</span>
              </div>
              {selectedNode ? (
                <div>
                  <span className="vs-pill" style={{ background: `${KIND_COLORS[selectedNode.kind]}18`, color: KIND_COLORS[selectedNode.kind] }}>
                    {selectedNode.kind}
                  </span>
                  <p className="font-bold mt-2">{selectedNode.label}</p>
                  <pre className="text-xs bg-[var(--vs-bg-subtle)] p-3 rounded-lg mt-2 overflow-auto">
                    {JSON.stringify(selectedNode.meta, null, 2)}
                  </pre>
                </div>
              ) : (
                <p className="text-xs text-[var(--vs-text-secondary)]">Click any node in the graph to inspect provenance and connections.</p>
              )}
            </div>
          </div>
        )
      )}
    </div>
  );
}
