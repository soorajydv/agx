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
            <Link href="/dashboard" className="space-y-1">
              <div className="text-3xl font-black leading-none text-blue-700">
                AG<span className="text-blue-600">X</span>
              </div>
              <p className="text-xs text-slate-500">Vehicle Marketplace</p>
            </Link>
          </div>

          <div className="px-4 pt-5">
            <Link
              href="/sell"
              onClick={() => setSidebarOpen(false)}
              className="flex h-11 w-full items-center justify-center gap-2 rounded-lg bg-blue-600 text-sm font-semibold text-white shadow-sm shadow-blue-600/20 transition hover:bg-blue-500"
            >
              <Plus className="h-4 w-4" />
              Sell Your Vehicle
            </Link>
          </div>

          <nav className="space-y-1 px-3 pt-6">
            {navItems.map((item) => {
              const Icon = item.icon;
              const isActive = "href" in item && pathname === item.href;
              const shared =
                "flex h-11 items-center gap-3 rounded-lg px-3 text-sm font-medium transition-colors";

              if ("disabled" in item && item.disabled) {
                return (
                  <button
                    key={item.label}
                    type="button"
                    className={`${shared} text-slate-700 hover:bg-slate-50`}
                    title="Coming soon"
                  >
                    <Icon className="h-5 w-5" />
                    {item.label}
                  </button>
                );
              }

              return (
                <Link
                  key={item.href}
                  href={item.href}
                  onClick={() => setSidebarOpen(false)}
                  className={`${shared} ${
                    isActive
                      ? "bg-blue-50 text-blue-700 ring-1 ring-inset ring-blue-100"
                      : "text-slate-700 hover:bg-slate-50 hover:text-slate-900"
                  }`}
                >
                  <Icon className="h-5 w-5" />
                  {item.label}
                </Link>
              );
            })}
          </nav>

          <div className="absolute bottom-5 left-4 right-4">
            <div className="rounded-lg border border-blue-100 bg-[#f5f8ff] p-5 shadow-sm">
              <div className="flex items-start gap-3">
                <div className="flex h-8 w-8 items-center justify-center rounded-lg bg-amber-100 text-amber-500">
                  <Crown className="h-4 w-4" />
                </div>
                <div className="min-w-0">
                  <h2 className="text-sm font-semibold text-slate-900">Upgrade to Premium</h2>
                  <p className="mt-2 text-sm leading-5 text-slate-600">
                    Get more visibility and sell faster.
                  </p>
                </div>
              </div>
              <button className="mt-4 h-10 w-full rounded-lg border border-blue-200 bg-white text-sm font-semibold text-blue-700 shadow-sm transition hover:bg-blue-50">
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
          <header className="flex h-16 items-center border-b border-slate-200 bg-white/90 px-4 backdrop-blur-xl sm:px-6 lg:px-8">
            <button
              className="flex h-10 w-10 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-700 shadow-sm transition hover:bg-slate-50 lg:hidden"
              onClick={() => setSidebarOpen(true)}
              title="Open navigation"
            >
              <Menu className="mx-auto h-5 w-5" />
            </button>
            <div className="flex-1 sm:hidden" />
            <div className="ml-auto flex items-center gap-3 sm:gap-5">
              <button className="relative flex h-10 w-10 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-700 shadow-sm transition hover:bg-slate-50" title="Notifications">
                <Bell className="mx-auto h-5 w-5" />
                <span className="absolute right-2 top-2 h-2.5 w-2.5 rounded-full bg-blue-600" />
              </button>
              <button className="flex items-center gap-2 rounded-full border border-slate-200 bg-white px-2 py-1.5 shadow-sm transition hover:bg-slate-50">
                <img
                  src="https://images.unsplash.com/photo-1494790108377-be9c29b29330?auto=format&fit=crop&w=128&q=80"
                  alt="Suman Shrestha"
                  className="h-8 w-8 rounded-full object-cover"
                />
                <span className="hidden text-left sm:block">
                  <span className="block text-sm font-semibold text-slate-900">Suman Shrestha</span>
                </span>
                <ChevronDown className="h-4 w-4 text-slate-500" />
              </button>
            </div>
          </header>

          <main className="flex-1 overflow-auto bg-[#f3f7fb] scrollbar-thin">
            {children}
          </main>
        </div>
      </div>
    </div>
  );
}
