"use client";

import { useVehicles } from "@/lib/hooks/use-vehicles";
import { VehicleCard } from "@/components/vehicles/VehicleCard";
import { useState, useMemo, useEffect } from "react";
import { Search, SlidersHorizontal, Car, X, ChevronLeft, ChevronRight } from "lucide-react";
import { VehicleSearchParams } from "@/types";
import { cn } from "@/lib/utils";

const FUEL_OPTIONS = ["petrol", "diesel", "electric", "hybrid", "cng"];
const SORT_OPTIONS = [
  { value: "price_asc", label: "Price: Low to High" },
  { value: "price_desc", label: "Price: High to Low" },
  { value: "year_desc", label: "Year: Newest First" },
  { value: "year_asc", label: "Year: Oldest First" },
  { value: "mileage_asc", label: "Mileage: Low to High" },
  { value: "mileage_desc", label: "Mileage: High to Low" },
];

export default function ListingsPage() {
  const [search, setSearch] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");
  const [showFilters, setShowFilters] = useState(false);
  const [offset, setOffset] = useState(0);
  const limit = 12;

  useEffect(() => {
    const timer = setTimeout(() => {
      setDebouncedSearch(search);
      setOffset(0);
    }, 300);
    return () => clearTimeout(timer);
  }, [search]);

  const [filters, setFilters] = useState<{
    fuel_type: string;
    min_year: string;
    max_year: string;
    min_price: string;
    max_price: string;
    max_mileage: string;
    location: string;
    sort: string;
  }>({
    fuel_type: "",
    min_year: "",
    max_year: "",
    min_price: "",
    max_price: "",
    max_mileage: "",
    location: "",
    sort: "price_asc",
  });

  const params: VehicleSearchParams = useMemo(() => {
    const p: VehicleSearchParams = { limit, offset };
    if (debouncedSearch.trim()) p.q = debouncedSearch.trim();
    if (filters.fuel_type) p.fuel_type = filters.fuel_type;
    if (filters.min_year) p.min_year = parseInt(filters.min_year);
    if (filters.max_year) p.max_year = parseInt(filters.max_year);
    if (filters.min_price) p.min_price = parseFloat(filters.min_price);
    if (filters.max_price) p.max_price = parseFloat(filters.max_price);
    if (filters.max_mileage) p.max_mileage = parseInt(filters.max_mileage);
    if (filters.location) p.location = filters.location;
    if (filters.sort) {
      const [sort_by, sort_order] = filters.sort.split("_");
      p.sort_by = sort_by;
      p.sort_order = sort_order;
    }
    return p;
  }, [filters, offset, debouncedSearch]);

  const { data, isLoading } = useVehicles(params);

  const totalPages = Math.ceil((data?.total || 0) / limit);
  const currentPage = Math.floor(offset / limit) + 1;

  const goToPage = (page: number) => {
    setOffset((page - 1) * limit);
  };

  const hasActiveFilters = Object.values(filters).some((v) => v !== "");

  const clearFilters = () => {
    setFilters({
      fuel_type: "",
      min_year: "",
      max_year: "",
      min_price: "",
      max_price: "",
      max_mileage: "",
      location: "",
      sort: "price_asc",
    });
    setOffset(0);
  };

  const updateFilter = (key: string, value: string) => {
    setFilters((prev) => ({ ...prev, [key]: value }));
    setOffset(0);
  };

  return (
    <div className="mx-auto max-w-7xl px-4 py-6 sm:px-6 lg:px-8">
      <div className="mb-6 flex flex-col justify-between gap-4 rounded-lg border border-slate-200 bg-white p-5 shadow-sm shadow-slate-900/5 sm:flex-row sm:items-center">
        <div>
          <p className="text-xs font-bold uppercase tracking-wide text-blue-600">Marketplace</p>
          <h1 className="mt-1 text-2xl font-black tracking-tight text-slate-900 sm:text-3xl">Vehicle Listings</h1>
          <p className="mt-1 text-sm text-slate-500">
            {data?.total || 0} vehicles available
          </p>
        </div>
        <div className="flex w-full gap-3 sm:w-auto">
          <div className="relative min-w-0 flex-1 sm:w-80">
            <Search className="absolute left-3 top-1/2 h-4 w-4 -translate-y-1/2 text-slate-400" />
            <input
              placeholder="Search vehicles..."
              className="h-11 w-full rounded-lg border border-slate-200 bg-white pl-10 pr-4 text-sm text-slate-900 outline-none transition placeholder:text-slate-400 focus:border-blue-300 focus:ring-4 focus:ring-blue-500/10"
              value={search}
              onChange={(e) => setSearch(e.target.value)}
            />
          </div>
          <button
            onClick={() => setShowFilters(!showFilters)}
            className={cn(
              "flex h-11 w-11 shrink-0 items-center justify-center rounded-lg transition-all active:scale-95",
              showFilters || hasActiveFilters
                ? "bg-blue-600 text-white shadow-sm"
                : "bg-blue-600 text-white shadow-sm hover:bg-blue-500"
            )}
            title="Filters"
          >
            <SlidersHorizontal className="h-5 w-5" />
          </button>
        </div>
      </div>

      {showFilters && (
        <div className="mb-6 rounded-lg border border-slate-200 bg-white p-5 shadow-sm">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm font-semibold text-slate-900">Filters</h2>
            {hasActiveFilters && (
              <button
                onClick={clearFilters}
                className="inline-flex items-center gap-1 text-xs font-medium text-blue-600 hover:text-blue-700"
              >
                <X className="h-3.5 w-3.5" />
                Clear all
              </button>
            )}
          </div>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-600">Fuel Type</label>
              <select
                value={filters.fuel_type}
                onChange={(e) => updateFilter("fuel_type", e.target.value)}
                className="h-10 w-full rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-700 outline-none focus:border-blue-300 focus:ring-4 focus:ring-blue-500/10"
              >
                <option value="">All</option>
                {FUEL_OPTIONS.map((f) => (
                  <option key={f} value={f}>{f.charAt(0).toUpperCase() + f.slice(1)}</option>
                ))}
              </select>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-600">Location</label>
              <input
                value={filters.location}
                onChange={(e) => updateFilter("location", e.target.value)}
                placeholder="e.g. Kathmandu"
                className="h-10 w-full rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-700 outline-none placeholder:text-slate-400 focus:border-blue-300 focus:ring-4 focus:ring-blue-500/10"
              />
            </div>
            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-600">Min Year</label>
                <input
                  type="number"
                  value={filters.min_year}
                  onChange={(e) => updateFilter("min_year", e.target.value)}
                  placeholder="2020"
                  className="h-10 w-full rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-700 outline-none placeholder:text-slate-400 focus:border-blue-300 focus:ring-4 focus:ring-blue-500/10"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-600">Max Year</label>
                <input
                  type="number"
                  value={filters.max_year}
                  onChange={(e) => updateFilter("max_year", e.target.value)}
                  placeholder="2024"
                  className="h-10 w-full rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-700 outline-none placeholder:text-slate-400 focus:border-blue-300 focus:ring-4 focus:ring-blue-500/10"
                />
              </div>
            </div>
            <div className="grid grid-cols-2 gap-2">
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-600">Min Price</label>
                <input
                  type="number"
                  value={filters.min_price}
                  onChange={(e) => updateFilter("min_price", e.target.value)}
                  placeholder="100000"
                  className="h-10 w-full rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-700 outline-none placeholder:text-slate-400 focus:border-blue-300 focus:ring-4 focus:ring-blue-500/10"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs font-medium text-slate-600">Max Price</label>
                <input
                  type="number"
                  value={filters.max_price}
                  onChange={(e) => updateFilter("max_price", e.target.value)}
                  placeholder="5000000"
                  className="h-10 w-full rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-700 outline-none placeholder:text-slate-400 focus:border-blue-300 focus:ring-4 focus:ring-blue-500/10"
                />
              </div>
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-600">Max Mileage (km)</label>
              <input
                type="number"
                value={filters.max_mileage}
                onChange={(e) => updateFilter("max_mileage", e.target.value)}
                placeholder="50000"
                className="h-10 w-full rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-700 outline-none placeholder:text-slate-400 focus:border-blue-300 focus:ring-4 focus:ring-blue-500/10"
              />
            </div>
            <div>
              <label className="mb-1 block text-xs font-medium text-slate-600">Sort By</label>
              <select
                value={filters.sort}
                onChange={(e) => updateFilter("sort", e.target.value)}
                className="h-10 w-full rounded-lg border border-slate-200 bg-white px-3 text-sm text-slate-700 outline-none focus:border-blue-300 focus:ring-4 focus:ring-blue-500/10"
              >
                {SORT_OPTIONS.map((o) => (
                  <option key={o.value} value={o.value}>{o.label}</option>
                ))}
              </select>
            </div>
          </div>
        </div>
      )}

      {isLoading ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 sm:gap-6">
          {[...Array(6)].map((_, i) => (
            <div key={i} className="overflow-hidden rounded-lg border border-slate-200 bg-white">
              <div className="shimmer aspect-[16/10]" />
              <div className="space-y-3 p-5">
                <div className="h-5 w-3/4 rounded shimmer" />
                <div className="h-7 w-1/2 rounded shimmer" />
                <div className="h-4 w-full rounded shimmer" />
              </div>
            </div>
          ))}
        </div>
      ) : (
        <>
          <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3 sm:gap-6">
            {data?.items?.map((vehicle, i) => (
              <div key={vehicle.id} className="animate-in" style={{ animationDelay: `${i * 0.05}s` }}>
                <VehicleCard vehicle={vehicle} />
              </div>
            ))}
          </div>

          {data?.items?.length === 0 && (
            <div className="py-20 text-center">
              <div className="mx-auto mb-4 flex h-16 w-16 items-center justify-center rounded-2xl bg-blue-50">
                <Car className="h-8 w-8 text-blue-400" />
              </div>
              <p className="font-medium text-slate-700">No vehicles found</p>
              <p className="mt-1 text-sm text-slate-500">Try adjusting your search or filter criteria</p>
              {hasActiveFilters && (
                <button
                  onClick={clearFilters}
                  className="mt-4 inline-flex items-center gap-1 text-sm font-medium text-blue-600 hover:text-blue-700"
                >
                  <X className="h-3.5 w-3.5" />
                  Clear filters
                </button>
              )}
            </div>
          )}

          {totalPages > 1 && (
            <div className="mt-8 flex items-center justify-center gap-2">
              <button
                onClick={() => goToPage(currentPage - 1)}
                disabled={currentPage <= 1}
                className="flex h-10 w-10 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-600 transition hover:border-blue-200 hover:text-blue-700 disabled:opacity-40"
              >
                <ChevronLeft className="h-4 w-4" />
              </button>
              {Array.from({ length: Math.min(totalPages, 7) }, (_, i) => {
                let page: number;
                if (totalPages <= 7) {
                  page = i + 1;
                } else if (currentPage <= 4) {
                  page = i + 1;
                } else if (currentPage >= totalPages - 3) {
                  page = totalPages - 6 + i;
                } else {
                  page = currentPage - 3 + i;
                }
                return (
                  <button
                    key={page}
                    onClick={() => goToPage(page)}
                    className={cn(
                      "flex h-10 w-10 items-center justify-center rounded-lg text-sm font-medium transition",
                      page === currentPage
                        ? "bg-blue-600 text-white shadow-sm"
                        : "border border-slate-200 bg-white text-slate-600 hover:border-blue-200 hover:text-blue-700"
                    )}
                  >
                    {page}
                  </button>
                );
              })}
              <button
                onClick={() => goToPage(currentPage + 1)}
                disabled={currentPage >= totalPages}
                className="flex h-10 w-10 items-center justify-center rounded-lg border border-slate-200 bg-white text-slate-600 transition hover:border-blue-200 hover:text-blue-700 disabled:opacity-40"
              >
                <ChevronRight className="h-4 w-4" />
              </button>
            </div>
          )}
        </>
      )}
    </div>
  );
}
