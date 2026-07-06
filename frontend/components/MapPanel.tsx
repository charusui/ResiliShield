"use client";

import { useEffect, useRef } from "react";
import { Resource, DispatchResponse } from "@/types/api";

// Leaflet must only run client-side
let L: typeof import("leaflet") | null = null;

interface MapProps {
  resources: Resource[];
  result: DispatchResponse | null;
}

const RESOURCE_COLORS: Record<string, string> = {
  medical: "#10b981",    // Nominal green
  evacuation: "#f59e0b", // Intervention amber
  supply: "#06b6d4",     // Technical cyan
};

const RESOURCE_CODES: Record<string, string> = {
  medical: "MED",
  evacuation: "EVAC",
  supply: "SUP",
};

// Manila center coordinates
const MANILA_CENTER: [number, number] = [14.5995, 120.9842];

export default function MapPanel({ resources, result }: MapProps) {
  const mapRef = useRef<HTMLDivElement>(null);
  const leafletMapRef = useRef<import("leaflet").Map | null>(null);
  const markersRef = useRef<import("leaflet").LayerGroup | null>(null);
  const sosMarkerRef = useRef<import("leaflet").Marker | null>(null);

  useEffect(() => {
    if (!mapRef.current) return;

    // Guard: Leaflet marks container with _leaflet_id once initialized
    const container = mapRef.current as HTMLDivElement & { _leaflet_id?: number };
    if (container._leaflet_id) return;

    let cancelled = false;

    import("leaflet").then((leaflet) => {
      if (cancelled || !mapRef.current) return;

      const el = mapRef.current as HTMLDivElement & { _leaflet_id?: number };
      if (el._leaflet_id) return;

      L = leaflet.default || (leaflet as unknown as typeof import("leaflet"));

      // @ts-ignore
      delete L.Icon.Default.prototype._getIconUrl;
      L.Icon.Default.mergeOptions({
        iconUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon.png",
        iconRetinaUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-icon-2x.png",
        shadowUrl: "https://unpkg.com/leaflet@1.9.4/dist/images/marker-shadow.png",
      });

      const map = L.map(mapRef.current, {
        center: MANILA_CENTER,
        zoom: 11,
        zoomControl: true,
        attributionControl: true,
      });

      L.tileLayer("https://{s}.tile.openstreetmap.org/{z}/{x}/{y}.png", {
        attribution: '\u00a9 <a href="https://www.openstreetmap.org/copyright">OpenStreetMap</a>',
        maxZoom: 19,
      }).addTo(map);

      leafletMapRef.current = map;
      markersRef.current = L.layerGroup().addTo(map);
    });

    return () => {
      cancelled = true;
      if (leafletMapRef.current) {
        leafletMapRef.current.remove();
        leafletMapRef.current = null;
        markersRef.current = null;
      }
    };
  }, []);

  // Update resource markers when inventory changes
  useEffect(() => {
    if (!leafletMapRef.current || !markersRef.current || !L) return;

    markersRef.current.clearLayers();

    // Track counts per category to generate alphanumeric IDs like [MED-01], [MED-02]
    const counts: Record<string, number> = { medical: 0, evacuation: 0, supply: 0 };

    resources.forEach((r) => {
      if (!L || !markersRef.current) return;

      const typeKey = r.type.toLowerCase();
      counts[typeKey] = (counts[typeKey] || 0) + 1;
      const codePrefix = RESOURCE_CODES[typeKey] || "RES";
      const tagID = `${codePrefix}-${String(counts[typeKey]).padStart(2, "0")}`;
      const color = RESOURCE_COLORS[typeKey] || "#94a3b8";

      const icon = L.divIcon({
        html: `<div class="tactical-marker-tag" style="border-color:${color};color:${color};background:#1a1d20;">[${tagID}]</div>`,
        iconSize: [52, 22],
        iconAnchor: [26, 11],
        popupAnchor: [0, -14],
        className: "",
      });

      const popup = `
        <div style="font-family:'IBM Plex Mono',monospace;background:#111315;color:#edf2f4;padding:10px 12px;border-radius:4px;border:1px solid #282f36;min-width:210px;">
          <div style="font-size:10px;font-weight:700;color:${color};text-transform:uppercase;letter-spacing:0.5px;margin-bottom:6px;border-bottom:1px solid #1f2328;padding-bottom:4px;">
            UNIT ID: ${tagID} &middot; ${r.type.toUpperCase()}
          </div>
          <div style="font-family:'Barlow Semi Condensed',sans-serif;font-size:13.5px;font-weight:600;color:#edf2f4;margin-bottom:4px;line-height:1.2;">
            ${r.name}
          </div>
          <div style="font-size:11px;color:#94a3b8;margin-bottom:8px;line-height:1.4;font-family:system-ui,sans-serif;">
            ${r.description}
          </div>
          <div style="display:flex;justify-content:space-between;font-size:10.5px;border-top:1px solid #1f2328;padding-top:6px;color:#64748b;">
            <span>CAPACITY: <strong style="color:#edf2f4;">${r.capacity}</strong></span>
            <span style="color:${r.status === 'available' ? '#10b981' : '#f59e0b'};font-weight:700;">[${r.status.toUpperCase()}]</span>
          </div>
        </div>
      `;

      L.marker([r.lat, r.lon], { icon })
        .bindPopup(popup, { className: "custom-popup", maxWidth: 280 })
        .addTo(markersRef.current!);
    });
  }, [resources]);

  // Add/update SOS marker when a dispatch result arrives
  useEffect(() => {
    if (!leafletMapRef.current || !L) return;

    if (sosMarkerRef.current) {
      sosMarkerRef.current.remove();
      sosMarkerRef.current = null;
    }

    if (!result || !result.extracted_lat || !result.extracted_lon) return;

    const lat = result.extracted_lat;
    const lon = result.extracted_lon;

    const sosIcon = L.divIcon({
      html: `<div class="tactical-sos-marker">[SOS ACTIVE]</div>`,
      iconSize: [76, 26],
      iconAnchor: [38, 13],
      popupAnchor: [0, -16],
      className: "",
    });

    const priority = result.priority_score || "?";
    const category = (result.emergency_category || "UNKNOWN HAZARD").toUpperCase();
    const location = result.extracted_location || "UNKNOWN LOCATION";

    const popup = `
      <div style="font-family:'IBM Plex Mono',monospace;background:#111315;color:#edf2f4;padding:12px 14px;border-radius:4px;border:1px solid #dc2626;min-width:230px;box-shadow:0 4px 20px rgba(0,0,0,0.9);">
        <div style="font-size:10px;font-weight:700;color:#dc2626;text-transform:uppercase;letter-spacing:0.5px;margin-bottom:6px;border-bottom:1px solid #282f36;padding-bottom:4px;">
          [ EMERGENCY ALERT : ACTIVE SOS ]
        </div>
        <div style="font-family:'Barlow Semi Condensed',sans-serif;font-size:14px;font-weight:700;color:#edf2f4;margin-bottom:6px;line-height:1.2;">
          LOCATION: ${location}
        </div>
        <div style="font-size:11px;color:#94a3b8;margin-bottom:4px;">
          TYPE: <strong style="color:#edf2f4;">${category}</strong>
        </div>
        <div style="font-size:11px;color:#94a3b8;margin-bottom:6px;">
          PRIORITY: <strong style="color:#dc2626;">PRIORITY ${priority} / 10</strong>
        </div>
        ${result.extracted_people_count ? `<div style="font-size:10.5px;color:#f59e0b;border-top:1px solid #282f36;padding-top:6px;margin-top:6px;font-weight:600;">ESTIMATED AFFECTED: ${result.extracted_people_count}</div>` : ""}
      </div>
    `;

    const marker = L.marker([lat, lon], { icon: sosIcon })
      .bindPopup(popup, { className: "custom-popup" })
      .addTo(leafletMapRef.current!);

    sosMarkerRef.current = marker;

    leafletMapRef.current!.setView([lat, lon], 13, { animate: true });
  }, [result]);

  return (
    <div className="bay-container map-panel">
      <div className="bay-header">
        <span>BAY 2: LIVE EMERGENCY MAP — METRO MANILA</span>
        <span className="bay-header-tag">[GPS ONLINE]</span>
      </div>

      <div className="map-surface-container">
        <div className="map-telemetry-overlay">
          <div className="telemetry-box">
            <span>SECTOR: <strong className="telemetry-val">MM-01</strong></span>
            <span>ACTIVE UNITS: <strong className="telemetry-val">{resources.length}</strong></span>
          </div>
          <div className="telemetry-box">
            <span>CENTER: <strong className="telemetry-val">14.5995° N, 120.9842° E</strong></span>
          </div>
        </div>

        <div ref={mapRef} className="leaflet-map" />
      </div>
    </div>
  );
}
