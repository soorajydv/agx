"use client";

import { useVehicles } from "@/lib/hooks/use-vehicles";
import { VehicleCard } from "@/components/vehicles/VehicleCard";
import { useState } from "react";
import { Search, SlidersHorizontal } from "lucide-react";

export default function ListingsPage() {
  const [search, setSearch] = useState("");
  const { data, isLoading } = useVehicles({ limit: 50 });

  const filtered = data?.items?.filter(
    (v) =>
      v.make.toLowerCase().includes(search.toLowerCase()) ||
      v.model.toLowerCase().includes(search.toLowerCase()) ||
      v.location.toLowerCase().includes(search.toLowerCase())
  );

  return (
    <div className="mx-auto max-w-7xl p-4 sm:p-6 lg:p-8">
      <div className="mb-8 flex flex-col justify-between gap-4 rounded-lg border border-white/70 bg-white/70 p-5 shadow-sm shadow-slate-900/5 backdrop-blur-xl sm:flex-row sm:items-center">
        <div>
          <p className="text-xs font-bold uppercase tracking-wide text-violet-600">Marketplace</p>
          <h1 className="mt-2 text-2xl font-black tracking-tight sm:text-3xl">Vehicle Listings</h1>
          <p className="mt-2 text-sm text-muted-foreground">
            {data?.total || 0} vehicles available
          </p>
        </div>
        <div className="flex w-full gap-3 sm:w-auto">
          <div className="relative min-w-0 flex-1 sm:w-80">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-muted-foreground" />
            <input
              placeholder="Search vehicles..."
              className="input-premium h-11 w-full rounded-lg bg-white pl-10"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <button className="flex h-11 w-11 shrink-0 items-center justify-center rounded-lg bg-violet-600 text-white shadow-lg shadow-violet-950/20 transition hover:bg-violet-500" title="Filters">
            <SlidersHorizontal className="h-5 w-5" />
          </button>
        </div>
      </div>

      {isLoading ? (
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-6">
          {[...Array(6)].map((_, i) => (
            <div key={i} className="overflow-hidden rounded-lg border border-white/70 bg-white/70">
              <div className="aspect-[16/10] shimmer" />
              <div className="p-5 space-y-3">
                <div className="h-5 w-3/4 rounded shimmer" />
                <div className="h-7 w-1/2 rounded shimmer" />
                <div className="h-4 w-full rounded shimmer" />
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4 sm:gap-6">
          {filtered?.map((vehicle, i) => (
            <div key={vehicle.id} className="animate-in" style={{ animationDelay: `${i * 0.05}s` }}>
              <VehicleCard vehicle={vehicle} />
            </div>
          ))}
        </div>
      )}

      {filtered?.length === 0 && (
        <div className="text-center py-20">
          <div className="h-16 w-16 rounded-2xl bg-muted flex items-center justify-center mx-auto mb-4">
            <svg className="w-8 h-8 text-muted-foreground" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5} d="M21 21l-6-6m2-5a7 7 0 11-14 0 7 7 0 0114 0z" />
            </svg>
          </div>
          <p className="text-muted-foreground font-medium">No vehicles found</p>
          <p className="text-sm text-muted-foreground mt-1">Try adjusting your search criteria</p>
        </div>
      )}
    </div>
  );
}
