"use client";

import { useQuery, useMutation } from "@tanstack/react-query";
import {
  searchVehicles,
  getVehicle,
  createVehicle,
} from "@/lib/api/vehicles";
import { VehicleSearchParams } from "@/types";

export function useVehicles(params: VehicleSearchParams) {
  return useQuery({
    queryKey: ["vehicles", params],
    queryFn: () => searchVehicles(params),
    staleTime: 30000,
  });
}

export function useVehicle(id: string) {
  return useQuery({
    queryKey: ["vehicle", id],
    queryFn: () => getVehicle(id),
    enabled: !!id,
  });
}

export function useCreateVehicle() {
  return useMutation({
    mutationFn: createVehicle,
  });
}
