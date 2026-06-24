"use client";

import { useEffect, useRef, useState } from "react";
import { Bot, Send, Car, Gauge, Fuel, MapPin } from "lucide-react";
import { useChat } from "@/lib/hooks/use-chat";
import { ChatMessage } from "@/components/chat/ChatMessage";

const suggestedPrompts = [
  { icon: Car, label: "Toyota Corolla 2023" },
  { icon: Gauge, label: "25000 km, excellent condition" },
  { icon: Fuel, label: "Hybrid, automatic" },
  { icon: MapPin, label: "Available in Kathmandu" },
];

export default function SellPage() {
  const { messages, isTyping, streamContent, sendMessage } = useChat("sell");
  const [input, setInput] = useState("");
  const [hasStarted, setHasStarted] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);
  const inputRef = useRef<HTMLTextAreaElement>(null);

  useEffect(() => {
    if (messages.length > 0 && !hasStarted) {
      setHasStarted(true);
    }
  }, [messages, hasStarted]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, streamContent, isTyping]);

  const handleSend = () => {
    if (!input.trim() || isTyping) return;
    sendMessage(input.trim());
    setInput("");
    if (!hasStarted) setHasStarted(true);
  };

  const handleKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handlePromptClick = (prompt: string) => {
    sendMessage(prompt);
    setInput("");
    if (!hasStarted) setHasStarted(true);
  };

  const showEmptyState = messages.length === 0 && !streamContent && !isTyping;

  return (
    <div className="mx-auto flex h-full w-full max-w-5xl flex-col">
      {showEmptyState ? (
        <div className="flex flex-1 flex-col items-center justify-center px-4 pb-8">
          <div className="mb-8 flex flex-col items-center text-center">
            <img
              src="/carfindicon.png"
              alt="CarFind"
              className="mb-2 h-28 w-28"
            />
            <h1 className="text-3xl font-black tracking-tight text-slate-900">
              Sell your vehicle
            </h1>
            <p className="mt-2 max-w-md text-sm leading-relaxed text-slate-500">
              Tell me about your vehicle and I&apos;ll help you create a perfect listing with AI-generated descriptions and market-aware pricing.
            </p>
          </div>

          <div className="mb-6 flex w-full max-w-2xl flex-wrap justify-center gap-2">
            {suggestedPrompts.map((item) => {
              const Icon = item.icon;
              return (
                <button
                  key={item.label}
                  type="button"
                  onClick={() => handlePromptClick(item.label)}
                  className="inline-flex items-center gap-1.5 rounded-full border border-slate-200 bg-white px-3.5 py-2 text-xs font-medium text-slate-600 shadow-sm transition-all hover:border-blue-200 hover:bg-blue-50 hover:text-blue-700"
                >
                  <Icon className="h-3.5 w-3.5" />
                  {item.label}
                </button>
              );
            })}
          </div>

          <div className="w-full max-w-2xl">
            <div className="relative flex items-end gap-2 rounded-xl border border-slate-200 bg-white p-2 shadow-lg shadow-slate-900/5 transition-all focus-within:border-blue-300 focus-within:shadow-blue-200/30">
              <textarea
                ref={inputRef}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Describe your vehicle (make, model, year, mileage...)"
                rows={1}
                className="max-h-[120px] min-h-[44px] w-full resize-none rounded-lg border-0 bg-transparent px-3 py-2.5 text-xs placeholder:text-xs sm:text-sm sm:placeholder:text-sm outline-none placeholder:text-slate-400"
              />
              <button
                type="button"
                onClick={handleSend}
                disabled={!input.trim()}
                className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-blue-600 text-white shadow-sm transition-all hover:bg-blue-500 active:scale-95 disabled:opacity-40"
              >
                <Send className="h-4 w-4" />
              </button>
            </div>
            <p className="mt-3 text-center text-[11px] text-slate-400">
              AI responses may not always be 100% accurate. Please verify details before making decisions.
            </p>
          </div>
        </div>
      ) : (
        <div className="flex flex-1 flex-col">
          <div className="flex-1 overflow-y-auto scrollbar-none">
            <div className="mx-auto max-w-3xl space-y-4 px-4 py-6 sm:px-6">
              {messages.map((msg, idx) => (
                <ChatMessage key={idx} message={msg} />
              ))}

              {streamContent && (
                <div className="flex w-full gap-3">
                  <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-blue-100 text-blue-700">
                    <Bot className="h-5 w-5" />
                  </div>
                  <div className="flex max-w-[85%] flex-col sm:max-w-[75%]">
                    <div className="rounded-lg rounded-tl-sm border border-slate-200 bg-white px-4 py-3 text-sm leading-relaxed shadow-sm">
                      <p className="whitespace-pre-wrap">{streamContent}</p>
                      <span className="ml-0.5 inline-block h-4 w-2 animate-pulse rounded-sm bg-blue-600" />
                    </div>
                  </div>
                </div>
              )}

              {isTyping && !streamContent && (
                <div className="flex w-full gap-3">
                  <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-blue-100 text-blue-700">
                    <Bot className="h-5 w-5" />
                  </div>
                  <div className="rounded-lg rounded-tl-sm border border-slate-200 bg-white px-5 py-4 shadow-sm">
                    <div className="flex gap-1.5">
                      {[0, 1, 2].map((i) => (
                        <div
                          key={i}
                          className="h-2 w-2 rounded-full bg-blue-400"
                          style={{ animation: `pulse-dot 1.4s ease-in-out ${i * 0.16}s infinite` }}
                        />
                      ))}
                    </div>
                  </div>
                </div>
              )}

              <div ref={bottomRef} />
            </div>
          </div>

          <div className="border-t border-slate-200 bg-white px-4 py-3 sm:px-6 sm:py-4">
            <div className="mx-auto flex w-full max-w-3xl items-end gap-2">
              <textarea
                ref={inputRef}
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Tell me more about your vehicle..."
                rows={1}
                className="max-h-[120px] min-h-[44px] w-full resize-none rounded-lg border border-slate-200 bg-white px-4 py-3 text-xs placeholder:text-xs sm:text-sm sm:placeholder:text-sm shadow-sm outline-none transition-all placeholder:text-slate-400 focus:border-blue-300 focus:ring-4 focus:ring-blue-500/10"
              />
              <button
                type="button"
                onClick={handleSend}
                disabled={!input.trim() || isTyping}
                className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg bg-blue-600 text-white shadow-sm transition-all hover:bg-blue-500 active:scale-95 disabled:opacity-40"
              >
                <Send className="h-5 w-5" />
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
