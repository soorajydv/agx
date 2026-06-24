from typing import Any, Optional

from app.db.repositories.vehicle_repo import VehicleRepository
from app.db.session import async_session_factory
from app.agents.buy_agent.schemas import UserPreferences, RankedVehicle
from app.telemetry.logger import get_logger

logger = get_logger(__name__)


class BuyAgentTools:
    async def search_vehicles(self, prefs: UserPreferences) -> list[dict]:
        async with async_session_factory() as session:
            repo = VehicleRepository(session)
            vehicles, total = await repo.search(
                make=prefs.make,
                model=prefs.model,
                min_year=prefs.year_min,
                max_year=prefs.year_max,
                min_price=prefs.budget_min,
                max_price=prefs.budget_max,
                fuel_type=prefs.fuel_type,
                body_type=prefs.body_type,
                transmission=prefs.transmission,
                max_mileage=prefs.max_mileage,
                location=prefs.location,
                sort_by="price",
                sort_order="asc",
                limit=20,
            )
            return [
                {
                    "id": str(v.id),
                    "make": v.make,
                    "model": v.model,
                    "year": v.year,
                    "fuel_type": v.fuel_type,
                    "body_type": v.body_type,
                    "transmission": v.transmission,
                    "mileage": v.mileage,
                    "price": v.price,
                    "currency": v.currency,
                    "location": v.location,
                    "description": v.description,
                    "features": v.features,
                }
                for v in vehicles
            ]

    async def get_vehicle_detail(self, vehicle_id: str) -> Optional[dict]:
        from uuid import UUID
        async with async_session_factory() as session:
            repo = VehicleRepository(session)
            vehicle = await repo.get(UUID(vehicle_id))
            if vehicle:
                return {
                    "id": str(vehicle.id),
                    "make": vehicle.make,
                    "model": vehicle.model,
                    "year": vehicle.year,
                    "fuel_type": vehicle.fuel_type,
                    "body_type": vehicle.body_type,
                    "transmission": vehicle.transmission,
                    "mileage": vehicle.mileage,
                    "price": vehicle.price,
                    "currency": vehicle.currency,
                    "location": vehicle.location,
                    "description": vehicle.description,
                    "features": vehicle.features,
                }
            return None

    async def get_similar_vehicles(self, vehicle_id: str) -> list[dict]:
        from uuid import UUID
        async with async_session_factory() as session:
            repo = VehicleRepository(session)
            vehicles = await repo.get_similar(UUID(vehicle_id))
            return [
                    {
                        "id": str(v.id),
                        "make": v.make,
                        "model": v.model,
                        "year": v.year,
                        "price": v.price,
                        "fuel_type": v.fuel_type,
                        "body_type": v.body_type,
                        "transmission": v.transmission,
                        "mileage": v.mileage,
                        "location": v.location,
                    }
                    for v in vehicles
                ]

    def keyword_extract(self, text: str) -> UserPreferences:
        prefs = UserPreferences()
        lower = text.lower()

        make_map = {
            "toyota": "toyota", "honda": "honda", "suzuki": "suzuki", "maruti": "suzuki",
            "hyundai": "hyundai", "kia": "kia", "nissan": "nissan", "datsun": "nissan",
            "mitsubishi": "mitsubishi", "bmw": "bmw", "mercedes": "mercedes-benz",
            "benz": "mercedes-benz", "audi": "audi", "ford": "ford",
            "volkswagen": "volkswagen", "vw": "volkswagen", "mahindra": "mahindra",
            "tata": "tata", "jeep": "jeep", "mg": "mg", "skoda": "skoda",
            "volvo": "volvo", "ferrari": "ferrari", "lamborghini": "lamborghini",
            "lambo": "lamborghini", "porsche": "porsche", "bentley": "bentley",
            "rolls royce": "rolls-royce", "mazda": "mazda", "tesla": "tesla",
            "jaguar": "jaguar", "land rover": "land-rover", "range rover": "land-rover",
            "chevrolet": "chevrolet", "dodge": "dodge", "subaru": "subaru",
            "renault": "renault", "fiat": "fiat",
        }
        for keyword, canonical in make_map.items():
            if keyword in lower:
                prefs.make = canonical.title()
                break

        fuel_map = {
            "petrol": ("petrol", "gasoline", "gas"),
            "diesel": ("diesel",),
            "electric": ("electric", "ev", "electric vehicle"),
            "hybrid": ("hybrid", "plug-in"),
        }
        for fuel, keywords in fuel_map.items():
            if any(k in lower for k in keywords):
                prefs.fuel_type = fuel
                break

        body_map = {
            "suv": ("suv", "sports utility", "off-road"),
            "sedan": ("sedan", "saloon"),
            "hatchback": ("hatchback", "hatch"),
            "pickup": ("pickup", "pick up", "truck"),
            "van": ("van", "minivan", "mpv"),
            "coupe": ("coupe",),
            "convertible": ("convertible", "cabriolet"),
        }
        for body, keywords in body_map.items():
            if any(k in lower for k in keywords):
                prefs.body_type = body
                break

        if any(k in lower for k in ("automatic", "auto", "at")):
            prefs.transmission = "automatic"
        elif any(k in lower for k in ("manual", "manual transmission", "mt", "stick")):
            prefs.transmission = "manual"

        cities = ["kathmandu", "pokhara", "lalitpur", "bhaktapur", "chitwan",
                   "bharatpur", "biratnagar", "birgunj", "butwal", "dharan",
                   "nepalgunj", "hetauda", "damak", "tulsipur", "janakpur"]
        for city in cities:
            if city in lower:
                prefs.location = city.capitalize()
                break

        return prefs

    def rank_vehicles(
        self, vehicles: list[dict], prefs: UserPreferences
    ) -> list[RankedVehicle]:
        scored = []
        for v in vehicles:
            score = 50.0
            reasons = []

            if prefs.budget_max and v["price"] <= prefs.budget_max:
                score += 20
                reasons.append("Within budget")
            elif prefs.budget_max:
                score -= 20 * (v["price"] - prefs.budget_max) / prefs.budget_max
                reasons.append("Above budget")

            if prefs.fuel_type and v["fuel_type"].lower() == prefs.fuel_type.lower():
                score += 15
                reasons.append("Preferred fuel type")

            if prefs.make and v["make"].lower() == prefs.make.lower():
                score += 10
                reasons.append("Preferred brand")

            if prefs.max_mileage and v["mileage"] <= prefs.max_mileage:
                score += 10
                reasons.append("Low mileage")
            elif prefs.max_mileage:
                score -= 5

            if prefs.body_type:
                v_body = v.get("body_type")
                if v_body and v_body.lower() == prefs.body_type.lower():
                    score += 10
                    reasons.append("Preferred body type")

            if prefs.transmission:
                v_trans = v.get("transmission")
                if v_trans and v_trans.lower() == prefs.transmission.lower():
                    score += 10
                    reasons.append("Preferred transmission")

            if prefs.location and v["location"].lower() == prefs.location.lower():
                score += 10
                reasons.append("Local vehicle")

            score = max(0, min(100, score))
            scored.append(RankedVehicle(
                vehicle_id=v["id"],
                score=round(score, 1),
                reasoning="; ".join(reasons),
                match_factors=reasons,
            ))

        scored.sort(key=lambda r: r.score, reverse=True)
        return scored
