"use client";
import { MapContainer, TileLayer, CircleMarker, Popup, useMap } from "react-leaflet";
import { useEffect } from "react";
import type { Facility } from "@/lib/api";
import { inr } from "@/lib/api";
import { useT, type TKey } from "@/lib/i18n";

const COLORS: Record<string, string> = { government: "#2563eb", trust: "#9333ea", private: "#0f8a6f", corporate: "#ea580c" };

function Recenter({ lat, lng }: { lat: number; lng: number }) {
  const map = useMap();
  useEffect(() => { map.setView([lat, lng], 12); }, [lat, lng, map]);
  return null;
}

// Leaflet measures its container once. If the map starts hidden (mobile list view,
// Android WebView first paint) it renders gray until resized, so re-measure whenever
// the container's size changes.
function AutoResize() {
  const map = useMap();
  useEffect(() => {
    const el = map.getContainer();
    const ro = new ResizeObserver(() => map.invalidateSize());
    ro.observe(el);
    const t = setTimeout(() => map.invalidateSize(), 250);
    return () => { ro.disconnect(); clearTimeout(t); };
  }, [map]);
  return null;
}

export default function FacilityMap({ center, facilities, onSelect }: {
  center: { lat: number; lng: number }; facilities: Facility[]; onSelect?: (f: Facility) => void;
}) {
  const { t, lang } = useT();
  return (
    <MapContainer center={[center.lat, center.lng]} zoom={12} className="h-[420px] w-full rounded-2xl">
      <TileLayer attribution='&copy; OpenStreetMap contributors' url="https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png" />
      <Recenter lat={center.lat} lng={center.lng} />
      <AutoResize />
      <CircleMarker center={[center.lat, center.lng]} radius={7} pathOptions={{ color: "#111", fillOpacity: 1 }}>
        <Popup>{lang === "hi" ? "आप यहाँ हैं" : "You are here"}</Popup>
      </CircleMarker>
      {facilities.map((f) => (
        <CircleMarker key={f.id} center={[f.lat, f.lng]} radius={f.facility_type === "hospital" ? 9 : 6}
          pathOptions={{ color: COLORS[f.category] ?? "#0f8a6f", fillOpacity: 0.7 }}
          eventHandlers={{ click: () => onSelect?.(f) }}>
          <Popup>
            <b>{f.name}</b><br />{t(`c.cat.${f.category}` as TKey)} · {t(`d.${f.facility_type}` as TKey)}{f.rating != null && <> · ★ {f.rating}</>}
            {f.price != null && <><br />{lang === "hi" ? "कीमत" : "Price"}: {inr(f.price)}</>}
          </Popup>
        </CircleMarker>
      ))}
    </MapContainer>
  );
}
