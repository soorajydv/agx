import { create } from "zustand";
import { ChatMessage, WebSocketMessage } from "@/types";

interface ChatState {
  messages: ChatMessage[];
  isTyping: boolean;
  isConnected: boolean;
  streamContent: string;
  ws: WebSocket | null;

  addMessage: (message: ChatMessage) => void;
  setTyping: (typing: boolean) => void;
  setConnected: (connected: boolean) => void;
  appendStream: (chunk: string) => void;
  clearStream: () => void;
  setWebSocket: (ws: WebSocket | null) => void;
  reset: () => void;
}

export const useChatStore = create<ChatState>((set, get) => ({
  messages: [],
  isTyping: false,
  isConnected: false,
  streamContent: "",
  ws: null,

  addMessage: (message) =>
    set((state) => ({ messages: [...state.messages, message] })),

  setTyping: (typing) => set({ isTyping: typing }),

  setConnected: (connected) => set({ isConnected: connected }),

  appendStream: (chunk) =>
    set((state) => ({ streamContent: state.streamContent + chunk })),

  clearStream: () => set({ streamContent: "" }),

  setWebSocket: (ws) => set({ ws }),

  reset: () =>
    set({
      messages: [],
      isTyping: false,
      isConnected: false,
      streamContent: "",
      ws: null,
    }),
}));
