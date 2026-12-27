// Only the server's validated session identity can open the authenticated shell.
import type { Me } from "./api";

export const SESSION_DEADLINE_MS = 8000;

export function isSessionIdentity(value: unknown): value is Me {
  if (!value || typeof value !== "object") return false;
  const m = value as Partial<Me>;
  return typeof m.id === "number" && Number.isSafeInteger(m.id) && m.id > 0 &&
    typeof m.email === "string" && m.email.length > 0 &&
    typeof m.tenant === "string" && m.tenant.length > 0 &&
    (m.role === "hunter" || m.role === "sponsor" || m.role === "judge" || m.role === "admin");
}

export function sameSessionIdentity(expected: Me, actual: unknown): boolean {
  return isSessionIdentity(actual) && expected.id === actual.id &&
    expected.tenant === actual.tenant && expected.role === actual.role && expected.email === actual.email;
}

// A deadline, not a simulated boot delay. Cancellation also invalidates late responses.
export function sessionDeadline(ms = SESSION_DEADLINE_MS) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), ms);
  return {
    signal: controller.signal,
    dispose: () => clearTimeout(timer),
    cancel: () => { clearTimeout(timer); controller.abort(); },
  };
}
