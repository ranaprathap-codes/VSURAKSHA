"use client";

import { useEffect, useState } from "react";
import { apiRequest, getApiBaseUrl } from "@/lib/api";

export default function ApiHealth() {
  const [status, setStatus] = useState("checking");

  useEffect(() => {
    apiRequest("/healthz")
      .then(() => setStatus("ready"))
      .catch(() => setStatus("offline"));
  }, []);

  return (
    <a className={`vs-api-health vs-api-health-${status}`} href="/status" title={`API: ${getApiBaseUrl()}`}>
      <span className="vs-status-dot" />
      {status === "checking" ? "Checking API" : status === "ready" ? "API responding" : "API unavailable"}
    </a>
  );
}
