export interface Vehicle {
  id: string;
  make: string;
  model: string;
  year: number;
  fuel_type: string;
  mileage: number;
  price: number;
  currency: string;
  location: string;
  description?: string;
  features: Record<string, unknown>;
  images: string[];
  status: string;
  created_at: string;
  updated_at: string;
}

export interface VehicleSearchParams {
  q?: string;
  make?: string;
  model?: string;
  min_year?: number;
  max_year?: number;
  min_price?: number;
  max_price?: number;
  fuel_type?: string;
  max_mileage?: number;
  location?: string;
  sort_by?: string;
  sort_order?: string;
  limit?: number;
  offset?: number;
}

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  limit: number;
  offset: number;
}

export interface Listing {
  id: string;
  user_id: string;
  vehicle_id: string;
  title: string;
  description?: string;
  status: string;
  quality_score: number;
  seo_score: number;
  price_suggestion?: number;
  created_at: string;
  updated_at: string;
  vehicle?: Vehicle;
}

export interface ChatMessage {
  role: "user" | "assistant" | "system";
  content: string;
  timestamp?: string;
}

export interface BuyAgentResponse {
  session_id: string;
  reply: string;
  suggestions: VehicleSuggestion[];
  reasoning?: string;
  llm_available?: boolean;
}

export interface SellAgentResponse {
  session_id: string;
  reply: string;
  title_suggestion?: string;
  description_suggestion?: string;
  price_suggestion?: number;
  quality_score?: ListingQuality;
  missing_fields: string[];
  listing_id?: string;
}

export interface VehicleSuggestion {
  id: string;
  score: number;
  reasoning: string;
}

export interface ListingQuality {
  quality_score: number;
  seo_score: number;
  missing_fields: string[];
  suggestions: string[];
  completeness: number;
}

export interface WebSocketMessage {
  type: "stream_chunk" | "typing" | "complete" | "error";
  payload: Record<string, unknown>;
  session_id: string;
}

export interface User {
  id: string;
  email: string;
  full_name: string;
  role: string;
  is_active: boolean;
}

export interface AuthTokens {
  access_token: string;
  refresh_token: string;
  token_type: string;
}
