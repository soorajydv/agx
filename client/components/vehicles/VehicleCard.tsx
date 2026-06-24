"use client";

import { Vehicle } from "@/types";
import { formatPrice, formatMileage } from "@/lib/utils";
import { Gauge, MapPin, Search, Star } from "lucide-react";

interface VehicleCardProps {
  vehicle: Vehicle;
  onViewDetails?: (id: string) => void;
}

export function VehicleCard({ vehicle }: VehicleCardProps) {
  return (
    <div className="group relative overflow-hidden rounded-lg border border-white/70 bg-white/85 shadow-sm shadow-slate-900/5 transition-all duration-300 hover:-translate-y-1 hover:shadow-xl hover:shadow-violet-950/10">
      <div className="aspect-[16/10] bg-gradient-to-br from-muted to-muted/50 flex items-center justify-center relative overflow-hidden">
        {vehicle.images?.[0] ? (
          <img
            src={vehicle.images[0]}
            alt={`${vehicle.make} ${vehicle.model}`}
            className="w-full h-full object-cover group-hover:scale-105 transition-transform duration-500"
          />
        ) : (
          <div className="text-center">
            <svg className="w-12 h-12 mx-auto text-muted-foreground/30" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1} d="M4 16l4.586-4.586a2 2 0 012.828 0L16 16m-2-2l1.586-1.586a2 2 0 012.828 0L20 14m-6-6h.01M6 20h12a2 2 0 002-2V6a2 2 0 00-2-2H6a2 2 0 00-2 2v12a2 2 0 002 2z" />
            </svg>
            <span className="text-xs text-muted-foreground mt-2 block">No image</span>
          </div>
        )}
        <div className="absolute right-3 top-3 rounded-full bg-white/90 px-2.5 py-1 text-xs font-bold text-violet-700 shadow-sm backdrop-blur-sm">
          {vehicle.fuel_type}
        </div>
      </div>

      <div className="p-4 sm:p-5">
        <div className="flex items-start justify-between gap-2 mb-2">
          <h3 className="font-semibold text-base leading-tight line-clamp-1">
            {vehicle.year} {vehicle.make} {vehicle.model}
          </h3>
        </div>

        <p className="mb-3 text-xl font-black text-violet-700">
          {formatPrice(vehicle.price, vehicle.currency)}
        </p>

        <div className="flex flex-wrap gap-3 text-xs text-muted-foreground">
          <span className="inline-flex items-center gap-1">
            <Gauge className="h-3.5 w-3.5" />
            {formatMileage(vehicle.mileage)}
          </span>
          <span className="inline-flex items-center gap-1">
            <MapPin className="h-3.5 w-3.5" />
            {vehicle.location}
          </span>
          <span className="inline-flex items-center gap-1">
            <Star className="h-3.5 w-3.5 fill-amber-400 text-amber-400" />
            Verified
          </span>
        </div>

        {vehicle.description && (
          <p className="mt-3 text-xs text-muted-foreground line-clamp-2 leading-relaxed">
            {vehicle.description}
          </p>
        )}

        <button
          className="btn-premium mt-4 h-10 w-full gap-2 rounded-lg border border-violet-200 bg-violet-50 text-sm font-bold text-violet-700 transition-all duration-200 hover:border-violet-300 hover:bg-violet-100"
        >
          <Search className="h-4 w-4" />
          View Details
        </button>
      </div>
    </div>
  );
}
