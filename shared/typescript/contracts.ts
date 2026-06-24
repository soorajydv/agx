export enum AgentType {
  BUY = "buy",
  SELL = "sell",
  PRICE_PREDICTOR = "price_predictor",
  FRAUD_DETECTION = "fraud_detection",
  IMAGE_INSPECTION = "image_inspection",
  RECOMMENDATION = "recommendation",
}

export enum MessageRole {
  USER = "user",
  ASSISTANT = "assistant",
  SYSTEM = "system",
}

export enum WebSocketEventType {
  MESSAGE = "message",
  STREAM_CHUNK = "stream_chunk",
  TYPING = "typing",
  COMPLETE = "complete",
  ERROR = "error",
}

export interface AgentRequest {
  session_id: string;
  agent_type: AgentType;
  message: string;
  user_id?: string;
}

export interface AgentResponse {
  session_id: string;
  reply: string;
  suggestions: unknown[];
  metadata: Record<string, unknown>;
}

export interface VehiclePreference {
  budget_min?: number;
  budget_max?: number;
  fuel_type?: string;
  make?: string;
  model?: string;
  year_min?: number;
  year_max?: number;
  max_mileage?: number;
  location?: string;
}

export interface ListingData {
  make?: string;
  model?: string;
  year?: number;
  fuel_type?: string;
  mileage?: number;
  price?: number;
  location?: string;
  description?: string;
  features?: string[];
  images?: string[];
}

export interface ServiceHealth {
  service: string;
  status: string;
  version: string;
  uptime: number;
}
