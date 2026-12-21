"use client";
import { useEffect, useState } from "react";
import { api, City, ProcedureT } from "./api";

function useList<T>(path: string) {
  const [items, setItems] = useState<T[]>([]);
  const [failed, setFailed] = useState(false);
  const [attempt, setAttempt] = useState(0);
  useEffect(() => {
    let gone = false;
    api<T[]>(path).then((r) => { if (!gone) setItems(r); }).catch(() => { if (!gone) setFailed(true); });
    return () => { gone = true; };
  }, [path, attempt]);
  const reload = () => { setFailed(false); setAttempt((n) => n + 1); };
  return { items, failed, reload };
}

export const useCities = () => useList<City>("/api/cities").items;
export const useProcedures = () => useList<ProcedureT>("/api/procedures").items;

/** Both pick lists, plus whether loading them failed, so a page can say so and offer a retry. */
export function useCatalog() {
  const c = useList<City>("/api/cities"), p = useList<ProcedureT>("/api/procedures");
  return {
    cities: c.items, procs: p.items, failed: c.failed || p.failed,
    reload: () => { if (c.failed) c.reload(); if (p.failed) p.reload(); },
  };
}

export type GeoStatus = "idle" | "locating" | "ok" | "denied" | "unavailable" | "timeout" | "unsupported";
export type Nearest = { city: string; state: string; tier: number; lat: number; lng: number; distance_km: number; covered: boolean };

/** The device's location, with every failure spelled out so the page can say what went wrong. */
export function useGeo() {
  const [pos, setPos] = useState<{ lat: number; lng: number } | null>(null);
  const [status, setStatus] = useState<GeoStatus>("idle");
  const [nearest, setNearest] = useState<Nearest | null>(null);
  const locate = () => new Promise<{ lat: number; lng: number } | null>((resolve) => {
    if (typeof navigator === "undefined" || !navigator.geolocation) { setStatus("unsupported"); resolve(null); return; }
    setStatus("locating");
    navigator.geolocation.getCurrentPosition(
      (p) => {
        const here = { lat: p.coords.latitude, lng: p.coords.longitude };
        setPos(here); setStatus("ok");
        api<Nearest>(`/api/cities/nearest?lat=${here.lat}&lng=${here.lng}`).then(setNearest).catch(() => setNearest(null));
        resolve(here);
      },
      (e) => { setStatus(e.code === 1 ? "denied" : e.code === 3 ? "timeout" : "unavailable"); resolve(null); },
      { enableHighAccuracy: false, timeout: 12000, maximumAge: 300000 },
    );
  });
  return { pos, status, nearest, locate };
}
