// Thin fetch client for the Django REST API, proxied same-origin via next.config.ts
// rewrites. Session-cookie auth (see backend/apps/accounts_auth) means every
// unsafe request needs the csrftoken cookie echoed back as X-CSRFToken.

export class ApiError extends Error {
  status: number;
  body: unknown;

  constructor(status: number, body: unknown) {
    super(typeof body === "string" ? body : JSON.stringify(body));
    this.status = status;
    this.body = body;
  }
}

function readCookie(name: string): string | null {
  if (typeof document === "undefined") return null;
  const match = document.cookie.match(new RegExp(`(?:^|; )${name}=([^;]*)`));
  return match ? decodeURIComponent(match[1]) : null;
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const method = (options.method || "GET").toUpperCase();
  const headers = new Headers(options.headers);
  headers.set("Content-Type", "application/json");

  if (!["GET", "HEAD", "OPTIONS", "TRACE"].includes(method)) {
    const csrfToken = readCookie("csrftoken");
    if (csrfToken) headers.set("X-CSRFToken", csrfToken);
  }

  const res = await fetch(`/api${path}`, {
    ...options,
    headers,
    credentials: "include",
    cache: "no-store",
  });

  if (res.status === 204) return undefined as T;

  const contentType = res.headers.get("content-type") || "";
  const body = contentType.includes("application/json") ? await res.json() : await res.text();

  if (!res.ok) throw new ApiError(res.status, body);
  return body as T;
}

export const api = {
  get: <T>(path: string) => request<T>(path),
  post: <T>(path: string, data?: unknown) =>
    request<T>(path, { method: "POST", body: data !== undefined ? JSON.stringify(data) : undefined }),
};

export async function fetchCsrfToken(): Promise<void> {
  await api.get("/auth/csrf");
}

export interface CurrentUser {
  id: number;
  username: string;
  email: string;
  groups: string[];
  is_superuser: boolean;
}

export async function login(username: string, password: string): Promise<CurrentUser> {
  await fetchCsrfToken();
  return api.post<CurrentUser>("/auth/login", { username, password });
}

export async function logout(): Promise<void> {
  await api.post("/auth/logout");
}

export async function fetchCurrentUser(): Promise<CurrentUser> {
  return api.get<CurrentUser>("/auth/me");
}

export interface Account {
  id: number;
  code: string;
  name: string;
  type: "asset" | "liability" | "equity" | "income" | "expense";
  parent: number | null;
  is_group: boolean;
  is_active: boolean;
}

export async function fetchAccounts(): Promise<Account[]> {
  const data = await api.get<{ results: Account[] }>("/accounts");
  return data.results;
}

export interface LedgerLine {
  date: string;
  narration: string;
  party: string | null;
  debit: string;
  credit: string;
  running_balance: string;
}

export interface LedgerStatement {
  account: { id: number; code: string; name: string };
  opening_balance: string;
  lines: LedgerLine[];
  closing_balance: string;
}

export async function fetchLedgerStatement(accountId: number): Promise<LedgerStatement> {
  return api.get<LedgerStatement>(`/reports/ledger/${accountId}`);
}

export interface JournalLineInput {
  account: number;
  party?: number | null;
  debit: string;
  credit: string;
  description?: string;
}

export async function postJournalEntry(payload: {
  date: string;
  narration?: string;
  lines: JournalLineInput[];
}) {
  return api.post("/journal-entries", payload);
}
