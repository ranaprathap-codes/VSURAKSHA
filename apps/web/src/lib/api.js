const API_BASE_URL = (
  process.env.NEXT_PUBLIC_API_BASE_URL ||
  process.env.NEXT_PUBLIC_API_URL ||
  "http://localhost:8000"
).replace(/\/$/, "");

const SESSION_STORAGE_KEY = "vsuraksha_session_token";
let clientSessionToken = "";

export function normalizeToken(token) {
  let clean = (token || "").trim().replace(/^["'`]+|["'`]+$/g, "").trim();
  if (clean.toLowerCase().startsWith("bearer ")) {
    clean = clean.slice(7).trim().replace(/^["'`]+|["'`]+$/g, "").trim();
  }
  return clean;
}

export function setClientSessionToken(token) {
  clientSessionToken = normalizeToken(token);
  if (typeof window !== "undefined") {
    try {
      if (clientSessionToken) {
        window.sessionStorage.setItem(SESSION_STORAGE_KEY, clientSessionToken);
      } else {
        window.sessionStorage.removeItem(SESSION_STORAGE_KEY);
      }
    } catch {
      // Ignore restricted storage contexts.
    }
  }
}

export function getClientSessionToken() {
  if (!clientSessionToken && typeof window !== "undefined") {
    try {
      clientSessionToken = normalizeToken(window.sessionStorage.getItem(SESSION_STORAGE_KEY) || "");
    } catch {
      // Ignore restricted storage contexts.
    }
  }
  return clientSessionToken;
}

export async function apiRequest(path, options = {}) {
  const { authenticated = false, ...requestOptions } = options;
  const headers = {
    Accept: "application/json",
    ...(requestOptions.body ? { "Content-Type": "application/json" } : {}),
    ...requestOptions.headers,
  };

  if (authenticated && !headers.Authorization && !headers.authorization) {
    const activeClientToken = getClientSessionToken();
    if (activeClientToken) {
      headers.Authorization = `Bearer ${activeClientToken}`;
    } else {
      const { getAccessToken, isSupabaseConfigured } = await import("./supabase");
      if (!isSupabaseConfigured()) {
        const error = new Error(
          "Sign-in is unavailable: configure Supabase Auth or paste an access token in Session Bar.",
        );
        error.status = 503;
        throw error;
      }
      const accessToken = await getAccessToken();
      if (!accessToken) {
        const error = new Error("Sign in to continue.");
        error.status = 401;
        throw error;
      }
      headers.Authorization = `Bearer ${accessToken}`;
    }
  }

  const response = await fetch(`${API_BASE_URL}${path}`, {
    ...requestOptions,
    headers,
  });

  let payload = null;
  const contentType = response.headers.get("content-type") || "";
  if (contentType.includes("application/json")) {
    payload = await response.json();
  }

  if (!response.ok) {
    const error = new Error(
      payload?.error?.message ||
        payload?.detail ||
        payload?.message ||
        `Request failed (${response.status})`,
    );
    error.status = response.status;
    error.code = payload?.error?.code;
    error.details = payload?.error?.details;
    error.requestId = payload?.meta?.request_id;
    error.payload = payload;
    throw error;
  }

  return payload;
}

export function getApiBaseUrl() {
  return API_BASE_URL;
}
