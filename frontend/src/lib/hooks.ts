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

export function useLocation(defaultCity?: City) {
  const [loc, setLoc] = useState<{ lat: number; lng: number; source: string } | null>(null);
  const locate = () =>
    navigator.geolocation?.getCurrentPosition(
      (p) => setLoc({ lat: p.coords.latitude, lng: p.coords.longitude, source: "gps" }),
      () => {},
    );
  useEffect(() => {
    if (!loc && defaultCity) setLoc({ lat: defaultCity.lat, lng: defaultCity.lng, source: defaultCity.name });
  }, [defaultCity, loc]);
  return { loc, setLoc, locate };
}
