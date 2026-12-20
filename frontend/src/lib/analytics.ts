/**
 * Privacy-safe product analytics.
 *
 * Only *which step* a person used is sent, never what they typed: no symptoms, quotation or report
 * text, no names, no health profile. Autocapture and session recording are off, so clicks and screens
 * are not recorded either. Events are derived from the API path in one place (`trackApi`), so a new
 * page can't leak text by accident.
 */
import posthog from "posthog-js";

const TOKEN = process.env.NEXT_PUBLIC_POSTHOG_PROJECT_TOKEN;
const HOST = process.env.NEXT_PUBLIC_POSTHOG_HOST;
let ready = false;

export function initAnalytics() {
  if (ready || typeof window === "undefined") return;
  // Local dev runs stay out of PostHog unless asked for, to save the event quota.
  if (process.env.NODE_ENV === "development" && process.env.NEXT_PUBLIC_POSTHOG_IN_DEV !== "1") return;
  if (!TOKEN || !HOST) {
    if (process.env.NODE_ENV === "development") {
      const v = !TOKEN ? "NEXT_PUBLIC_POSTHOG_PROJECT_TOKEN" : "NEXT_PUBLIC_POSTHOG_HOST";
      console.error(`${v} variable required by PostHog is missing or un-configured, this causes events to be silently missed. This error stops appearing once ${v} is configured`);
    }
    return;
  }
  posthog.init(TOKEN, {
    api_host: HOST,
    defaults: "2026-08-30",
    autocapture: false,
    // Keep ingestion small: only our five step events, no automatic pageviews, flags or heatmaps.
    capture_pageview: false,
    capture_pageleave: false,
    advanced_disable_flags: true,
    capture_heatmaps: false,
    capture_performance: false,
    capture_exceptions: false,
    disable_web_experiments: true,
    disable_session_recording: true,
    capture_dead_clicks: false,
    disable_surveys: true,
    person_profiles: "identified_only",
    mask_all_text: true,
    mask_all_element_attributes: true,
  });
  ready = true;
}

type Props = Record<string, string | number | boolean | null | undefined>;

export function track(event: string, props: Props = {}) {
  initAnalytics();
  if (!ready) return;
  try {
    posthog.capture(event, { ...props, platform: (window as { Capacitor?: unknown }).Capacitor ? "android" : "web" });
  } catch {
    /* analytics must never break the app */
  }
}

/** Maps a successful API call to a funnel step. Only enums and counts leave the device. */
// eslint-disable-next-line @typescript-eslint/no-explicit-any -- response shapes vary per endpoint
export function trackApi(path: string, method: string, body: any, res: any) {
  initAnalytics();
  if (!ready || path.startsWith("/api/admin") || path.startsWith("/api/medic")) return;
  const p = path.split("?")[0];
  const q = new URLSearchParams(path.split("?")[1] ?? "");
  if (method === "GET") {
    if (p === "/api/facilities") track("care_searched", { mode: "hospitals", emergency: q.get("emergency") === "true", results: res?.results?.length });
    else if (p === "/api/doctors") track("care_searched", { mode: "doctors", results: res?.count });
    return;
  }
  switch (p) {
    case "/api/assistant/chat":
      return track("assistant_asked", { urgency: res?.urgency, language: res?.language, specialty: res?.specialties?.[0]?.specialty });
    case "/api/estimate":
      return track("estimate_viewed", { procedure: body?.procedure_code, hospital_type: body?.hospital_category, confidence: res?.confidence?.level });
    case "/api/compare":
      return track("hospitals_compared", { procedure: body?.procedure_code, results: res?.results?.length });
    case "/api/journey/optimize":
      return track("journey_compared", { results: res?.results?.length });
    case "/api/quote/analyze":
      return track("quote_checked", { warning_level: res?.warning?.level, flags: res?.warning?.flags?.length });
    case "/api/scan":
      return track("document_scanned", { kind: body?.mime === "application/pdf" ? "pdf" : "photo" });
    case "/api/reports/summarize":
      return track("report_summarized");
    case "/api/plans":
    case "/api/journey/save":
      return track("plan_saved", { source: p === "/api/plans" ? "plans" : "journey" });
  }
  if (/^\/api\/plans\/\d+\/items$/.test(p)) track("plan_saved", { source: "item" });
}

// Start as soon as any page loads the API helper, so page views are counted too.
initAnalytics();
