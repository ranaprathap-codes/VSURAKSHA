"use client";

import { useCallback, useEffect, useState } from "react";
import { exchangeApi } from "@/lib/api/exchangeClient";
import { useSession } from "@/providers/SessionProvider";

export function NotificationsView() {
  const { token, actor } = useSession();
  const [items, setItems] = useState([]);
  const [unreadCount, setUnreadCount] = useState(0);
  const [error, setError] = useState("");

  const loadNotifications = useCallback(async () => {
    if (!token) {
      setItems([]);
      return;
    }
    setError("");
    try {
      const res = await exchangeApi.listNotifications(token);
      setItems(res.data || []);
      setUnreadCount(res?.meta?.unread_count || 0);
    } catch (err) {
      setError(err.message || "Could not load notifications.");
    }
  }, [token]);

  useEffect(() => {
    loadNotifications();
  }, [loadNotifications]);

  async function handleReadOne(id) {
    if (!token) return;
    await exchangeApi.markNotificationRead(id, token);
    await loadNotifications();
  }

  async function handleReadAll() {
    if (!token) return;
    await exchangeApi.markAllNotificationsRead(token);
    await loadNotifications();
  }

  return (
    <div className="space-y-6">
      <section className="vs-surface flex flex-wrap items-center justify-between gap-4 p-6">
        <div>
          <h1 className="text-2xl font-bold tracking-tight">Notifications</h1>
          <p className="mt-1 text-sm text-[var(--vs-text-secondary)]">
            Updates on scam report investigations, organization responses, verifications, publications, and discussions.
          </p>
        </div>
        {actor && unreadCount > 0 ? (
          <button
            type="button"
            onClick={handleReadAll}
            className="rounded-lg border border-[var(--vs-border)] px-3.5 py-2 text-xs font-semibold hover:bg-[var(--vs-bg-subtle)]"
          >
            Mark all as read ({unreadCount})
          </button>
        ) : null}
      </section>

      {!actor ? (
        <div className="vs-surface p-6 text-sm text-[var(--vs-text-secondary)]">
          Connect an authenticated session in the header to view your notifications.
        </div>
      ) : error ? (
        <div className="rounded-xl border border-rose-200 bg-rose-50 p-4 text-sm text-rose-800">
          {error}
        </div>
      ) : items.length === 0 ? (
        <div className="vs-surface p-6 text-sm text-[var(--vs-text-secondary)]">
          No notifications yet.
        </div>
      ) : (
        <ul className="space-y-3">
          {items.map((n) => (
            <li
              key={n.id}
              className={`vs-surface flex items-start justify-between gap-4 p-4 ${
                n.is_read ? "opacity-75" : "border-blue-300"
              }`}
            >
              <div className="space-y-1">
                <div className="flex items-center gap-2 text-xs text-[var(--vs-text-secondary)]">
                  <span className="font-semibold text-[var(--vs-text-primary)]">{n.title}</span>
                  {!n.is_read ? (
                    <span className="rounded-full bg-blue-100 px-2 py-0.5 text-[10px] font-bold text-blue-800">
                      UNREAD
                    </span>
                  ) : null}
                </div>
                <p className="text-sm text-[var(--vs-text-secondary)]">{n.body}</p>
                <div className="text-[11px] text-[var(--vs-text-secondary)]">
                  {new Date(n.created_at).toLocaleString()}
                </div>
              </div>
              {!n.is_read ? (
                <button
                  type="button"
                  onClick={() => handleReadOne(n.id)}
                  className="shrink-0 rounded-lg border border-[var(--vs-border)] px-2.5 py-1 text-xs font-medium"
                >
                  Mark read
                </button>
              ) : null}
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}
