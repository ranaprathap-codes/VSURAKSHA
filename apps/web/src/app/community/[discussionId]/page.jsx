"use client";

import Link from "next/link";
import { useParams } from "next/navigation";
import { useCallback, useEffect, useState } from "react";
import PageHeader from "@/components/PageHeader";
import { ErrorState, LoadingState } from "@/components/State";
import { apiRequest } from "@/lib/api";

export default function CommunityDiscussionPage() {
  const { discussionId } = useParams();
  const [state, setState] = useState({ status: "loading" });

  const load = useCallback(async () => {
    setState({ status: "loading" });
    try {
      const res = await apiRequest("/api/v1/network/collaborations");
      const found = (res.data || []).find((c) => c.id === discussionId);
      if (!found) throw new Error("Collaboration discussion not found.");
      setState({ status: "success", item: found });
    } catch (error) {
      setState({ status: "error", error });
    }
  }, [discussionId]);

  useEffect(() => {
    if (discussionId) load();
  }, [discussionId, load]);

  return (
    <div className="vs-page">
      <PageHeader
        eyebrow="Network Collaboration"
        title={state.item?.title || "Research discussion"}
        description="Community & researcher collaboration detail."
        action={<Link className="vs-button vs-button-secondary" href="/community">All discussions</Link>}
      />
      <section className="vs-card vs-card-padding">
        {state.status === "loading" && <LoadingState label="Loading discussion" />}
        {state.status === "error" && <ErrorState title="Discussion unavailable" description={state.error.message} onRetry={load} />}
        {state.status === "success" && (
          <div style={{ display: "grid", gap: 10 }}>
            <div style={{ display: "flex", gap: 8 }}>
              <span className="vs-pill">{state.item.contribution_type}</span>
              <span className="vs-pill">By {state.item.author_name}</span>
              <span className="vs-pill">{state.item.moderation_status}</span>
            </div>
            <p style={{ whiteSpace: "pre-wrap", lineHeight: 1.6 }}>{state.item.body}</p>
          </div>
        )}
      </section>
    </div>
  );
}
