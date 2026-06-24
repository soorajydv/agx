import { type ClassValue, clsx } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export function formatPrice(price: number, currency: string = "NPR"): string {
  return `${currency} ${price.toLocaleString("en-IN")}`;
}

export function formatMileage(mileage: number): string {
  return `${mileage.toLocaleString("en-IN")} km`;
}
