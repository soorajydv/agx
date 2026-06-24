import apiClient from "./client";
import { BuyAgentResponse, SellAgentResponse } from "@/types";

export async function buyAgentChat(
  sessionId: string,
  message: string
): Promise<BuyAgentResponse> {
  const { data } = await apiClient.post("/agents/buy", {
    session_id: sessionId,
    message,
  });
  return data;
}

export async function sellAgentChat(
  sessionId: string,
  message: string
): Promise<SellAgentResponse> {
  const { data } = await apiClient.post("/agents/sell", {
    session_id: sessionId,
    message,
  });
  return data;
}

export function createWebSocket(
  agentType: "buy" | "sell",
  sessionId: string,
  token?: string
): WebSocket {
  const protocol = window.location.protocol === "https:" ? "wss:" : "ws:";
  const host =
    process.env.NEXT_PUBLIC_WS_URL ||
    `${protocol}//localhost:8000`;
  const url = `${host}/api/v1/chat/ws/${agentType}/${sessionId}${
    token ? `?token=${token}` : ""
  }`;
  return new WebSocket(url);
}
