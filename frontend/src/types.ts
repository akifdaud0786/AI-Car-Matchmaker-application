export type Stage =
  | "interview"
  | "research"
  | "rank"
  | "recommend"
  | "select"
  | "book"
  | "pay"
  | "confirm";

export interface UIBlock {
  type:
    | "progress_tracker"
    | "preference_summary"
    | "car_catalogue"
    | "comparison_table"
    | "debug_panel"
    | "follow_up_chips"
    | "budget_slider"
    | "fuel_estimator";
  payload: any;
}

export interface McpApp {
  mcp_app: "booking_form" | "checkout" | "error";
  [key: string]: any;
}

export interface ChatResponse {
  session_id: string;
  reply: string;
  stage: Stage;
  ui_blocks: UIBlock[];
  mcp_app?: McpApp | null;
  payment_status?: "pending" | "paid" | "failed" | null;
  transaction_id?: string | null;
  debug?: Record<string, any> | null;
}

export interface ScoreBreakdownRow {
  label: string;
  points: number;
  max_points: number;
  percentage: number;
  band: "high" | "mid" | "low";
  reason?: string | null;
}

export interface CarCard {
  car_id: string;
  brand: string;
  model: string;
  year: number;
  category: string;
  price: number;
  price_label?: string;
  rental_price_per_day?: number | null;
  booking_amount?: number | null;
  rating: number;
  match_score: number;
  confidence?: string;
  features: string[];
  badges?: string[];
  pros?: string[];
  cons?: string[];
  available: boolean;
  why_it_matches: string;
  score_breakdown?: ScoreBreakdownRow[];
  is_top_pick?: boolean;
}

export interface ChatTurn {
  role: "user" | "assistant";
  content: string;
  uiBlocks?: UIBlock[];
  mcpApp?: McpApp | null;
}

export interface BudgetSliderPayload {
  title: string;
  min: number;
  max: number;
  step: number;
  value: number;
  currency: string;
  unit?: string;
}

export interface FuelEstimatorRow {
  car_id: string;
  label: string;
  fuel_type: string;
  cost_per_km: number;
  monthly_cost: number;
  vs_average: number;
  cheaper_than_average: boolean;
}

export interface FuelEstimatorPayload {
  title: string;
  note: string;
  monthly_km: number;
  cars: FuelEstimatorRow[];
}
