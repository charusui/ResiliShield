// lib/api.ts — Frontend API client

import { DispatchResponse, InventoryResponse, HealthResponse } from "@/types/api";
import { DEFAULT_INVENTORY } from "@/lib/clientPipeline";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

function isRemoteWeb(): boolean {
  return typeof window !== "undefined" && window.location.hostname !== "localhost" && window.location.hostname !== "127.0.0.1";
}

export async function dispatchMessage(message: string): Promise<DispatchResponse> {
  if (isRemoteWeb()) {
    throw new Error("CONNECTION FAILED: Backend server unreachable. Enter a Gemini API Key in the top right console to enable client-side execution.");
  }

  const res = await fetch(`${API_BASE}/api/dispatch`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ message }),
  });

  if (!res.ok) {
    const errorText = await res.text();
    throw new Error(`Dispatch failed (${res.status}): ${errorText}`);
  }

  return res.json();
}

export async function getInventory(): Promise<InventoryResponse> {
  if (isRemoteWeb()) {
    return { resources: DEFAULT_INVENTORY, count: DEFAULT_INVENTORY.length };
  }

  try {
    const res = await fetch(`${API_BASE}/api/inventory`);
    if (!res.ok) throw new Error(`Inventory fetch failed: ${res.status}`);
    return await res.json();
  } catch {
    return { resources: DEFAULT_INVENTORY, count: DEFAULT_INVENTORY.length };
  }
}

export async function getHealth(): Promise<HealthResponse> {
  if (isRemoteWeb()) {
    throw new Error("Remote web deployment does not have a local backend server.");
  }

  const res = await fetch(`${API_BASE}/api/health`);
  if (!res.ok) throw new Error(`Health check failed: ${res.status}`);
  return res.json();
}
