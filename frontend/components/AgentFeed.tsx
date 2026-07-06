"use client";

import { useEffect, useRef } from "react";
import { AgentStep, DispatchResponse } from "@/types/api";

interface AgentFeedProps {
  steps: AgentStep[];
  result: DispatchResponse | null;
  isLoading: boolean;
}

// EOC Operational node terminology mapping
const AGENT_NODE_LABELS: Record<string, string> = {
  "Signal Interceptor":    "[STEP 1 : TRANSLATION & DETAILS]",
  "Triage Commander":      "[STEP 2 : EMERGENCY CLASSIFICATION]",
  "Logistics Director":    "[STEP 3 : RESCUE TEAM ASSIGNMENT]",
  "Terrain Analyst":       "[STEP 4 : ROUTE & FLOOD SAFETY]",
  "Adversarial Validator": "[STEP 5 : FINAL SAFETY VERIFICATION]",
};

function formatTimestamp(ts: string): string {
  try {
    const d = new Date(ts);
    return d.toLocaleTimeString("en-US", {
      hour12: false,
      hour: "2-digit",
      minute: "2-digit",
      second: "2-digit",
    });
  } catch {
    return ts || "00:00:00";
  }
}

function LedgerEntry({ step, index }: { step: AgentStep; index: number }) {
  const nodeLabel = AGENT_NODE_LABELS[step.agent] || `[STEP : ${step.agent.toUpperCase()}]`;
  const isRejected = step.output_summary.toUpperCase().includes("REJECTED") || step.output_summary.toUpperCase().includes("FAILED");
  const isApproved = step.output_summary.toUpperCase().includes("PASSED") || step.output_summary.toUpperCase().includes("APPROVED") || step.output_summary.toUpperCase().includes("VERIFIED");
  const isWarning = step.output_summary.toUpperCase().includes("CONCERN") || step.output_summary.toUpperCase().includes("OVERRIDE");

  let borderClass = "ledger-entry--default";
  if (isRejected) borderClass = "ledger-entry--hazard";
  else if (isWarning) borderClass = "ledger-entry--interlock";
  else if (isApproved || step.agent === "Terrain Analyst") borderClass = "ledger-entry--nominal";

  return (
    <div className={`ledger-entry ${borderClass}`} style={{ animationDelay: `${index * 0.05}s` }}>
      <div className="entry-header">
        <span className="entry-source">{nodeLabel}</span>
        <span className="entry-timestamp">{formatTimestamp(step.timestamp)}</span>
      </div>
      <div className="entry-body">
        <div className="entry-io-row" style={{ marginBottom: "6px" }}>
          <span className="io-tag">INPUT:</span>
          <span className="io-val-input">{step.input_summary}</span>
        </div>
        <div className="entry-thought-box">
          <div className="thought-label">[ REASONING &amp; DECISION ]</div>
          <pre className="thought-content">{step.output_summary}</pre>
        </div>
      </div>
    </div>
  );
}

function SafetyInterlockBar({ result }: { result: DispatchResponse }) {
  const verdict = result.validator_verdict;
  const retryCount = result.retry_count || 0;
  const isRejected = verdict === "rejected" || retryCount > 0;
  const isConcern = verdict === "approved_with_concerns" || result.status === "degraded";

  if (!isRejected && !isConcern) {
    return (
      <div className="safety-interlock-bar" style={{ background: "rgba(16, 185, 129, 0.12)", borderColor: "var(--signal-nominal)" }}>
        <div className="interlock-title" style={{ color: "var(--signal-nominal)" }}>
          <span>[ SAFETY CHECK PASSED — PLAN VERIFIED ]</span>
          <span>[ CONFIDENCE: 7/10 ]</span>
        </div>
        <div className="interlock-reason">
          All rescue routes, water depths, and assigned vehicles have been verified against flood maps. Plan is approved for immediate rescue operations.
        </div>
      </div>
    );
  }

  const reasonText = isRejected
    ? "Route safety issue detected during flood map check. Water depth or road conditions exceed safe limits for assigned vehicles."
    : "Rescue plan approved with warnings. Teams should proceed with caution due to severe weather and potential road obstructions.";

  return (
    <div className="safety-interlock-bar">
      <div className="interlock-title">
        <span>{isRejected ? "[ SAFETY WARNING — ROUTE HAZARD DETECTED ]" : "[ APPROVED WITH WARNINGS — PROCEED WITH CAUTION ]"}</span>
        <span>{isRejected ? `RETRY COUNT: ${String(retryCount).padStart(2, "0")} / 02` : "[ VERIFIED WITH WARNINGS ]"}</span>
      </div>
      <div className="interlock-reason">
        {reasonText}
      </div>
    </div>
  );
}

function FieldDirectiveBox({ plan, result }: { plan: string; result: DispatchResponse }) {
  const priority = result.priority_score || "?";
  const category = (result.emergency_category || "GENERAL EMERGENCY").toUpperCase();

  return (
    <div className="field-directive-box">
      <div className="directive-header">
        <span>[ ACTION PLAN &amp; RESCUE ORDERS ]</span>
        <span>CATEGORY: {category} | PRIORITY: {priority}/10</span>
      </div>
      <pre className="directive-content">{plan}</pre>
    </div>
  );
}

export default function AgentFeed({ steps, result, isLoading }: AgentFeedProps) {
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [steps, result, isLoading]);

  const isEmpty = steps.length === 0 && !isLoading && !result;

  return (
    <div className="bay-container ledger-panel">
      <div className="bay-header">
        <span>BAY 3: AI REASONING &amp; ACTION PLAN</span>
        <span className="bay-header-tag">[RECORD]</span>
      </div>

      <div className="ledger-stream">
        {result && (
          <div style={{ marginBottom: "16px", borderBottom: "1px dashed var(--eoc-line)", paddingBottom: "12px" }}>
            <SafetyInterlockBar result={result} />
            {result.final_plan && <FieldDirectiveBox plan={result.final_plan} result={result} />}
          </div>
        )}

        {isEmpty && (
          <div className="console-idle">
            <div className="idle-bezel-box">
              <div className="idle-status-text">[ WAITING FOR EMERGENCY MESSAGE ]</div>
              <div style={{ fontSize: "11px", color: "var(--text-faint)", maxWidth: "260px", lineHeight: "1.5" }}>
                Enter or select an emergency message in Bay 1 to start the automated 5-step rescue planning and safety verification process.
              </div>
            </div>
          </div>
        )}

        {steps.map((step, i) => (
          <LedgerEntry key={`${step.agent}-${i}-${step.timestamp}`} step={step} index={i} />
        ))}

        {isLoading && (
          <div className="processing-telemetry">
            <span>
              {steps.length === 0 && "[ STEP 1 : TRANSLATING AND EXTRACTING DETAILS... ]"}
              {steps.length === 1 && "[ STEP 2 : ASSESSING PRIORITY AND EMERGENCY TYPE... ]"}
              {steps.length === 2 && "[ STEP 3 : ASSIGNING RESCUE TEAMS AND VEHICLES... ]"}
              {steps.length === 3 && "[ STEP 4 : CHECKING SAFE ROUTES AND FLOOD DEPTHS... ]"}
              {steps.length >= 4 && "[ STEP 5 : RUNNING FINAL SAFETY VERIFICATION... ]"}
            </span>
            <span className="telemetry-spinner" />
          </div>
        )}

        <div ref={bottomRef} />
      </div>
    </div>
  );
}
