"use client";

import Link from "next/link";
import {
  Bot,
  Calculator,
  Car,
  ChevronRight,
  Eye,
  MessageCircle,
  Search,
  Send,
  SlidersHorizontal,
  Sparkles,
  Star,
  Tags,
  Users,
} from "lucide-react";

const stats = [
  { label: "Total Listings", value: "12", delta: "2 this month", icon: Calculator, tone: "bg-indigo-100 text-blue-600" },
  { label: "Profile Views", value: "348", delta: "18% this week", icon: Eye, tone: "bg-violet-100 text-violet-600" },
  { label: "Inquiries", value: "28", delta: "12 this week", icon: MessageCircle, tone: "bg-emerald-100 text-emerald-600" },
];

const searches = [
  { label: "SUV under 50 lakh", count: "124 searches", icon: Search },
  { label: "Automatic cars", count: "98 searches", icon: Tags },
  { label: "Diesel SUV", count: "76 searches", icon: Car },
  { label: "7 seater cars", count: "64 searches", icon: SlidersHorizontal },
  { label: "Low mileage cars", count: "53 searches", icon: Sparkles },
  { label: "Family cars", count: "48 searches", icon: Users },
];

const actions = [
  { label: "Advanced Search", desc: "Find vehicles with filters", icon: Search, href: "/listings" },
  { label: "Price Calculator", desc: "Estimate market price", icon: Calculator, href: "/sell" },
  { label: "EMI Calculator", desc: "Calculate your monthly EMI", icon: Calculator, href: "/buy" },
  { label: "Vehicle Comparison", desc: "Compare multiple vehicles", icon: SlidersHorizontal, href: "/listings" },
];

const vehicles = [
  { name: "Hyundai Creta", meta: "2023 - Petrol - Automatic", price: "Rs. 49,50,000", score: "Excellent", rating: "4.5 (128)", image: "https://images.unsplash.com/photo-1633399362330-0354f3d5d1a3?auto=format&fit=crop&w=640&q=80" },
  { name: "Kia Seltos", meta: "2023 - Diesel - Automatic", price: "Rs. 48,25,000", score: "Excellent", rating: "4.6 (96)", image: "https://images.unsplash.com/photo-1619767886558-efdc259cde1a?auto=format&fit=crop&w=640&q=80" },
  { name: "Tata Harrier", meta: "2022 - Diesel - Automatic", price: "Rs. 47,90,000", score: "Good", rating: "4.3 (72)", image: "https://images.unsplash.com/photo-1626443252351-6db2f9598f2a?auto=format&fit=crop&w=640&q=80" },
];

