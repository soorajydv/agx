"use client";

import { useParams, useRouter } from "next/navigation";
import { useVehicle } from "@/lib/hooks/use-vehicles";
import { formatPrice, formatMileage } from "@/lib/utils";
import {
  ArrowLeft, Gauge, MapPin, Calendar, Fuel,
  ChevronLeft, ChevronRight, Search,
  Sun, Bluetooth, Map, Camera, Thermometer,
  Key, Disc, Maximize2, Snowflake, Radio,
  Music, Monitor, Lamp, Zap, Shield,
  Lock, Smartphone, Droplets, Lightbulb,
  Sofa, ShieldCheck, Sparkles, Compass,
  MonitorSmartphone, Cable,
} from "lucide-react";
import { useState, useRef, useCallback } from "react";

function ImageZoom({ src, alt }: { src: string; alt: string }) {
  const containerRef = useRef<HTMLDivElement>(null);
  const [zoomed, setZoomed] = useState(false);
  const [bgPos, setBgPos] = useState("50% 50%");

  const handleMouseMove = useCallback((e: React.MouseEvent) => {
    if (!containerRef.current) return;
    const rect = containerRef.current.getBoundingClientRect();
    const x = ((e.clientX - rect.left) / rect.width) * 100;
    const y = ((e.clientY - rect.top) / rect.height) * 100;
    setBgPos(`${x}% ${y}%`);
  }, []);

  return (
    <div
      ref={containerRef}
      className="relative aspect-[16/9] bg-slate-100"
      onMouseEnter={() => setZoomed(true)}
      onMouseLeave={() => setZoomed(false)}
      onMouseMove={handleMouseMove}
    >
      <img
        src={src}
        alt={alt}
        className="h-full w-full object-cover"
        style={zoomed ? { opacity: 0 } : undefined}
      />
      {zoomed && (
        <div
          className="absolute inset-0"
          style={{
            backgroundImage: `url(${src})`,
            backgroundSize: "200%",
            backgroundPosition: bgPos,
            cursor: "zoom-in",
          }}
        />
      )}
    </div>
  );
}

