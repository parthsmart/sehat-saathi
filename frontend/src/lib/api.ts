import { trackApi } from "./analytics";

export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

/** Random ID kept on this device, so its plans, medicines and health profile are not shared with other visitors. */
let memoryId = "";
function deviceId(): string {
  const make = () => Array.from(crypto.getRandomValues(new Uint8Array(16)), (b) => b.toString(16).padStart(2, "0")).join("");
  try {
    const saved = localStorage.getItem("ss-device");
    if (saved) return saved;
    memoryId ||= make();
    localStorage.setItem("ss-device", memoryId);
  } catch { memoryId ||= make(); }
  return memoryId;
}

/** Admin passcode, kept only until the tab closes. */
let passcode = "";
export const adminPasscode = {
  get: () => { try { return sessionStorage.getItem("ss-admin") ?? passcode; } catch { return passcode; } },
  set: (v: string) => {
    passcode = v;
    try { if (v) sessionStorage.setItem("ss-admin", v); else sessionStorage.removeItem("ss-admin"); } catch { /* memory only */ }
  },
};

export class ApiError extends Error {
  constructor(message: string, public status: number) { super(message); }
}

// eslint-disable-next-line @typescript-eslint/no-explicit-any -- callers may opt out of typing
export async function api<T = any>(
  path: string,
  opts: { method?: string; body?: unknown; admin?: boolean } = {},
): Promise<T> {
  const headers: Record<string, string> = { "Content-Type": "application/json", "X-User-Id": deviceId() };
  if (opts.admin) headers["X-Admin-Passcode"] = adminPasscode.get();
  const res = await fetch(`${API_URL}${path}`, {
    method: opts.method ?? (opts.body ? "POST" : "GET"),
    headers,
    body: opts.body ? JSON.stringify(opts.body) : undefined,
  });
  if (!res.ok) {
    const detail = await res.json().catch(() => ({}));
    throw new ApiError(detail.detail ? JSON.stringify(detail.detail) : `Request failed (${res.status})`, res.status);
  }
  const data = await res.json();
  trackApi(path, opts.method ?? (opts.body ? "POST" : "GET"), opts.body, data);
  return data;
}

const INR = new Intl.NumberFormat("en-IN", { maximumFractionDigits: 0 });
/** Indian grouping: ₹1,25,000. */
export const inr = (n: number | null | undefined) => (n == null ? "—" : "₹" + INR.format(Math.round(n)));

export const ROOMS = [
  { value: "general", label: "General ward" },
  { value: "semi_private", label: "Semi-private" },
  { value: "private", label: "Private room" },
  { value: "deluxe", label: "Deluxe" },
];

export const CATEGORIES = [
  { value: "government", label: "Government" },
  { value: "trust", label: "Charitable / trust" },
  { value: "private", label: "Private" },
  { value: "corporate", label: "Corporate / super-speciality" },
];

export type City = { name: string; state: string; tier: number; lat: number; lng: number };
export type ProcedureT = { code: string; name: string; name_hi: string; category: string; specialty: string };
export type Facility = {
  id: number; name: string; city: string; facility_type: string; category: string; lat: number; lng: number;
  address: string; phone: string; rating: number; nabh: boolean; emergency_24x7: boolean; source?: string; accepts_pmjay: boolean; pmjay_empanelled?: boolean | null; pmjay_source?: string; pmjay_as_of?: string; evidence?: import("@/components/HospitalChecks").Evidence;
  specialties: string[]; services: string[]; distance_km: number | null; price: number | null;
};
