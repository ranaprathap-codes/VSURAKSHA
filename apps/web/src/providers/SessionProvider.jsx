"use client";

import { createContext, useCallback, useContext, useState } from "react";
import { setClientSessionToken } from "@/lib/api";
import { exchangeApi } from "@/lib/api/exchangeClient";

const SessionContext = createContext({
  token: "",
  actor: null,
  loading: false,
  error: "",
  setAccessToken: async () => {},
  signOut: () => {},
});

/**
 * Holds the active Supabase/API bearer token in memory (never in localStorage)
 * and loads authoritative roles, permissions, and organization memberships from /api/v1/me.
 */
export function SessionProvider({ children }) {
  const [token, setToken] = useState("");
  const [actor, setActor] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const setAccessToken = useCallback(async (nextToken) => {
    const trimmed = (nextToken || "").trim();
    if (!trimmed) {
      setClientSessionToken("");
      setToken("");
      setActor(null);
      setError("");
      return null;
    }
    setLoading(true);
    setError("");
    try {
      const res = await exchangeApi.getMe(trimmed);
      setClientSessionToken(trimmed);
      setToken(trimmed);
      setActor(res.data);
      return res.data;
    } catch (err) {
      setClientSessionToken("");
      setToken("");
      setActor(null);
      setError(err.message || "Could not verify access token.");
      return null;
    } finally {
      setLoading(false);
    }
  }, []);

  const signOut = useCallback(() => {
    setClientSessionToken("");
    setToken("");
    setActor(null);
    setError("");
  }, []);

  return (
    <SessionContext.Provider value={{ token, actor, loading, error, setAccessToken, signOut }}>
      {children}
    </SessionContext.Provider>
  );
}

export function useSession() {
  return useContext(SessionContext);
}
