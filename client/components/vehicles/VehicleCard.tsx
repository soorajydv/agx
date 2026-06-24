"use client";

import Link from "next/link";
import { Vehicle } from "@/types";
import { formatPrice, formatMileage } from "@/lib/utils";
import { Gauge, MapPin, Search, Star } from "lucide-react";

interface VehicleCardProps {
  vehicle: Vehicle;
}

export function VehicleCard({ vehicle }: VehicleCardProps) {
  return (
    <div className="group relative overflow-hidden rounded-lg border border-slate-200 bg-white shadow-sm shadow-slate-900/5 transition-all duration-300 hover:-translate-y-1 hover:shadow-xl hover:shadow-blue-950/10">
      <Link href={`/listings/${vehicle.id}`} className="block aspect-[16/10] overflow-hidden bg-gradient-to-br from-slate-100 to-slate-50">
        <img
          src={vehicle.images?.[0] || "/placeholder.png"}
          alt={`${vehicle.make} ${vehicle.model}`}
          className="h-full w-full object-cover transition-transform duration-500 group-hover:scale-105"
        />
        <div className="absolute right-3 top-3 rounded-full bg-white/90 px-2.5 py-1 text-xs font-bold text-blue-700 shadow-sm backdrop-blur-sm">
          {vehicle.fuel_type}
        </div>
      </Link>

      <div className="p-4 sm:p-5">
        <div className="mb-2 flex items-start justify-between gap-2">
          <h3 className="line-clamp-1 text-base font-semibold leading-tight text-slate-900">
            {vehicle.year} {vehicle.make} {vehicle.model}
          </h3>
        </div>

        <p className="mb-3 text-xl font-black text-blue-700">
          {formatPrice(vehicle.price, vehicle.currency)}
        </p>

        <div className="flex flex-wrap gap-3 text-xs text-slate-500">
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
          <p className="mt-3 line-clamp-2 text-xs leading-relaxed text-slate-500">
            {vehicle.description}
          </p>
        )}

        <Link
          href={`/listings/${vehicle.id}`}
          className="mt-4 flex h-10 w-full items-center justify-center gap-2 rounded-lg border border-blue-200 bg-blue-50 text-sm font-bold text-blue-700 transition-all duration-200 hover:border-blue-300 hover:bg-blue-100 active:scale-[0.98]"
        >
          <Search className="h-4 w-4" />
          View Details
        </Link>
      </div>
    </div>
  );
}
