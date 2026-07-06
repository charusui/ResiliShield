"use client";

import { useState, useEffect, useCallback, useRef } from "react";
import dynamic from "next/dynamic";
import AgentFeed from "@/components/AgentFeed";
import ActionBar from "@/components/ActionBar";
import { dispatchMessage, getInventory } from "@/lib/api";
import { runClientPipeline } from "@/lib/clientPipeline";
import { DispatchResponse, Resource, AgentStep } from "@/types/api";

// Dynamic import for Leaflet map (client-side only)
const MapPanel = dynamic(() => import("@/components/MapPanel"), {
  ssr: false,
  loading: () => (
    <div className="bay-container map-panel">
      <div className="bay-header">
        <span>BAY 2: LIVE EMERGENCY MAP — METRO MANILA</span>
        <span className="bay-header-tag">[LOADING...]</span>
      </div>
      <div className="console-idle" style={{ background: "#0d0f11", flex: 1 }}>
        <div className="idle-bezel-box">
          <div className="idle-status-text">[ LOADING MAP ]</div>
          <div style={{ fontSize: "11px", color: "var(--text-faint)" }}>
            Loading OpenStreetMap tiles...
          </div>
        </div>
      </div>
    </div>
  ),
});

export default function Home() {
  const [resources, setResources] = useState<Resource[]>([]);
  const [result, setResult] = useState<DispatchResponse | null>(null);
  const [steps, setSteps] = useState<AgentStep[]>([]);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [backendOnline, setBackendOnline] = useState<boolean | null>(null);
  const [apiKey, setApiKey] = useState("");
  const retryTimerRef = useRef<ReturnType<typeof setTimeout> | null>(null);

  const loadInventory = useCallback((attempt = 0) => {
    getInventory()
      .then((inv) => {
        setResources(inv.resources);
      })
      .catch(() => {});

    if (typeof window !== "undefined" && window.location.hostname !== "localhost" && window.location.hostname !== "127.0.0.1") {
      setBackendOnline(false);
      return;
    }

    fetch("http://localhost:8000/api/health")
      .then((res) => setBackendOnline(res.ok))
      .catch(() => {
        setBackendOnline(false);
        if (attempt < 5) {
          const delay = Math.min(2000 * Math.pow(2, attempt), 16000);
          retryTimerRef.current = setTimeout(() => loadInventory(attempt + 1), delay);
        }
      });
  }, []);

  useEffect(() => {
    if (typeof window !== "undefined") {
      const savedKey = localStorage.getItem("gemini_api_key");
      if (savedKey) setApiKey(savedKey);
    }
    loadInventory();
    return () => {
      if (retryTimerRef.current) clearTimeout(retryTimerRef.current);
    };
  }, [loadInventory]);

  const handleDispatch = useCallback(async (msg: string) => {
    setIsLoading(true);
    setError(null);
    setResult(null);
    setSteps([]);

    try {
      let response: DispatchResponse;
      if (apiKey.trim()) {
        // Run 100% Client-Side Serverless Pipeline directly in browser!
        response = await runClientPipeline(msg, apiKey.trim(), (step) => {
          setSteps((prev) => [...prev, step]);
        });
      } else {
        response = await dispatchMessage(msg);
        setBackendOnline(true);
        const allSteps = response.steps || [];
        if (allSteps.length > 0) {
          for (let i = 0; i < allSteps.length; i++) {
            setSteps((prev) => [...prev, allSteps[i]]);
            if (i < allSteps.length - 1) {
              await new Promise((r) => setTimeout(r, 600));
            }
          }
        }
      }

      setResult(response);
      setIsLoading(false);

      getInventory()
        .then((inv) => setResources(inv.resources))
        .catch(() => {});
    } catch (err: unknown) {
      setIsLoading(false);
      const errMsg = err instanceof Error ? err.message : "Unknown error";
      if (!apiKey.trim() && backendOnline === false) {
        setError(`CONNECTION FAILED: Backend server unreachable. Enter a Gemini API Key in the top right console to enable client-side execution.`);
      } else {
        setError(`MESSAGE FAILED TO SEND: ${errMsg}`);
      }
    }
  }, [apiKey, backendOnline]);

  return (
    <div className="app-shell">
      {/* EOC Hardware Telemetry Bezel */}
      <header className="eoc-telemetry-bezel">
        <div className="bezel-left">
          <div className="bezel-brand">
            <span title="Computer-Aided Dispatch">RESILISHIELD CAD (Computer-Aided Dispatch) CONSOLE</span>
            <span className="bezel-tag" title="Emergency Operations Center">v1.0 EOC (Emergency Operations Center)</span>
          </div>
        </div>

        <div className="bezel-right">
          <div className="telemetry-indicator" style={{ display: "flex", alignItems: "center", gap: "6px" }}>
            <span style={{ color: "var(--text-faint)", fontSize: "11px", fontWeight: 600 }}>GEMINI API KEY:</span>
            <input
              type="password"
              placeholder="Paste Gemini API Key..."
              value={apiKey}
              onChange={(e) => {
                setApiKey(e.target.value);
                if (typeof window !== "undefined") {
                  if (e.target.value.trim()) localStorage.setItem("gemini_api_key", e.target.value);
                  else localStorage.removeItem("gemini_api_key");
                }
              }}
              style={{
                background: "#111315",
                border: "1px solid var(--eoc-line)",
                color: "var(--text-readout)",
                fontFamily: "var(--font-mono)",
                fontSize: "11px",
                padding: "3px 8px",
                borderRadius: "3px",
                width: "170px",
              }}
            />
          </div>

          <div className="telemetry-indicator">
            <span>LOCATION: <strong style={{ color: "var(--text-readout)" }}>METRO MANILA</strong></span>
          </div>

          <div className="telemetry-indicator">
            <span>RESCUE UNITS: <strong style={{ color: "var(--text-readout)" }}>{resources.length}</strong></span>
          </div>

          <div className="telemetry-indicator">
            {apiKey.trim() ? (
              <>
                <span className="status-dot status-dot--nominal" />
                <span style={{ color: "var(--signal-nominal)", fontWeight: 700 }}>CLIENT EXECUTION MODE</span>
                <span style={{ color: "var(--text-secondary)", fontSize: "10.5px" }}>STATUS: READY</span>
              </>
            ) : backendOnline === false ? (
              <>
                <span className="status-dot status-dot--offline" />
                <span style={{ color: "var(--signal-hazard)", fontWeight: 700 }}>SERVER OFFLINE</span>
                <span style={{ color: "var(--text-faint)", fontSize: "10.5px" }}>API KEY REQUIRED</span>
              </>
            ) : backendOnline === true ? (
              <>
                <span className="status-dot status-dot--nominal" />
                <span style={{ color: "var(--signal-nominal)", fontWeight: 700 }}>SYSTEM ONLINE</span>
                <span style={{ color: "var(--text-secondary)", fontSize: "10.5px" }}>LATENCY: &lt;16ms</span>
              </>
            ) : (
              <>
                <span className="status-dot status-dot--interlock" />
                <span style={{ color: "var(--signal-interlock)" }}>CONNECTING...</span>
              </>
            )}
          </div>
        </div>
      </header>

      {/* Error Alert Banner */}
      {error && (
        <div
          style={{
            background: "#1a0d0d",
            borderBottom: "1px solid #dc2626",
            color: "#f87171",
            padding: "8px 16px",
            fontFamily: "var(--font-mono)",
            fontSize: "11.5px",
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            flexShrink: 0,
            zIndex: 15,
          }}
        >
          <div style={{ display: "flex", gap: "10px", alignItems: "center" }}>
            <span style={{ fontWeight: 800, color: "#dc2626" }}>[TELEMETRY ERROR]</span>
            <span>{error}</span>
          </div>
          <button
            onClick={() => setError(null)}
            style={{
              background: "none",
              border: "none",
              color: "#f87171",
              cursor: "pointer",
              fontWeight: 700,
            }}
          >
            [DISMISS]
          </button>
        </div>
      )}

      {/* Main Three-Bay Command Console Grid */}
      <main className="dashboard-grid">
        <ActionBar onSubmit={handleDispatch} isLoading={isLoading} />
        <MapPanel resources={resources} result={result} />
        <AgentFeed steps={steps} result={result} isLoading={isLoading} />
      </main>
    </div>
  );
}
