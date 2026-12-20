"use client";
import { useEffect, useState } from "react";
import { api, City, ProcedureT } from "./api";

export function useCities() {
  const [cities, setCities] = useState<City[]>([]);
  useEffect(() => { api<City[]>("/api/cities").then(setCities).catch(() => {}); }, []);
  return cities;
}

export function useProcedures() {
  const [procs, setProcs] = useState<ProcedureT[]>([]);
  useEffect(() => { api<ProcedureT[]>("/api/procedures").then(setProcs).catch(() => {}); }, []);
  return procs;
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
