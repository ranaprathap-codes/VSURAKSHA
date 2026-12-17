"use client";

import Link from "next/link";
import { useParams, useSearchParams } from "next/navigation";
import { Suspense, useEffect, useState } from "react";
import SimulationControlRoom from "@/components/lab/SimulationControlRoom";
import PageHeader from "@/components/PageHeader";
import { LoadingState } from "@/components/State";
import { apiRequest } from "@/lib/api";

function ControlRoomLoader() {
  const { scenarioId } = useParams();
  const searchParams = useSearchParams();
  const runId = searchParams.get("runId") || "";
  const [scenario, setScenario] = useState(null);

  useEffect(() => {
    apiRequest("/api/v1/lab/scenarios")
      .then((res) => {
        const found = (res.data || []).find((s) => s.id === scenarioId);
        if (found) setScenario(found);
      })
      .catch(() => {});
  }, [scenarioId]);

  return (
    <div className="vs-page">
      <PageHeader
        eyebrow="Simulation Control Room"
        title={scenario?.title || "Interactive Simulation Control Room"}
        description={scenario?.objective || "Defend synthetic systems with live network topology, team modes, CTF verification, and event replay."}
        action={
          <Link className="vs-button vs-button-secondary" href="/security-lab">
            All scenarios
          </Link>
        }
      />
      <SimulationControlRoom scenarioId={scenarioId} initialRunId={runId} scenario={scenario} />
    </div>
  );
}

export default function PublicScenarioPage() {
  return (
    <Suspense fallback={<div className="vs-page"><LoadingState label="Loading Control Room" /></div>}>
      <ControlRoomLoader />
    </Suspense>
  );
}
