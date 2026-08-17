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

function errorMessage(data: unknown, fallback: string): string {
  if (!data || typeof data !== "object") return fallback;
  const body = data as Record<string, unknown>;
  for (const key of ["detail", "email", "password", "engine_ids", "provider", "non_field_errors"]) {
    const value = body[key];
    if (typeof value === "string") return value;
    if (Array.isArray(value) && value.length) return String(value[0]);
  }
  return fallback;
}

async function parse(response: Response) {
  if (response.status === 204) return {};
  const text = await response.text();
  let data: unknown = {};
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      throw new Error(text.slice(0, 180).replace(/\s+/g, " "));
    }
  }
  if (!response.ok) {
    throw new Error(errorMessage(data, text || `Ошибка ${response.status}`));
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
