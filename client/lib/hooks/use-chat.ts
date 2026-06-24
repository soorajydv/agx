"use client";

import { useCallback, useEffect, useRef } from "react";
import { useChatStore } from "@/lib/store/chat-store";
import { createWebSocket } from "@/lib/api/chat";
import { WebSocketMessage } from "@/types";

function generateId(): string {
  return `session_${Date.now()}_${Math.random().toString(36).substring(2, 9)}`;
}

export function useChat(agentType: "buy" | "sell") {
  const {
    messages,
    isTyping,
    isConnected,
    streamContent,
    addMessage,
    setTyping,
    setConnected,
    appendStream,
    clearStream,
    setWebSocket,
    reset,
  } = useChatStore();

  const sessionIdRef = useRef<string>(generateId());
  const wsRef = useRef<WebSocket | null>(null);
  const queueRef = useRef<string[]>([]);

  const flushQueue = useCallback(() => {
    const ws = wsRef.current;
    if (!ws || ws.readyState !== WebSocket.OPEN) return;
    while (queueRef.current.length > 0) {
      const msg = queueRef.current.shift();
      if (msg) ws.send(msg);
    }
  }, []);

  const connect = useCallback(() => {
    if (wsRef.current?.readyState === WebSocket.OPEN) return;
    if (wsRef.current?.readyState === WebSocket.CONNECTING) return;

    const token =
      typeof window !== "undefined"
        ? localStorage.getItem("access_token") || undefined
        : undefined;

    const ws = createWebSocket(agentType, sessionIdRef.current, token);

    ws.onopen = () => {
      setConnected(true);
      flushQueue();
    };

    ws.onclose = () => setConnected(false);
    ws.onerror = () => setConnected(false);

    ws.onmessage = (event: MessageEvent) => {
      const data: WebSocketMessage = JSON.parse(event.data);

      switch (data.type) {
        case "stream_chunk":
          appendStream(data.payload.content as string);
          break;
        case "typing":
          setTyping(data.payload.is_typing as boolean);
          break;
        case "complete":
          setTyping(false);
          const reply = data.payload.reply as string;
          const streamed = useChatStore.getState().streamContent;
          addMessage({
            role: "assistant",
            content: reply || streamed,
            timestamp: new Date().toISOString(),
          });
          clearStream();
          break;
        case "error":
          setTyping(false);
          addMessage({
            role: "assistant",
            content: `Error: ${data.payload.message}`,
            timestamp: new Date().toISOString(),
          });
          clearStream();
          break;
      }
    };

    wsRef.current = ws;
    setWebSocket(ws);
  }, [agentType, addMessage, appendStream, clearStream, flushQueue, setConnected, setTyping, setWebSocket]);

  const disconnect = useCallback(() => {
    wsRef.current?.close();
    wsRef.current = null;
    setWebSocket(null);
    setConnected(false);
  }, [setWebSocket, setConnected]);

  const sendMessage = useCallback(
    (content: string) => {
      addMessage({
        role: "user",
        content,
        timestamp: new Date().toISOString(),
      });

      const payload = JSON.stringify({
        type: "message",
        payload: { content },
        session_id: sessionIdRef.current,
      });

      if (wsRef.current?.readyState === WebSocket.OPEN) {
        wsRef.current.send(payload);
      } else {
        queueRef.current.push(payload);
        if (!wsRef.current || wsRef.current.readyState === WebSocket.CLOSED) {
          connect();
        }
      }
    },
    [addMessage, connect]
  );

  useEffect(() => {
    connect();
    return () => disconnect();
  }, [connect, disconnect]);

  return {
    messages,
    isTyping,
    isConnected,
    streamContent,
    sendMessage,
    reset,
    sessionId: sessionIdRef.current,
  };
}
