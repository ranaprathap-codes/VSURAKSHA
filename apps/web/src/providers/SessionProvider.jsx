"use client";

import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { getClientSessionToken, setClientSessionToken } from "@/lib/api";
import { exchangeApi } from "@/lib/api/exchangeClient";
import { getSupabaseClient, isSupabaseConfigured } from "@/lib/supabase";

const SessionContext = createContext({
  token: "",
  actor: null,
  loading: false,
  error: "",
  setAccessToken: async () => {},
  signOut: async () => {},
});

/**
 * Synchronizes Supabase Auth browser sessions (when configured) and Session Bar
 * bearer tokens in memory, resolving authoritative DB roles/permissions via /api/v1/me.
 */
export function SessionProvider({ children }) {
  const [token, setToken] = useState("");
  const [actor, setActor] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");

  const setAccessToken = useCallback(async (nextToken) => {
    let trimmed = (nextToken || "").trim();
    if (trimmed.toLowerCase().startsWith("bearer ")) {
      trimmed = trimmed.slice(7).trim();
    }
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

  useEffect(() => {
    const saved = getClientSessionToken();
    if (saved) {
      setAccessToken(saved);
    }
    if (!isSupabaseConfigured()) return undefined;
    let active = true;
    const supabase = getSupabaseClient();
    supabase.auth
      .getSession()
      .then(({ data }) => {
        if (active && data?.session?.access_token) {
          setAccessToken(data.session.access_token);
        }
      })
      .catch(() => {});
    const {
      data: { subscription },
    } = supabase.auth.onAuthStateChange((_event, session) => {
      if (!active) return;
      if (session?.access_token) {
        setAccessToken(session.access_token);
      } else {
        setClientSessionToken("");
        setToken("");
        setActor(null);
      }
    });
    return () => {
      active = false;
      subscription?.unsubscribe();
    };
  }, [setAccessToken]);

  const signOut = useCallback(async () => {
    setClientSessionToken("");
    setToken("");
    setActor(null);
    setError("");
    if (isSupabaseConfigured()) {
      try {
        await getSupabaseClient().auth.signOut();
      } catch {
        // Ignore network failure on local sign-out
      }
    }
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
