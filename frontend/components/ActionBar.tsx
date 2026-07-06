"use client";

import { useState } from "react";

const SCENARIO_INJECTIONS = [
  {
    code: "SIT-01",
    label: "MARIKINA FLOOD ENTRAPMENT",
    message:
      "Tulong! Baha na sa aming barangay sa Marikina. Halos 50 tao ang naiipit sa bubong ng kanilang mga bahay. Kailangan namin ng bangka at rescue team agad!",
  },
  {
    code: "SIT-02",
    label: "SHAW BLVD BUILDING COLLAPSE",
    message:
      "URGENT: Building collapse at Shaw Boulevard corner EDSA, Pasig City. At least 15 people trapped. Need ambulances and rescue equipment immediately!",
  },
  {
    code: "SIT-03",
    label: "POBLACION DEPOT SHORTAGE",
    message:
      "Makati evacuation center critically low on supplies. Over 200 displaced families need food, clean water, medicine, and infant formula. Barangay Poblacion.",
  },
];

interface ActionBarProps {
  onSubmit: (message: string) => void;
  isLoading: boolean;
}

export default function ActionBar({ onSubmit, isLoading }: ActionBarProps) {
  const [message, setMessage] = useState("");

  const handleSubmit = (e: React.FormEvent) => {
    e.preventDefault();
    if (!message.trim() || isLoading) return;
    onSubmit(message.trim());
  };

  return (
    <div className="bay-container">
      <div className="bay-header">
        <span>BAY 1: EMERGENCY INPUT &amp; TRIAGE</span>
        <span className="bay-header-tag">[INPUT]</span>
      </div>

      <div className="intake-panel">
        <div>
          <div className="intake-section-label">SIMULATED EMERGENCY SCENARIOS</div>
          <div className="scenario-injections">
            {SCENARIO_INJECTIONS.map((scen) => (
              <button
                key={scen.code}
                type="button"
                className="inject-btn"
                onClick={() => setMessage(scen.message)}
                disabled={isLoading}
              >
                <span className="inject-code">[{scen.code}]</span>
                <span>{scen.label}</span>
              </button>
            ))}
          </div>
        </div>

        <form onSubmit={handleSubmit} className="intake-form">
          <div className="intake-section-label">EMERGENCY MESSAGE INPUT</div>
          <textarea
            className="telemetry-textarea"
            value={message}
            onChange={(e) => setMessage(e.target.value)}
            placeholder="Enter emergency message in any regional language (Tagalog, English, Cebuano)..."
            disabled={isLoading}
            maxLength={2000}
          />
          <div className="intake-footer">
            <span className="char-counter">
              {message.length} / 2000 CHARS
            </span>
            <button
              type="submit"
              className={`transmit-btn ${isLoading ? "transmit-btn--processing" : ""}`}
              disabled={!message.trim() || isLoading}
            >
              {isLoading ? (
                <>
                  <span className="telemetry-spinner" />
                  <span>SENDING...</span>
                </>
              ) : (
                <span>[ SEND EMERGENCY MESSAGE ]</span>
              )}
            </button>
          </div>
        </form>
      </div>
    </div>
  );
}
