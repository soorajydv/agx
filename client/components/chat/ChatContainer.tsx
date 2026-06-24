"use client";

import { useEffect, useRef } from "react";
import { ChatMessage } from "./ChatMessage";
import { ChatInput } from "./ChatInput";
import { useChatStore } from "@/lib/store/chat-store";
import { Bot, Sparkles } from "lucide-react";

interface ChatContainerProps {
  messages: ReturnType<typeof useChatStore.getState>["messages"];
  isTyping: boolean;
  streamContent: string;
  onSend: (message: string) => void;
  title?: string;
  subtitle?: string;
  placeholder?: string;
}

export function ChatContainer({
  messages,
  isTyping,
  streamContent,
  onSend,
  title = "AI Assistant",
  subtitle = "Ask me anything about vehicles",
  placeholder,
}: ChatContainerProps) {
  const scrollRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages, streamContent]);

  return (
    <div className="flex h-full flex-col overflow-hidden rounded-lg border border-violet-200/80 bg-white/80 shadow-xl shadow-violet-950/5 backdrop-blur-xl">
      <div className="border-b border-slate-200/80 bg-white/65 px-4 py-4 sm:px-6">
        <div className="flex items-center gap-3">
          <div className="flex h-11 w-11 items-center justify-center rounded-lg bg-gradient-to-br from-violet-700 to-purple-600 text-white shadow-lg shadow-violet-950/20">
            <Bot className="h-6 w-6" />
          </div>
          <div>
            <h3 className="font-semibold text-sm">{title}</h3>
            <p className="text-xs text-muted-foreground">{subtitle}</p>
          </div>
        </div>
      </div>

      <div
        ref={scrollRef}
        className="flex-1 space-y-4 overflow-y-auto bg-[linear-gradient(180deg,rgba(124,58,237,0.07),rgba(255,255,255,0)_28%)] p-4 scrollbar-thin sm:p-6"
      >
        {messages.length === 0 && !streamContent && (
          <div className="flex flex-col items-center justify-center h-full text-center px-4">
            <div className="mb-4 flex h-16 w-16 items-center justify-center rounded-full bg-violet-50 text-violet-700 shadow-inner">
              <Sparkles className="h-8 w-8" />
            </div>
            <p className="text-muted-foreground text-sm font-medium mb-1">Start a conversation</p>
            <p className="text-muted-foreground text-xs max-w-sm">
              Describe what you&apos;re looking for and the AI assistant will help you find the perfect match
            </p>
          </div>
        )}

        {messages.map((msg, idx) => (
          <ChatMessage key={idx} message={msg} />
        ))}

        {streamContent && (
          <div className="flex w-full gap-3 animate-in">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-violet-100 text-violet-700">
              <Bot className="h-5 w-5" />
            </div>
            <div className="flex flex-col max-w-[85%] sm:max-w-[75%]">
              <div className="rounded-lg rounded-tl-sm border border-slate-200 bg-white px-4 py-3 text-sm leading-relaxed shadow-sm">
                <p className="whitespace-pre-wrap">{streamContent}</p>
                <span className="inline-block w-2 h-4 bg-primary ml-0.5 animate-pulse rounded-sm" />
              </div>
            </div>
          </div>
        )}

        {isTyping && !streamContent && (
          <div className="flex w-full gap-3">
            <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-violet-100 text-violet-700">
              <Bot className="h-5 w-5" />
            </div>
            <div className="rounded-lg rounded-tl-sm border border-slate-200 bg-white px-5 py-4 shadow-sm">
              <div className="flex gap-1.5">
                {[0, 1, 2].map((i) => (
                  <div
                    key={i}
                    className="w-2 h-2 rounded-full bg-primary/40"
                    style={{ animation: `pulse-dot 1.4s ease-in-out ${i * 0.16}s infinite` }}
                  />
                ))}
              </div>
            </div>
          </div>
        )}
      </div>

      <ChatInput onSend={onSend} disabled={isTyping} placeholder={placeholder} />
    </div>
  );
}
