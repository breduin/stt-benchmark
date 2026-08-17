const API = "/api";

function getToken(): string | null {
  return localStorage.getItem("access");
}

export function isAuthed(): boolean {
  return Boolean(getToken());
}

const authListeners = new Set<(value: boolean) => void>();

export function subscribeAuth(listener: (value: boolean) => void) {
  authListeners.add(listener);
  return () => authListeners.delete(listener);
}

function notifyAuth() {
  for (const listener of authListeners) listener(isAuthed());
}

export function setTokens(access: string, refresh: string) {
  localStorage.setItem("access", access);
  localStorage.setItem("refresh", refresh);
  notifyAuth();
}

export function clearTokens() {
  localStorage.removeItem("access");
  localStorage.removeItem("refresh");
  notifyAuth();
}

async function parse(response: Response) {
  if (response.status === 204) return {};
  const text = await response.text();
  const data = text ? JSON.parse(text) : {};
  if (!response.ok) {
    const detail = data.detail || data.email || data.password || data.engine_ids || data.provider || text;
    throw new Error(typeof detail === "string" ? detail : JSON.stringify(detail));
  }
  return data;
}

export async function api(path: string, init: RequestInit = {}) {
  const headers = new Headers(init.headers);
  if (!(init.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  const token = getToken();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  const response = await fetch(`${API}${path}`, { ...init, headers });
  if (response.status === 401 && token) {
    clearTokens();
  }
  return parse(response);
}
