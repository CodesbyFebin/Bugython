export type Role = "hunter" | "sponsor" | "judge" | "admin";
export type Me = { id: number; email: string; role: Role; tenant: string };

const KEY = "bb.token";
let token: string | null = localStorage.getItem(KEY);

export function setToken(t: string | null) {
  token = t;
  if (t) localStorage.setItem(KEY, t);
  else localStorage.removeItem(KEY);
}
export function hasToken() {
  return !!token;
}

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

export async function api<T = any>(path: string, body?: unknown, signal?: AbortSignal): Promise<T> {
  const r = await fetch(path, {
    method: body === undefined ? "GET" : "POST",
    signal,
    headers: {
      ...(token ? { Authorization: "Bearer " + token } : {}),
      ...(body === undefined ? {} : { "content-type": "application/json" }),
    },
    body: body === undefined ? undefined : JSON.stringify(body),
  });
  const j = await r.json().catch(() => ({}));
  if (!r.ok) throw new ApiError((j as any).error || `Request failed (${r.status})`, r.status);
  return j as T;
}

export type Challenge = {
  id: string;
  title: string;
  track: string;
  scope: string;
  pool_inr: number;
  deadline: number;
  status: string;
  tenant: string;
  authorized: boolean;
  joined?: boolean;
};

export type Submission = {
  id: number;
  challenge_id: string;
  tenant: string;
  hunter_id: number;
  title: string;
  vtype: string;
  endpoint: string;
  target: string;
  score: number;
  vector: string;
  status: string;
  receipt: string;
  created: number;
  duplicates?: number[];
  decision_receipt?: string | null;
  fix?: string | null;
};

export type Stats = {
  submissions: Record<string, number>;
  total_submissions: number;
  challenges: number;
  ledger_total_inr: number;
  ledger_points: number;
  ledger_entries: number;
};

export type LedgerRow = { id: number; submission_id: number; points: number; amount_inr: number; created: number; title: string };
export type EventLog = { count: number; head: string; events: { payload: any; sha256: string; signature: string }[] };
export type LeaderRow = { email: string; points: number; validated: number; earned: number };
