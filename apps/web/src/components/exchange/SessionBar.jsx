"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { exchangeApi } from "@/lib/api/exchangeClient";
import { useSession } from "@/providers/SessionProvider";

export function SessionBar() {
  const { token, actor, loading, error, setAccessToken, signOut } = useSession();
  const [draftToken, setDraftToken] = useState("");
  const [showInput, setShowInput] = useState(false);
  const [unreadCount, setUnreadCount] = useState(0);

  useEffect(() => {
    let cancelled = false;
    if (!token) {
      setUnreadCount(0);
      return undefined;
    }
    exchangeApi
      .listNotifications(token, true)
      .then((res) => {
        if (!cancelled) {
          setUnreadCount(res?.meta?.unread_count || 0);
        }
      })
      .catch(() => {});
    return () => {
      cancelled = true;
    };
  }, [token]);

  async function handleConnect(e) {
    e.preventDefault();
    const ok = await setAccessToken(draftToken);
    if (ok) {
      setDraftToken("");
      setShowInput(false);
    }
  }

  return (
    <div className="flex items-center gap-3">
      {actor ? (
        <>
          <Link
            href="/notifications"
            className="inline-flex items-center gap-1.5 rounded-full border border-[var(--vs-border)] bg-[var(--vs-bg-subtle)] px-3 py-1 text-xs font-medium text-[var(--vs-text-primary)] hover:border-blue-300"
          >
            <span aria-hidden="true">🔔</span>
            <span>Alerts</span>
            {unreadCount > 0 ? (
              <span className="rounded-full bg-[var(--vs-color-primary)] px-1.5 py-0.2 text-[10px] font-bold text-white">
                {unreadCount}
              </span>
            ) : null}
          </Link>
          <span className="hidden text-xs text-[var(--vs-text-secondary)] md:inline">
            Roles: {actor.roles.join(", ")}
          </span>
          <button
            type="button"
            onClick={signOut}
            className="rounded-lg border border-[var(--vs-border)] px-2.5 py-1 text-xs font-medium text-[var(--vs-text-secondary)] hover:bg-[var(--vs-bg-subtle)]"
          >
            Sign out
          </button>
        </>
      ) : (
        <div className="relative">
          <button
            type="button"
            onClick={() => setShowInput((v) => !v)}
            className="whitespace-nowrap rounded-lg bg-[var(--vs-color-primary)] px-2.5 sm:px-3 py-1.5 text-[11px] sm:text-xs font-semibold text-white hover:bg-blue-700"
          >
            Connect Session
          </button>
          {showInput ? (
            <form
              onSubmit={handleConnect}
              className="vs-surface absolute right-0 top-10 z-30 w-80 space-y-2 p-4 shadow-lg"
            >
              <label className="block text-xs font-semibold text-[var(--vs-text-primary)]">
                Supabase Bearer Access Token
              </label>
              <input
                type="password"
                value={draftToken}
                onChange={(e) => setDraftToken(e.target.value)}
                placeholder="Paste verified session JWT"
                className="w-full rounded-lg border border-[var(--vs-border)] px-2.5 py-1.5 text-xs"
                required
              />
              {error ? <p className="text-xs text-[var(--vs-color-danger)]">{error}</p> : null}
              <div className="flex justify-end gap-2">
                <button
                  type="button"
                  onClick={() => setShowInput(false)}
                  className="rounded-lg px-2.5 py-1 text-xs text-[var(--vs-text-secondary)]"
                >
                  Cancel
                </button>
                <button
                  type="submit"
                  disabled={loading}
                  className="rounded-lg bg-[var(--vs-color-primary)] px-3 py-1 text-xs font-semibold text-white"
                >
                  {loading ? "Verifying..." : "Verify"}
                </button>
              </div>
            </form>
          ) : null}
        </div>
      )}
    </div>
  );
}
