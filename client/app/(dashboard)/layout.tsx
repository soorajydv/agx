"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { useAuthStore } from "@/lib/store/auth-store";
import { useEffect, useState } from "react";
import {
  Bell,
  ChevronDown,
  Car,
  Crown,
  Home,
  Heart,
  List,
  Menu,
  Plus,
  Settings2,
  Tag,
  UserRound,
} from "lucide-react";

const navItems = [
  { href: "/dashboard", label: "Dashboard", icon: Home },
  { href: "/buy", label: "Buy Vehicles", icon: Car },
  { href: "/sell", label: "Sell Vehicles", icon: Tag },
  { href: "/listings", label: "My Listings", icon: List },
  { label: "Saved Vehicles", icon: Heart, disabled: true },
  { label: "Profile", icon: UserRound, disabled: true },
  { label: "Settings", icon: Settings2, disabled: true },
];

export default function DashboardLayout({
  children,
}: {
  children: React.ReactNode;
}) {
  const pathname = usePathname();
  const { isAuthenticated, fetchUser } = useAuthStore();
  const [sidebarOpen, setSidebarOpen] = useState(false);

  useEffect(() => {
    const token = localStorage.getItem("access_token");
    if (token && !isAuthenticated) {
      fetchUser();
    }
  }, [fetchUser, isAuthenticated]);

  return (
    <div className="min-h-screen bg-[#f3f7fb]">
      <div className="flex h-screen overflow-hidden">
        <aside className={`
          fixed inset-y-0 left-0 z-40 w-64 border-r border-slate-200 bg-white text-slate-900 shadow-[0_18px_40px_rgba(15,23,42,0.08)]
          transform transition-transform duration-300 ease-in-out
          lg:relative lg:translate-x-0
          ${sidebarOpen ? "translate-x-0" : "-translate-x-full"}
        `}>
          <div className="flex h-20 items-center justify-between border-b border-slate-200 px-5">
            <Link href="/dashboard" className="flex items-center gap-3">
              {/* <img src="/carfindicon.png" alt="AGX" className="h-9 w-9" /> */}
              <div>
                <div className="text-lg font-black leading-none text-blue-700">
                  AG<span className="text-blue-600">X</span>
                </div>
                <p className="text-[11px] text-slate-500">Vehicle Marketplace</p>
              </div>
            </Link>
          </div>

          <div className="px-4 pt-5">
            <Link
              href="/sell"
              onClick={() => setSidebarOpen(false)}
              className="flex h-11 w-full items-center justify-center gap-2 rounded-lg bg-gradient-to-r from-blue-600 to-blue-700 text-sm font-semibold text-white shadow-lg shadow-blue-950/20 transition-all hover:from-blue-500 hover:to-blue-600 active:scale-[0.98]"
            >
              <Plus className="h-4 w-4" />
              Sell Your Vehicle
            </Link>
          </div>

          <nav className="space-y-0.5 px-3 pt-6">
            {navItems.map((item) => {
              const Icon = item.icon;
              const isActive = "href" in item && pathname === item.href;
              const shared =
                "relative flex h-11 items-center gap-3 rounded-lg px-3 text-sm font-medium transition-all duration-200";

              if ("disabled" in item && item.disabled) {
                return (
                  <button
                    key={item.label}
                    type="button"
                    className={`${shared} w-full text-slate-400 hover:bg-transparent cursor-not-allowed`}
                    title="Coming soon"
                  >
                    <Icon className="h-5 w-5 text-slate-300" />
                    <span>{item.label}</span>
                    <span className="ml-auto rounded-full border border-slate-200 px-2 py-0.5 text-[10px] font-medium text-slate-400">
                      Soon
                    </span>
                  </button>
                );
              }

              return (
                <Link
                  key={item.href}
                  href={item.href!}
                  onClick={() => setSidebarOpen(false)}
                  className={`${shared} ${
                    isActive
                      ? "bg-blue-50 text-blue-700 before:absolute before:left-0 before:top-1/2 before:-translate-y-1/2 before:h-5 before:w-1 before:rounded-r-full before:bg-blue-600"
                      : "text-slate-600 hover:bg-blue-50/50 hover:text-blue-700"
                  }`}
                >
                  <Icon className={`h-5 w-5 transition-colors duration-200 ${
                    isActive ? "text-blue-600" : "text-slate-400 group-hover:text-blue-600"
                  }`} />
                  {item.label}
                </Link>
              );
            })}
          </nav>

          <div className="absolute bottom-5 left-4 right-4">
            <div className="rounded-lg bg-gradient-to-br from-blue-600 to-blue-700 p-5 shadow-lg shadow-blue-950/20">
              <div className="flex items-start gap-3">
                <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-white/20 text-white">
                  <Crown className="h-4 w-4" />
                </div>
                <div className="min-w-0">
                  <h2 className="text-sm font-semibold text-white">Go Premium</h2>
                  <p className="mt-1 text-xs leading-5 text-blue-100">
                    Get more visibility and sell faster.
                  </p>
                </div>
              </div>
              <button className="mt-4 h-10 w-full rounded-lg bg-white text-sm font-semibold text-blue-700 shadow-sm transition hover:bg-blue-50 active:scale-[0.98]">
                Upgrade Now
              </button>
            </div>
          </div>
        </aside>

        {sidebarOpen && (
          <div
            className="fixed inset-0 bg-black/50 z-30 lg:hidden"
            onClick={() => setSidebarOpen(false)}
          />
        )}

        <div className="flex min-w-0 flex-1 flex-col">
          <header className="flex h-20 items-center border-b border-slate-200 bg-white px-4 sm:px-6 lg:px-8">
            <button
              className="mr-4 flex h-10 w-10 items-center justify-center rounded-lg text-slate-500 transition hover:bg-slate-100 active:scale-95 lg:hidden"
              onClick={() => setSidebarOpen(true)}
              title="Open navigation"
            >
              <Menu className="mx-auto h-5 w-5" />
            </button>
            <div className="hidden items-center gap-2 lg:flex">
              <span className="text-lg font-black text-blue-700">
                AG<span className="text-blue-600">X</span>
              </span>
              <span className="text-xs text-slate-400">|</span>
              <span className="text-xs font-medium text-slate-500">Vehicle Marketplace</span>
            </div>
            <div className="flex-1" />
            <div className="flex items-center gap-4">
              <Bell className="h-5 w-5 text-slate-500 hover:text-slate-700 cursor-pointer transition" />
              <div className="flex items-center gap-2">
                <img
                  src="https://images.unsplash.com/photo-1494790108377-be9c29b29330?auto=format&fit=crop&w=128&q=80"
                  alt="Suman Shrestha"
                  className="h-7 w-7 rounded-full object-cover"
                />
                <span className="hidden text-sm font-semibold text-slate-900 sm:block">Suman Shrestha</span>
              </div>
            </div>
          </header>

          <main className="flex-1 overflow-auto bg-[#f3f7fb] scrollbar-none">
            {children}
          </main>
        </div>
      </div>
    </div>
  );
}
