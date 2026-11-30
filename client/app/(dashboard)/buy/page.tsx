"use client";

import Link from "next/link";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import {
  Calculator,
  ChevronRight,
  Search,
  Send,
  SlidersHorizontal,
  Sparkles,
  Bot,
  Car,
  Gauge,
  Fuel,
  MapPin,
  X,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { createWebSocket } from "@/lib/api/chat";
import { getVehicle, searchVehicles } from "@/lib/api/vehicles";
import { Vehicle, VehicleSuggestion } from "@/types";
import { AIResponse } from "@/components/chat/AIResponse";

const suggestedSearches = [
  "SUV under 50 lakh",
  "Automatic cars",
  "Diesel SUV",
  "Low mileage cars",
  "7 seater cars",
  "Family cars",
];

const quickActions = [
  {
    label: "Advanced Search",
    description: "Find vehicles with filters",
    icon: Search,
    href: "/listings",
  },
  {
    label: "Price Calculator",
    description: "Estimate market price",
    icon: Calculator,
    href: "/sell",
  },
  {
    label: "EMI Calculator",
    description: "Calculate your monthly EMI",
    icon: Calculator,
    href: "/buy",
  },
  {
    label: "Vehicle Comparison",
    description: "Compare multiple vehicles",
    icon: SlidersHorizontal,
    href: "/listings",
  },
];

const suggestedPrompts = [
  { icon: Car, label: "SUV under 50 lakh" },
  { icon: Gauge, label: "Low mileage automatic" },
  { icon: Fuel, label: "Diesel SUV" },
  { icon: MapPin, label: "7 seater family car" },
];

function formatPrice(value: number, currency?: string) {
  const symbol = currency === "USD" ? "$" : currency === "NPR" ? "Rs." : "Rs.";
  return `${symbol} ${value.toLocaleString("en-IN")}`;
}

type SuggestionItem = VehicleSuggestion & { vehicle?: Vehicle };
type Message = { role: "user" | "assistant"; content: string; suggestions?: SuggestionItem[]; llmAvailable?: boolean };

function formatAIResponse(text: string) {
  const lines = text.split("\n");
  const elements: React.ReactElement[] = [];
  let listItems: string[] | null = null;
  let key = 0;

  for (const raw of lines) {
    const line = raw.trim();
    if (!line) {
      if (listItems) {
        elements.push(
          <ul key={key++} className="mb-3 list-disc pl-5 text-sm leading-relaxed text-slate-700">
            {listItems.map((item, i) => (
              <li key={i}>{item.replace(/^[-*]\s*/, "")}</li>
            ))}
          </ul>
        );
        listItems = null;
      }
      continue;
    }

    const headerMatch = line.match(/^(\d+\.)\s+(.+)/);
    if (headerMatch) {
      elements.push(
        <p key={key++} className="mb-1 text-sm font-semibold text-slate-900">
          {headerMatch[1]} {headerMatch[2]}
        </p>
      );
      continue;
    }

    if (line.startsWith("- ") || line.startsWith("* ")) {
      if (!listItems) listItems = [];
      listItems.push(line);
      continue;
    }

    if (listItems) {
      elements.push(
        <ul key={key++} className="mb-3 list-disc pl-5 text-sm leading-relaxed text-slate-700">
          {listItems.map((item, i) => (
            <li key={i}>{item.replace(/^[-*]\s*/, "")}</li>
          ))}
        </ul>
      );
      listItems = null;
    }

    const colonHeader = line.match(/^(.*[^:\n]):$/);
    if (colonHeader) {
      elements.push(
        <p key={key++} className="mb-1 text-sm font-bold text-slate-800">
          {colonHeader[1]}:
        </p>
      );
      continue;
    }

    const boldMatches = line.split(/(\*\*.+?\*\*)/);
    if (boldMatches.length > 1) {
      elements.push(
        <p key={key++} className="mb-2 text-sm leading-relaxed text-slate-700">
          {boldMatches.map((part, i) => {
            if (part.startsWith("**") && part.endsWith("**")) {
              return <strong key={i}>{part.slice(2, -2)}</strong>;
            }
            return part;
          })}
        </p>
      );
      continue;
    }

    elements.push(
      <p key={key++} className="mb-2 text-sm leading-relaxed text-slate-700">
        {line}
      </p>
    );
  }

  if (listItems) {
    elements.push(
      <ul key={key++} className="mb-3 list-disc pl-5 text-sm leading-relaxed text-slate-700">
        {listItems.map((item, i) => (
          <li key={i}>{item.replace(/^[-*]\s*/, "")}</li>
        ))}
      </ul>
    );
  }

  return elements;
}

export default function BuyPage() {
  const [messages, setMessages] = useState<Message[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [streamContent, setStreamContent] = useState("");
  const [streamStatus, setStreamStatus] = useState("Connecting to AI...");
  const [streamChunkCount, setStreamChunkCount] = useState(0);
  const [hasStarted, setHasStarted] = useState(false);
  const [allVehicles, setAllVehicles] = useState<{ name: string; year: number; id: string }[]>([]);
  const [debouncedQuery, setDebouncedQuery] = useState("");
  const [showDropdown, setShowDropdown] = useState(false);
  const [activeIndex, setActiveIndex] = useState(-1);
  const [selectedVehicle, setSelectedVehicle] = useState<Vehicle | null>(null);
  const inputRef = useRef<HTMLInputElement>(null);
  const dropdownRef = useRef<HTMLDivElement>(null);
  const bottomRef = useRef<HTMLDivElement>(null);
  const socketRef = useRef<WebSocket | null>(null);
  const streamContentRef = useRef("");
  const sessionIdRef = useRef(`session_${Date.now()}_${Math.random().toString(36).substring(2, 9)}`);

  useEffect(() => {
    return () => {
      socketRef.current?.close();
    };
  }, []);

  useEffect(() => {
    searchVehicles({ limit: 200, sort_by: "price", sort_order: "asc" })
      .then((res) => {
        setAllVehicles(
          res.items.map((v) => ({
            name: `${v.year} ${v.make} ${v.model}`,
            year: v.year,
            id: v.id,
          }))
        );
      })
      .catch(() => {});
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading, streamContent]);

  useEffect(() => {
    if (messages.length > 0 && !hasStarted) {
      setHasStarted(true);
    }
  }, [messages, hasStarted]);

  useEffect(() => {
    const timer = setTimeout(() => {
      setDebouncedQuery(input);
    }, 200);
    return () => clearTimeout(timer);
  }, [input]);

  const filteredVehicles = useMemo(() => {
    if (!debouncedQuery.trim()) return [];
    const q = debouncedQuery.toLowerCase();
    return allVehicles.filter((v) => v.name.toLowerCase().includes(q)).slice(0, 8);
  }, [debouncedQuery, allVehicles]);

  const dropdownVisible = showDropdown && filteredVehicles.length > 0;

  useEffect(() => {
    const handleClick = (e: MouseEvent) => {
      if (dropdownRef.current && !dropdownRef.current.contains(e.target as Node) &&
          inputRef.current && !inputRef.current.contains(e.target as Node)) {
        setShowDropdown(false);
      }
    };
    document.addEventListener("mousedown", handleClick);
    return () => document.removeEventListener("mousedown", handleClick);
  }, []);

  useEffect(() => {
    setActiveIndex(-1);
  }, [filteredVehicles.length]);

  const handleSearch = async (searchQuery: string) => {
    const trimmed = searchQuery.trim();
    if (!trimmed || loading) return;

    setInput(searchQuery);
    setShowDropdown(false);
    setLoading(true);
    setHasStarted(true);

    setMessages((prev) => [...prev, { role: "user", content: trimmed }]);

    streamContentRef.current = "";
    setStreamContent("");
    setStreamChunkCount(0);
    setStreamStatus("Connecting to AI...");
    setInput("");

    const token = typeof window !== "undefined" ? localStorage.getItem("access_token") || undefined : undefined;
    const socket = createWebSocket("buy", sessionIdRef.current, token);
    socketRef.current?.close();
    socketRef.current = socket;

    const finishWithError = () => {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", content: "Sorry, something went wrong. Please try again." },
      ]);
      streamContentRef.current = "";
      setStreamContent("");
      setStreamStatus("Unable to connect");
      setLoading(false);
    };

    socket.onopen = () => {
      setStreamStatus("Searching inventory...");
      socket.send(JSON.stringify({
        type: "message",
        payload: { content: trimmed },
        session_id: sessionIdRef.current,
      }));
    };

    socket.onerror = finishWithError;
    socket.onclose = () => {
      socketRef.current = null;
    };

    socket.onmessage = async (event: MessageEvent) => {
      const data = JSON.parse(event.data) as {
        type: string;
        payload: Record<string, unknown>;
      };

      if (data.type === "stream_chunk") {
        const chunk = String(data.payload.content || "");
        streamContentRef.current += chunk;
        setStreamChunkCount((count) => count + 1);
        setStreamStatus("Streaming response...");
        setStreamContent(streamContentRef.current);
        return;
      }

      if (data.type === "error") {
        finishWithError();
        socket.close();
        return;
      }

      if (data.type !== "complete") return;

      const reply = String(data.payload.reply || "");
      const streamedReply = streamContentRef.current;
      const finalReply = reply || streamedReply;
      const rawSuggestions = Array.isArray(data.payload.suggestions)
        ? data.payload.suggestions as Array<{ id: string; score: number; reasoning: string }>
        : [];
      let suggestions: SuggestionItem[] = [];

      if (rawSuggestions.length && !/not available/i.test(finalReply)) {
        const results = await Promise.all(
          rawSuggestions.map(async (suggestion) => {
            try {
              const vehicle = await getVehicle(suggestion.id);
              return { ...suggestion, vehicle };
            } catch {
              return { ...suggestion, vehicle: undefined };
            }
          })
        );
        suggestions = results.filter((item): item is SuggestionItem => !!item.vehicle);
      }

      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          content: finalReply,
          suggestions,
          llmAvailable: Boolean(data.payload.llm_available ?? true),
        },
      ]);
      streamContentRef.current = "";
      setStreamContent("");
      setStreamStatus("");
      setStreamChunkCount(0);
      setLoading(false);
      socket.close();
    };
  };

  const handleSend = () => handleSearch(input);

  const handleKeyDown = (e: React.KeyboardEvent<HTMLInputElement>) => {
    if (!dropdownVisible) {
      if (e.key === "Enter" && !e.shiftKey) {
        e.preventDefault();
        handleSend();
      }
      return;
    }

    switch (e.key) {
      case "ArrowDown":
        e.preventDefault();
        setActiveIndex((prev) => (prev < filteredVehicles.length - 1 ? prev + 1 : 0));
        break;
      case "ArrowUp":
        e.preventDefault();
        setActiveIndex((prev) => (prev > 0 ? prev - 1 : filteredVehicles.length - 1));
        break;
      case "Enter":
        e.preventDefault();
        if (activeIndex >= 0) {
          setInput(filteredVehicles[activeIndex].name);
          setShowDropdown(false);
        } else {
          handleSend();
        }
        break;
      case "Escape":
        setShowDropdown(false);
        break;
    }
  };

  const showEmptyState = messages.length === 0 && !loading;

  return (
    <div className="mx-auto max-w-[1320px] px-4 py-6 sm:px-6 lg:px-8">
      <div className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_300px]">
        <section className="flex h-[calc(100vh-10rem)] flex-col">
          {showEmptyState ? (
            <div className="flex flex-1 flex-col items-center justify-center px-4 pb-8">
              <div className="mb-8 flex flex-col items-center text-center">
                <img
                  src="/carfindicon.png"
                  alt="CarFind"
                  className="mb-2 h-40 w-40"
                />
                <h1 className="text-3xl font-black tracking-tight text-slate-900">
                  Find your perfect vehicle
                </h1>
                <p className="mt-2 max-w-md text-sm leading-relaxed text-slate-500">
                  Describe what you&apos;re looking for and I&apos;ll find the best matches from our inventory.
                </p>
              </div>

              <div className="mb-6 flex w-full max-w-2xl flex-wrap justify-center gap-2">
                {suggestedPrompts.map((item) => {
                  const Icon = item.icon;
                  return (
                    <button
                      key={item.label}
                      type="button"
                      onClick={() => handleSearch(item.label)}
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
                  <div className="relative flex-1">
                    <input
                      ref={inputRef}
                      value={input}
                      onChange={(e) => {
                        setInput(e.target.value);
                        setShowDropdown(true);
                      }}
                      onFocus={() => setShowDropdown(true)}
                      onKeyDown={handleKeyDown}
                    placeholder="Ask anything about vehicles..."
                    className="h-11 w-full rounded-lg border-0 bg-transparent px-3 text-xs placeholder:text-xs sm:text-sm sm:placeholder:text-sm outline-none placeholder:text-slate-400"
                  />
                    {dropdownVisible && (
                      <div
                        ref={dropdownRef}
                        className="absolute left-0 right-0 top-full z-50 mt-1 overflow-hidden rounded-lg border border-slate-200 bg-white shadow-lg"
                      >
                        {filteredVehicles.map((v, i) => (
                          <button
                            key={v.id}
                            type="button"
                            onMouseDown={() => {
                              setInput(v.name);
                              setShowDropdown(false);
                            }}
                            className={cn(
                              "flex w-full items-center gap-2 px-4 py-2.5 text-left text-sm transition hover:bg-blue-50",
                              i === activeIndex ? "bg-blue-50" : ""
                            )}
                          >
                            <Search className="h-3.5 w-3.5 shrink-0 text-slate-400" />
                            <span className="truncate">{v.name}</span>
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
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
            <div className="flex flex-1 flex-col overflow-hidden">
              <div className="flex-1 overflow-y-auto scrollbar-none">
                <div className="mx-auto max-w-3xl space-y-4 px-4 py-6 sm:px-6">
                  {messages.map((msg, idx) => (
                    <div key={idx}>
                      <div className={cn("flex w-full gap-3", msg.role === "user" ? "justify-end" : "justify-start")}>
                        {msg.role === "assistant" && (
                          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-blue-100 text-blue-700">
                            <Bot className="h-5 w-5" />
                          </div>
                        )}
                        <div className={cn("flex max-w-[85%] flex-col sm:max-w-[75%]", msg.role === "user" && "items-end")}>
                          <div
                            className={cn(
                              "rounded-2xl px-4 py-3 text-sm leading-relaxed",
                              msg.role === "user"
                                ? "rounded-lg rounded-tr-sm bg-gradient-to-r from-blue-600 to-blue-700 text-white shadow-lg shadow-blue-950/20"
                                : "rounded-lg rounded-tl-sm border border-slate-200 bg-white text-foreground shadow-sm"
                            )}
                          >
                            {msg.role === "assistant" ? (
                              <div>
                                {msg.llmAvailable !== undefined && (
                                  <div className="mb-2 flex items-center gap-2">
                                    <span className="inline-flex items-center gap-1 rounded-full bg-blue-600 px-2 py-0.5 text-[10px] font-semibold text-white">
                                      <Sparkles className="h-3 w-3" />
                                      AI
                                    </span>
                                    <span className="text-[10px] font-medium text-blue-500">Powered by RAG</span>
                                    <span className={cn(
                                      "ml-auto inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-medium",
                                      msg.llmAvailable
                                        ? "bg-green-100 text-green-700"
                                        : "bg-amber-100 text-amber-700"
                                    )}>
                                      <span className={cn(
                                        "h-1.5 w-1.5 rounded-full",
                                        msg.llmAvailable ? "bg-green-500" : "bg-amber-500"
                                      )} />
                                      {msg.llmAvailable ? "AI Online" : "AI Offline"}
                                    </span>
                                  </div>
                                )}
                                <AIResponse text={msg.content} />
                              </div>
                            ) : (
                              <p className="whitespace-pre-wrap">{msg.content}</p>
                            )}
                          </div>
                        </div>
                        {msg.role === "user" && (
                          <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-slate-900 text-white">
                            <span className="text-xs font-bold">U</span>
                          </div>
                        )}
                      </div>

                      {(msg as any).suggestions?.length > 0 && (
                        <div className="ml-12 mt-2 overflow-hidden rounded-lg border border-slate-200 bg-white shadow-sm">
                          {(msg as any).suggestions.map((item: SuggestionItem, index: number) => {
                            const v = item.vehicle!;
                            return (
                              <button
                                key={v.id}
                                type="button"
                                onClick={() => setSelectedVehicle(v)}
                                className="group flex w-full items-center gap-3 border-b border-slate-100 px-4 py-3 text-left transition hover:bg-blue-50/50 last:border-b-0"
                              >
                                <div className="min-w-0 flex-1">
                                  <div className="flex items-center gap-2">
                                    <p className="truncate text-sm font-semibold text-slate-900">
                                      {v.year} {v.make} {v.model}
                                    </p>
                                    {index === 0 && (
                                      <span className="rounded-full bg-blue-100 px-2 py-0.5 text-[10px] font-semibold text-blue-700">
                                        Top match
                                      </span>
                                    )}
                                  </div>
                                  <p className="mt-1 truncate text-xs text-slate-500">
                                    {v.fuel_type} &middot; {v.mileage?.toLocaleString()} km &middot; {v.location}
                                  </p>
                                </div>
                                <div className="shrink-0 text-right">
                                  <p className="text-sm font-semibold text-slate-900">{formatPrice(v.price, v.currency)}</p>
                                </div>
                                <ChevronRight className="h-4 w-4 shrink-0 text-slate-300 transition group-hover:text-blue-500" />
                              </button>
                            );
                          })}
                        </div>
                      )}
                    </div>
                  ))}

                  {loading && streamContent && (
                    <div className="flex w-full gap-3">
                      <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-blue-100 text-blue-700">
                        <Bot className="h-5 w-5" />
                      </div>
                      <div className="max-w-[85%] rounded-lg rounded-tl-sm border border-slate-200 bg-white px-4 py-3 text-sm text-foreground shadow-sm sm:max-w-[75%]">
                        <div className="mb-2 flex items-center gap-2">
                          <span className="inline-flex items-center gap-1 rounded-full bg-blue-600 px-2 py-0.5 text-[10px] font-semibold text-white">
                            <Sparkles className="h-3 w-3" />
                            AI
                          </span>
                          <span className="text-[10px] font-medium text-blue-500">
                            {streamStatus} {streamChunkCount > 0 && `· ${streamChunkCount} chunks received`}
                          </span>
                        </div>
                        <AIResponse text={streamContent} />
                        <span className="mt-1 inline-block h-4 w-1 animate-pulse rounded-sm bg-blue-500 align-middle" aria-label="Response streaming" />
                      </div>
                    </div>
                  )}

                  {loading && !streamContent && (
                    <div className="flex w-full gap-3">
                      <div className="flex h-9 w-9 shrink-0 items-center justify-center rounded-lg bg-blue-100 text-blue-700">
                        <Bot className="h-5 w-5" />
                      </div>
                      <div className="rounded-lg rounded-tl-sm border border-slate-200 bg-white px-5 py-4 shadow-sm">
                        <div className="mb-2 text-[11px] font-medium text-blue-500">{streamStatus}</div>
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
                  <div className="relative flex-1">
                    <input
                      ref={inputRef}
                      value={input}
                      onChange={(e) => {
                        setInput(e.target.value);
                        setShowDropdown(true);
                      }}
                      onFocus={() => setShowDropdown(true)}
                      onKeyDown={handleKeyDown}
                      placeholder="Ask anything about vehicles..."
                      className="h-11 w-full rounded-lg border border-slate-200 bg-white px-4 text-xs placeholder:text-xs sm:text-sm sm:placeholder:text-sm outline-none transition-all placeholder:text-slate-400 focus:border-blue-300 focus:ring-4 focus:ring-blue-500/10"
                    />
                    {dropdownVisible && (
                      <div
                        ref={dropdownRef}
                        className="absolute bottom-full left-0 right-0 z-50 mb-1 overflow-hidden rounded-lg border border-slate-200 bg-white shadow-lg"
                      >
                        {filteredVehicles.map((v, i) => (
                          <button
                            key={v.id}
                            type="button"
                            onMouseDown={() => {
                              setInput(v.name);
                              setShowDropdown(false);
                            }}
                            className={cn(
                              "flex w-full items-center gap-2 px-4 py-2.5 text-left text-sm transition hover:bg-blue-50",
                              i === activeIndex ? "bg-blue-50" : ""
                            )}
                          >
                            <Search className="h-3.5 w-3.5 shrink-0 text-slate-400" />
                            <span className="truncate">{v.name}</span>
                          </button>
                        ))}
                      </div>
                    )}
                  </div>
                  <button
                    type="button"
                    onClick={handleSend}
                    disabled={!input.trim() || loading}
                    className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg bg-blue-600 text-white shadow-sm transition-all hover:bg-blue-500 active:scale-95 disabled:opacity-40"
                  >
                    <Send className="h-5 w-5" />
                  </button>
                </div>
              </div>
            </div>
          )}
        </section>

        <aside className="hidden space-y-5 xl:block">
          <div className="rounded-lg border border-slate-200 bg-white p-5 shadow-sm shadow-slate-900/5">
            <h2 className="text-sm font-semibold text-slate-900">Quick Actions</h2>
            <div className="mt-4 divide-y divide-slate-100">
              {quickActions.map((action) => {
                const Icon = action.icon;
                return (
                  <Link
                    key={action.label}
                    href={action.href}
                    className="flex items-center gap-3 py-3 first:pt-0 last:pb-0"
                  >
                    <span className="flex h-10 w-10 shrink-0 items-center justify-center rounded-lg bg-blue-50 text-blue-700">
                      <Icon className="h-4 w-4" />
                    </span>
                    <span className="min-w-0 flex-1">
                      <span className="block text-sm font-semibold text-slate-900">{action.label}</span>
                      <span className="block text-xs text-slate-500">{action.description}</span>
                    </span>
                    <ChevronRight className="h-4 w-4 text-slate-400" />
                  </Link>
                );
              })}
            </div>
          </div>

          <div className="rounded-lg border border-slate-200 bg-white p-5 shadow-sm shadow-slate-900/5">
            <h2 className="text-sm font-semibold text-slate-900">Popular Searches</h2>
            <div className="mt-4 flex flex-wrap gap-2.5">
              {suggestedSearches.map((item) => (
                <button
                  key={item}
                  type="button"
                  onClick={() => handleSearch(item)}
                  className="rounded-full border border-slate-200 bg-white px-3.5 py-2 text-xs font-medium text-slate-600 transition hover:border-blue-200 hover:bg-blue-50 hover:text-blue-700"
                >
                  {item}
                </button>
              ))}
            </div>
          </div>
        </aside>
      </div>

      {selectedVehicle && (
        <div
          className="fixed inset-0 z-[100] flex items-center justify-center bg-slate-950/50 p-4 backdrop-blur-sm"
          role="presentation"
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) setSelectedVehicle(null);
          }}
        >
          <div className="max-h-[90vh] w-full max-w-lg overflow-y-auto rounded-2xl bg-white shadow-2xl">
            <div className="flex items-start justify-between border-b border-slate-100 px-5 py-4">
              <div>
                <p className="text-xs font-semibold uppercase tracking-[0.16em] text-blue-600">Vehicle details</p>
                <h2 className="mt-1 text-xl font-bold text-slate-900">
                  {selectedVehicle.year} {selectedVehicle.make} {selectedVehicle.model}
                </h2>
              </div>
              <button
                type="button"
                onClick={() => setSelectedVehicle(null)}
                className="rounded-full p-2 text-slate-400 transition hover:bg-slate-100 hover:text-slate-700"
                aria-label="Close vehicle details"
              >
                <X className="h-5 w-5" />
              </button>
            </div>
            <div className="grid grid-cols-2 gap-3 p-5 sm:grid-cols-3">
              {[
                ["Price", formatPrice(selectedVehicle.price, selectedVehicle.currency)],
                ["Fuel", selectedVehicle.fuel_type],
                ["Mileage", `${selectedVehicle.mileage?.toLocaleString()} km`],
                ["Location", selectedVehicle.location],
                ["Status", selectedVehicle.status],
                ["Transmission", (selectedVehicle as Vehicle & { transmission?: string }).transmission || "—"],
              ].map(([label, value]) => (
                <div key={label} className="rounded-xl bg-slate-50 px-3 py-3">
                  <p className="text-[10px] font-semibold uppercase tracking-wide text-slate-400">{label}</p>
                  <p className="mt-1 text-sm font-semibold text-slate-800">{value}</p>
                </div>
              ))}
            </div>
            {selectedVehicle.description && (
              <div className="border-t border-slate-100 px-5 py-4">
                <p className="text-xs font-semibold uppercase tracking-wide text-slate-400">Description</p>
                <p className="mt-2 text-sm leading-relaxed text-slate-600">{selectedVehicle.description}</p>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
