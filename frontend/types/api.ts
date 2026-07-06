// types/api.ts — Shared TypeScript types matching the FastAPI response schemas

export interface AgentStep {
  agent: string;
  input_summary: string;
  output_summary: string;
  timestamp: string;
}

export interface Resource {
  id: string;
  type: "medical" | "evacuation" | "supply" | string;
  name: string;
  lat: number;
  lon: number;
  status: "available" | "deployed" | string;
  capacity: number;
  description: string;
}

export interface DispatchResponse {
  status: "success" | "degraded";
  final_plan: string | null;
  validator_verdict: string | null;
  emergency_category: string | null;
  priority_score: number | null;
  extracted_location: string | null;
  extracted_lat: number | null;
  extracted_lon: number | null;
  extracted_people_count: number | null;
  matched_resources: Resource[] | null;
  proposed_route: string | null;
  route_warnings: string | null;
  steps: AgentStep[];
  retry_count: number;
  error: string | null;
  processed_at: string;
}

export interface InventoryResponse {
  resources: Resource[];
  count: number;
}

export interface HealthResponse {
  status: string;
  gemini_key_present: boolean;
  gemini_initialized: boolean;
  gemini_reachable: boolean;
  gemini_error: string | null;
  timestamp: string;
  version: string;
}