export default function DashboardPage() {
  return (
    <div className="mx-auto grid max-w-[1530px] gap-6 px-4 pb-8 pt-1 sm:px-6 lg:grid-cols-[minmax(0,1fr)_390px] lg:px-8">
      <section className="min-w-0 space-y-6">
        <div>
          <h1 className="text-2xl font-black tracking-tight sm:text-3xl">Good morning, Suman!</h1>
          <p className="mt-2 text-sm text-muted-foreground sm:text-base">
            Let our AI agents help you buy or sell the perfect vehicle.
          </p>
        </div>

        <div className="grid gap-4 md:grid-cols-3">
          {stats.map((stat) => {
            const Icon = stat.icon;
            return (
              <div key={stat.label} className="card-premium flex items-center justify-between p-5">
                <div>
                  <p className="text-sm text-muted-foreground">{stat.label}</p>
                  <p className="mt-2 text-3xl font-black">{stat.value}</p>
                  <p className="mt-2 text-xs font-semibold text-emerald-600">up {stat.delta}</p>
                </div>
                <div className={`flex h-14 w-14 items-center justify-center rounded-full shadow-lg ${stat.tone}`}>
                  <Icon className="h-6 w-6" />
                </div>
              </div>
            );
          })}
        </div>

        <div className="rounded-lg border border-violet-300/80 bg-white/70 p-4 shadow-xl shadow-violet-950/5 backdrop-blur-xl sm:p-7">
          <div className="text-center">
            <div className="mx-auto mb-4 flex h-20 w-20 items-center justify-center rounded-full bg-gradient-to-b from-indigo-100 to-white shadow-inner">
              <Bot className="h-11 w-11 text-violet-600" />
            </div>
            <h2 className="text-2xl font-black">How can I help you today?</h2>
            <p className="mt-3 text-sm text-muted-foreground">Ask anything about buying or selling vehicles.</p>
            <div className="mt-6 flex flex-wrap justify-center gap-3">
              {["Find SUV under 50 lakh", "Best mileage cars", "Sell my car", "Compare vehicles"].map((chip) => (
                <Link
                  key={chip}
                  href="/buy"
                  className="inline-flex h-11 items-center gap-2 rounded-lg border border-slate-200 bg-white px-4 text-sm font-semibold shadow-sm transition hover:border-violet-300 hover:text-violet-700"
                >
                  <Search className="h-4 w-4 text-violet-600" />
                  {chip}
                </Link>
              ))}
            </div>
          </div>

          <div className="mt-7 space-y-4">
            <div className="ml-auto max-w-xl rounded-lg bg-gradient-to-r from-violet-700 to-purple-700 px-5 py-4 text-sm font-semibold text-white shadow-lg shadow-violet-950/20">
              I need a family SUV under 50 lakh in Kathmandu.
              <span className="mt-2 block text-right text-xs font-medium text-violet-100">10:30 AM</span>
            </div>

            <div className="flex gap-3">
              <div className="mt-2 flex h-9 w-9 shrink-0 items-center justify-center rounded-full bg-indigo-100">
                <Bot className="h-5 w-5 text-violet-700" />
              </div>
              <div className="flex-1 rounded-lg border border-slate-200 bg-white p-5 shadow-sm">
                <p className="text-sm font-semibold leading-relaxed">
                  I found several great SUV options for you in Kathmandu under 50 lakh. Here are my top recommendations:
                </p>
                <div className="mt-4 grid gap-3 md:grid-cols-3">
                  {vehicles.map((vehicle) => (
                    <div key={vehicle.name} className="overflow-hidden rounded-lg border border-slate-200 bg-white">
                      <img src={vehicle.image} alt={vehicle.name} className="h-24 w-full object-cover" />
                      <div className="space-y-2 p-3">
                        <h3 className="text-sm font-bold">{vehicle.name}</h3>
                        <p className="text-xs text-muted-foreground">{vehicle.meta}</p>
                        <div className="flex items-center justify-between gap-2">
                          <p className="text-sm font-black">{vehicle.price}</p>
                          <span className="rounded-full bg-emerald-50 px-2 py-1 text-[11px] font-bold text-emerald-700">
                            {vehicle.score}
                          </span>
                        </div>
                        <p className="flex items-center gap-1 text-xs text-muted-foreground">
                          <Star className="h-3.5 w-3.5 fill-amber-400 text-amber-400" />
                          {vehicle.rating}
                        </p>
                      </div>
                    </div>
                  ))}
                </div>
                <p className="mt-4 text-sm font-medium">
                  These SUVs fit your budget and are perfect for family use. Would you like to see more options or compare these vehicles?
                </p>
              </div>
            </div>

            <div className="flex items-center gap-3 rounded-lg border border-slate-200 bg-white p-3 shadow-sm">
              <input
                className="h-11 min-w-0 flex-1 bg-transparent px-3 text-sm outline-none placeholder:text-muted-foreground"
                placeholder="Ask anything about vehicles..."
              />
              <Link href="/buy" className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg bg-violet-600 text-white shadow-lg shadow-violet-950/25 transition hover:bg-violet-500" title="Open buy assistant">
                <Send className="h-5 w-5" />
              </Link>
            </div>
            <p className="text-center text-xs text-muted-foreground">AI responses may not always be 100% accurate. Please verify details before making decisions.</p>
          </div>
        </div>
      </section>

      <aside className="space-y-6">
        <div className="card-premium p-6">
          <div className="mb-5 flex items-center justify-between">
            <h2 className="font-black">Popular Searches</h2>
            <Link href="/listings" className="rounded-lg bg-violet-50 px-3 py-2 text-xs font-bold text-violet-700">
              View all
            </Link>
          </div>
          <div className="grid grid-cols-2 gap-3">
            {searches.map((item) => {
              const Icon = item.icon;
              return (
                <Link key={item.label} href="/listings" className="flex gap-3 rounded-lg bg-slate-100/80 p-4 transition hover:bg-violet-50">
                  <Icon className="mt-1 h-5 w-5 shrink-0 text-violet-600" />
                  <span>
                    <span className="block text-sm font-bold">{item.label}</span>
                    <span className="text-xs text-muted-foreground">{item.count}</span>
                  </span>
                </Link>
              );
            })}
          </div>
        </div>

        <div className="card-premium p-6">
          <h2 className="mb-4 font-black">Quick Actions</h2>
          <div className="divide-y divide-slate-200">
            {actions.map((action) => {
              const Icon = action.icon;
              return (
                <Link key={action.label} href={action.href} className="flex items-center gap-4 py-4 first:pt-0 last:pb-0">
                  <span className="flex h-11 w-11 items-center justify-center rounded-lg bg-violet-50 text-violet-700">
                    <Icon className="h-5 w-5" />
                  </span>
                  <span className="min-w-0 flex-1">
                    <span className="block text-sm font-bold">{action.label}</span>
                    <span className="text-sm text-muted-foreground">{action.desc}</span>
                  </span>
                  <ChevronRight className="h-5 w-5 text-slate-400" />
                </Link>
              );
            })}
          </div>
        </div>

        <div className="overflow-hidden rounded-lg bg-gradient-to-r from-[#150c55] to-[#8b48c9] p-7 text-white shadow-xl shadow-violet-950/20">
          <div className="flex items-center justify-between gap-5">
            <div>
              <h2 className="font-black">AI Powered. Human Trusted.</h2>
              <p className="mt-4 text-sm leading-relaxed text-violet-50">
                Our AI analyzes thousands of listings to bring you the best matches.
              </p>
            </div>
            <Bot className="h-16 w-16 shrink-0 text-violet-100" />
          </div>
        </div>

        <div className="card-premium p-6">
          <div className="flex items-center justify-between gap-4">
            <div>
              <h2 className="font-black">Excellent</h2>
              <p className="mt-3 text-sm text-muted-foreground">4.7 out of 5 based on 2,384 reviews</p>
            </div>
            <div className="text-right">
              <div className="flex gap-1">
                {[1, 2, 3, 4, 5].map((n) => (
                  <span key={n} className="flex h-7 w-7 items-center justify-center rounded-sm bg-emerald-500">
                    <Star className="h-4 w-4 fill-white text-white" />
                  </span>
                ))}
              </div>
              <p className="mt-3 text-sm font-bold text-emerald-600">Trustpilot</p>
            </div>
          </div>
        </div>
      </aside>
    </div>
  );
}
