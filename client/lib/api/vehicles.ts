import apiClient from "./client";
import {
  Vehicle,
  VehicleSearchParams,
  PaginatedResponse,
} from "@/types";

export async function searchVehicles(
  params: VehicleSearchParams
): Promise<PaginatedResponse<Vehicle>> {
  const { data } = await apiClient.get("/vehicles/search", { params });
  return data;
}

export async function getVehicle(id: string): Promise<Vehicle> {
  const { data } = await apiClient.get(`/vehicles/${id}`);
  return data;
}

export async function createVehicle(
  vehicle: Omit<
    Vehicle,
    "id" | "status" | "created_at" | "updated_at"
  >
): Promise<Vehicle> {
  const { data } = await apiClient.post("/vehicles/", vehicle);
  return data;
}