export default function VehicleDetailPage() {
  const { id } = useParams<{ id: string }>();
  const router = useRouter();
  const { data: vehicle, isLoading } = useVehicle(id);
  const [imgIndex, setImgIndex] = useState(0);

  if (isLoading) {
    return (
      <div className="mx-auto max-w-5xl px-4 py-8 sm:px-6 lg:px-8">
        <div className="animate-pulse space-y-6">
          <div className="h-8 w-32 rounded bg-slate-200" />
          <div className="aspect-[16/9] rounded-lg bg-slate-200" />
          <div className="space-y-3">
            <div className="h-8 w-64 rounded bg-slate-200" />
            <div className="h-6 w-48 rounded bg-slate-200" />
          </div>
        </div>
      </div>
    );
  }

  if (!vehicle) {
    return (
      <div className="mx-auto max-w-5xl px-4 py-20 text-center sm:px-6 lg:px-8">
        <h1 className="text-2xl font-bold text-slate-900">Vehicle not found</h1>
        <button onClick={() => router.push("/listings")} className="mt-4 text-sm text-blue-600 hover:underline">
          Back to listings
        </button>
      </div>
    );
  }

  const images = vehicle.images?.length ? vehicle.images : ["/placeholder.png"];
  const prevImg = () => setImgIndex((i) => (i > 0 ? i - 1 : images.length - 1));
  const nextImg = () => setImgIndex((i) => (i < images.length - 1 ? i + 1 : 0));
  const features = vehicle.features && typeof vehicle.features === "object"
    ? Object.entries(vehicle.features)
    : [];

  const featureIconMap: Record<string, typeof Sun> = {
    sunroof: Sun, moonroof: Sun,
    bluetooth: Bluetooth, bt: Bluetooth,
    navigation: Map, gps: Map, nav: Map,
    camera: Camera, "backup camera": Camera, "rear camera": Camera, "reverse camera": Camera,
    "heated seats": Thermometer, heated_seats: Thermometer,
    keyless: Key, "keyless entry": Key, keyless_entry: Key,
    alloy: Disc, "alloy wheels": Disc, alloys: Disc,
    "power windows": Maximize2, power_windows: Maximize2,
    ac: Snowflake, "air conditioning": Snowflake, "air conditioner": Snowflake, air_conditioning: Snowflake,
    "cruise control": Gauge, cruise_control: Gauge,
    sensor: Radio, sensors: Radio, "parking sensor": Radio, "parking sensors": Radio, parking_sensors: Radio,
    audio: Music, stereo: Music, speaker: Music,
    touchscreen: MonitorSmartphone, display: MonitorSmartphone, screen: MonitorSmartphone,
    fog: Lamp, "fog lights": Lamp, fog_lights: Lamp, fog_lamps: Lamp,
    turbo: Zap, supercharger: Zap,
    alarm: Shield, immobilizer: ShieldCheck,
    "central locking": Lock, central_locking: Lock, "power lock": Lock,
    remote: Smartphone, "remote start": Smartphone,
    rain: Droplets, "rain sensor": Droplets, rain_sensor: Droplets,
    "auto headlights": Lightbulb, auto_headlights: Lightbulb, drl: Lightbulb, "daytime running": Lightbulb,
    leather: Sofa, "leather seats": Sofa, leather_seats: Sofa,
    airbag: ShieldCheck, airbags: ShieldCheck, abs: ShieldCheck,
    traction: Gauge, "traction control": Gauge, stability: Gauge,
    premium: Sparkles, luxurious: Sparkles,
    sport: Zap, sports: Zap,
    "4x4": Compass, "4wd": Compass, awd: Compass, "all wheel drive": Compass,
    "hill assist": Thermometer, hill_assist: Thermometer,
    electric: Zap, "power seat": Zap,
    usb: Cable, "usb port": Cable,
  };

  function getFeatureIcon(key: string) {
    const lower = key.toLowerCase().replace(/[_-]/g, " ");
    for (const [pattern, icon] of Object.entries(featureIconMap)) {
      if (lower.includes(pattern)) return icon;
    }
    return null;
  }

  return (
    <div className="mx-auto max-w-5xl px-4 py-8 sm:px-6 lg:px-8">
      <button
        onClick={() => router.back()}
        className="mb-6 inline-flex items-center gap-2 text-sm font-medium text-slate-600 transition hover:text-blue-700"
      >
        <ArrowLeft className="h-4 w-4" />
        Back
      </button>

      <div className="overflow-hidden rounded-xl border border-slate-200 bg-white shadow-sm">
        <div className="relative">
          {images.length > 1 && (
            <>
              <button
                onClick={prevImg}
                className="absolute left-3 top-1/2 z-10 flex h-10 w-10 -translate-y-1/2 items-center justify-center rounded-full bg-white/90 shadow-sm transition hover:bg-white"
              >
                <ChevronLeft className="h-5 w-5 text-slate-700" />
              </button>
              <button
                onClick={nextImg}
                className="absolute right-3 top-1/2 z-10 flex h-10 w-10 -translate-y-1/2 items-center justify-center rounded-full bg-white/90 shadow-sm transition hover:bg-white"
              >
                <ChevronRight className="h-5 w-5 text-slate-700" />
              </button>
            </>
          )}
          <ImageZoom src={images[imgIndex]} alt={`${vehicle.make} ${vehicle.model}`} />
          {images.length > 1 && (
            <div className="absolute bottom-3 left-1/2 flex -translate-x-1/2 gap-1.5">
              {images.map((_, i) => (
                <button
                  key={i}
                  onClick={() => setImgIndex(i)}
                  className={`h-2 rounded-full transition-all ${
                    i === imgIndex ? "w-6 bg-white" : "w-2 bg-white/60"
                  }`}
                />
              ))}
            </div>
          )}
        </div>

        <div className="p-6 sm:p-8">
          <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-start">
            <div>
              <h1 className="text-2xl font-black text-slate-900 sm:text-3xl">
                {vehicle.year} {vehicle.make} {vehicle.model}
              </h1>
              <p className="mt-1 text-sm text-slate-500">{vehicle.location}</p>
            </div>
            <p className="text-3xl font-black text-blue-700">
              {formatPrice(vehicle.price, vehicle.currency)}
            </p>
          </div>

          <div className="mt-6 flex flex-wrap gap-3">
            <span className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-700">
              <Calendar className="h-4 w-4 text-slate-400" />
              {vehicle.year}
            </span>
            <span className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-700">
              <Gauge className="h-4 w-4 text-slate-400" />
              {formatMileage(vehicle.mileage)}
            </span>
            <span className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-700">
              <Fuel className="h-4 w-4 text-slate-400" />
              {vehicle.fuel_type}
            </span>
            <span className="inline-flex items-center gap-1.5 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-sm text-slate-700">
              <MapPin className="h-4 w-4 text-slate-400" />
              {vehicle.location}
            </span>
          </div>

          {vehicle.description && (
            <div className="mt-8">
              <h2 className="text-sm font-semibold text-slate-900">Description</h2>
              <div className="mt-3 space-y-2 text-sm leading-relaxed text-slate-600">
                {vehicle.description.split("\n").map((line, i) => (
                  <p key={i}>{line || "\u00A0"}</p>
                ))}
              </div>
            </div>
          )}

          {features.length > 0 && (
            <div className="mt-8">
              <h2 className="text-sm font-semibold text-slate-900">Features</h2>
              <div className="mt-3 grid grid-cols-2 gap-2 sm:grid-cols-3">
                {features.map(([key, val]) => {
                  const Icon = getFeatureIcon(key);
                  return (
                    <div
                      key={key}
                      className="inline-flex items-center gap-2 rounded-lg border border-slate-100 bg-slate-50 px-3 py-2 text-xs text-slate-700"
                    >
                      {Icon ? (
                        <Icon className="h-3.5 w-3.5 shrink-0 text-blue-600" />
                      ) : (
                        <div className="h-1.5 w-1.5 shrink-0 rounded-full bg-blue-500" />
                      )}
                      <span className="capitalize">{key.replace(/[_-]/g, " ")}</span>
                      {val !== true && typeof val === "string" && (
                        <span className="font-medium text-slate-900">{val}</span>
                      )}
                    </div>
                  );
                })}
              </div>
            </div>
          )}

          <div className="mt-8 flex items-center justify-center gap-2 rounded-lg border border-blue-100 bg-blue-50 px-5 py-4">
            <Search className="h-5 w-5 text-blue-600" />
            <span className="text-sm text-blue-700">
              Interested in this vehicle?{" "}
              <button className="font-semibold underline hover:text-blue-800">
                Contact seller
              </button>
            </span>
          </div>
        </div>
      </div>
    </div>
  );
}
