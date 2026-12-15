"use client";

import { useCallback, useEffect, useState } from "react";
import { apiRequest } from "@/lib/api";
import { EmptyState, ErrorState, LoadingState } from "./State";

export default function ApiResource({ path, children, empty = false }) {
  const [state, setState] = useState({ status: "loading", data: null });
  const load = useCallback(async () => {
    setState({ status: "loading", data: null });
    try {
      const data = await apiRequest(path);
      setState({ status: "success", data });
    } catch (error) {
      setState({ status: "error", data: error });
    }
  }, [path]);

  useEffect(() => { load(); }, [load]);

  if (state.status === "loading") return <LoadingState />;
  if (state.status === "error") {
    return (
      <ErrorState
        title={state.data.status === 404 ? "Capability not implemented" : "Unable to reach the API"}
        description={
          state.data.status === 404
            ? "The requested endpoint is not present in the current backend."
            : state.data.message
        }
        onRetry={load}
      />
    );
  }
  if (empty && (!state.data?.data || (Array.isArray(state.data.data) && state.data.data.length === 0))) {
    return <EmptyState />;
  }
  return children(state.data);
}
