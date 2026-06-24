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
} from "lucide-react";
import { cn } from "@/lib/utils";
import { buyAgentChat } from "@/lib/api/chat";
import { getVehicle, searchVehicles } from "@/lib/api/vehicles";
import { Vehicle, VehicleSuggestion } from "@/types";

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

function formatPrice(value: number, currency?: string) {
  const symbol = currency === "USD" ? "$" : currency === "NPR" ? "Rs." : "Rs.";
  return `${symbol} ${value.toLocaleString("en-IN")}`;
}

type SuggestionItem = VehicleSuggestion & { vehicle?: Vehicle };

function matchSnippet(text: string, query: string): { before: string; match: string; after: string } {
  const idx = text.toLowerCase().indexOf(query.toLowerCase());
  if (idx === -1) return { before: text, match: "", after: "" };
  return {
    before: text.slice(0, idx),
    match: text.slice(idx, idx + query.length),
    after: text.slice(idx + query.length),
  };
}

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
  const [query, setQuery] = useState("");
  const [loading, setLoading] = useState(false);
  const [aiReply, setAiReply] = useState("");
  const [llmAvailable, setLlmAvailable] = useState<boolean | null>(null);
  const [suggestions, setSuggestions] = useState<SuggestionItem[]>([]);
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [allVehicles, setAllVehicles] = useState<{ name: string; year: number; id: string }[]>([]);
  const [debouncedQuery, setDebouncedQuery] = useState("");
  const [showDropdown, setShowDropdown] = useState(false);
  const [activeIndex, setActiveIndex] = useState(-1);
  const inputRef = useRef<HTMLInputElement>(null);
  const dropdownRef = useRef<HTMLDivElement>(null);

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
    const timer = setTimeout(() => {
      setDebouncedQuery(query);
    }, 200);
    return () => clearTimeout(timer);
  }, [query]);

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

    setQuery(searchQuery);
    setShowDropdown(false);
    setLoading(true);
    setAiReply("");
    setSuggestions([]);
    setSelectedId(null);

    try {
      const sessionId = `session_${Date.now()}_${Math.random().toString(36).substring(2, 9)}`;
      const response = await buyAgentChat(sessionId, trimmed);

      setAiReply(response.reply);
      setLlmAvailable(response.llm_available ?? true);

      const unavailable = /not available/i.test(response.reply);
      if (response.suggestions?.length && !unavailable) {
        const results = await Promise.all(
          response.suggestions.map(async (s) => {
            try {
              const vehicle = await getVehicle(s.id);
              return { ...s, vehicle };
            } catch {
              return { ...s, vehicle: undefined };
            }
          })
        );
        const valid = results.filter((s): s is SuggestionItem => !!s.vehicle);
        setSuggestions(valid);
        if (valid[0]?.vehicle) {
          setSelectedId(valid[0].vehicle.id);
        }
      }
    } catch {
      setAiReply("Sorry, something went wrong. Please try again.");
    } finally {
      setLoading(false);
    }
  };

  const handleSend = () => handleSearch(query);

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
          setQuery(filteredVehicles[activeIndex].name);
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

  return (
    <div className="mx-auto max-w-[1320px] px-4 py-6 sm:px-6 lg:px-8">
      <div className="grid gap-6 xl:grid-cols-[minmax(0,1fr)_300px]">
        <section className="space-y-6">
          <div className="rounded-lg border border-white bg-white p-6 shadow-sm shadow-slate-900/5">
            <div className="grid items-center gap-6 lg:grid-cols-[minmax(0,1.1fr)_minmax(260px,0.9fr)]">
              <div className="space-y-4">
                <div className="inline-flex items-center gap-2 rounded-full border border-blue-100 bg-blue-50 px-3 py-1 text-xs font-medium text-blue-700">
                  <Sparkles className="h-3.5 w-3.5" />
                  AI-powered recommendations
                </div>
                <div className="space-y-3">
                  <h1 className="text-3xl font-black text-slate-900 sm:text-4xl">Buy Vehicles</h1>
                  <p className="max-w-lg text-sm leading-6 text-slate-600 sm:text-base">
                    Get personalized vehicle recommendations powered by AI. Just describe what you&apos;re looking for.
                  </p>
                </div>
              </div>

              <div className="relative overflow-hidden rounded-lg border border-blue-100 bg-[linear-gradient(180deg,#eff6ff_0%,#ffffff_72%)] shadow-[0_14px_32px_rgba(15,23,42,0.06)]">
                <div className="relative h-44 sm:h-48">
                  <img
                    src="/carfindlogo.png"
                    alt="CarFind"
                    className="absolute inset-0 h-full w-full object-cover"
                  />
                </div>
              </div>
            </div>
          </div>

          <div className="relative rounded-lg border border-blue-200 bg-white p-3 shadow-sm shadow-slate-900/5">
            <div className="flex gap-2">
              <div className="relative flex-1">
                <input
                  ref={inputRef}
                  value={query}
                  onChange={(e) => {
                    setQuery(e.target.value);
                    setShowDropdown(true);
                  }}
                  onFocus={() => setShowDropdown(true)}
                  onKeyDown={handleKeyDown}
                  className="h-14 w-full rounded-lg border border-blue-200 bg-white px-4 text-sm text-slate-900 outline-none transition placeholder:text-slate-400 focus:border-blue-300 focus:ring-4 focus:ring-blue-100"
                  placeholder="Ask anything about vehicles..."
                />
                {dropdownVisible && (
                  <div
                    ref={dropdownRef}
                    className="absolute left-0 right-0 top-full z-50 mt-1 overflow-hidden rounded-lg border border-slate-200 bg-white shadow-lg"
                  >
                    {filteredVehicles.map((v, i) => {
                      const { before, match, after } = matchSnippet(v.name, debouncedQuery);
                      return (
                        <button
                          key={v.id}
                          type="button"
                          onMouseDown={() => {
                            setQuery(v.name);
                            setShowDropdown(false);
                          }}
                          className={cn(
                            "flex w-full items-center gap-2 px-4 py-2.5 text-left text-sm transition hover:bg-blue-50",
                            i === activeIndex ? "bg-blue-50" : ""
                          )}
                        >
                          <Search className="h-3.5 w-3.5 shrink-0 text-slate-400" />
                          <span className="truncate">
                            {before}
                            <mark className="rounded-sm bg-blue-100 text-blue-800">{match}</mark>
                            {after}
                          </span>
                        </button>
                      );
                    })}
                  </div>
                )}
              </div>
              <button
                type="button"
                onClick={handleSend}
                disabled={loading || !query.trim()}
                className="flex h-14 w-14 shrink-0 items-center justify-center rounded-lg bg-blue-600 text-white shadow-sm transition hover:bg-blue-500 active:scale-95 disabled:opacity-40"
              >
                <Send className="h-5 w-5" />
              </button>
            </div>
          </div>

          {loading && (
            <div className="flex items-center justify-center py-12">
              <div className="flex items-center gap-3 text-sm text-slate-500">
                <div className="flex gap-1">
                  {[0, 1, 2].map((i) => (
                    <div
                      key={i}
                      className="h-2 w-2 rounded-full bg-blue-400"
                      style={{ animation: `pulse-dot 1.4s ease-in-out ${i * 0.16}s infinite` }}
                    />
                  ))}
                </div>
                Searching vehicles...
              </div>
            </div>
          )}

          {aiReply && !loading && (
            <div className="rounded-lg border border-blue-100 bg-blue-50/60 px-5 py-4">
              <div className="mb-3 flex items-center gap-2">
                <span className="inline-flex items-center gap-1 rounded-full bg-blue-600 px-2 py-0.5 text-[10px] font-semibold text-white">
                  <Sparkles className="h-3 w-3" />
                  AI
                </span>
                <span className="text-[10px] font-medium text-blue-500">Powered by RAG</span>
                {llmAvailable !== null && (
                  <span className={cn(
                    "ml-auto inline-flex items-center gap-1 rounded-full px-2 py-0.5 text-[10px] font-medium",
                    llmAvailable
                      ? "bg-green-100 text-green-700"
                      : "bg-amber-100 text-amber-700"
                  )}>
                    <span className={cn(
                      "h-1.5 w-1.5 rounded-full",
                      llmAvailable ? "bg-green-500" : "bg-amber-500"
                    )} />
                    {llmAvailable ? "AI Online" : "AI Offline"}
                  </span>
                )}
              </div>
              <div className="prose prose-sm max-w-none prose-headings:text-slate-900 prose-strong:text-slate-900 prose-ul:mt-0">
                {formatAIResponse(aiReply)}
              </div>
            </div>
          )}

          {suggestions.length > 0 && !loading && (
            <div className="overflow-hidden rounded-lg border border-slate-200 bg-white shadow-[0_12px_32px_rgba(15,23,42,0.08)]">
              {suggestions.map((item, index) => {
                const v = item.vehicle!;
                const isSelected = v.id === selectedId;
                return (
                  <button
                    key={v.id}
                    type="button"
                    onClick={() => setSelectedId(v.id)}
                    className={cn(
                      "flex w-full items-center gap-3 border-b border-slate-100 px-4 py-3 text-left transition last:border-b-0",
                      isSelected ? "bg-blue-50/80" : "bg-white hover:bg-slate-50"
                    )}
                  >
                    <img
                      src={v.images?.[0] || "/placeholder.png"}
                      alt={`${v.make} ${v.model}`}
                      className="h-14 w-16 shrink-0 rounded-lg object-cover ring-1 ring-slate-200/70"
                      loading="lazy"
                    />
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
                        <span className="rounded-full bg-indigo-50 px-2 py-0.5 text-[10px] font-semibold text-indigo-600">
                          AI
                        </span>
                      </div>
                      <p className="mt-1 truncate text-xs text-slate-500">
                        {v.fuel_type} &middot; {v.mileage?.toLocaleString()} km &middot; {v.location}
                      </p>
                    </div>
                    <div className="shrink-0 text-right">
                      <p className="text-sm font-semibold text-slate-900">{formatPrice(v.price, v.currency)}</p>
                    </div>
                  </button>
                );
              })}
            </div>
          )}

          {!loading && !aiReply && !suggestions.length && (
            <p className="pt-1 text-center text-xs text-slate-500">
              AI responses may not always be 100% accurate. Please verify details before making decisions.
            </p>
          )}
        </section>

        <aside className="space-y-5">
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
    </div>
  );
}
