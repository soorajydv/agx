import re
from typing import Optional

from app.db.repositories.vehicle_repo import VehicleRepository
from app.db.session import async_session_factory
from app.agents.sell_agent.schemas import VehicleData, ListingQualityScore
from app.core.money import parse_price
from app.telemetry.logger import get_logger

logger = get_logger(__name__)


class SellAgentTools:
    REQUIRED_FIELDS = ["make", "model", "year", "fuel_type", "mileage", "price", "location"]
    OPTIONAL_FIELDS = ["color", "transmission", "engine_capacity", "condition", "previous_owners"]

    async def estimate_market_price(
        self, make: str, model: str, year: int, mileage: int
    ) -> Optional[dict]:
        async with async_session_factory() as session:
            repo = VehicleRepository(session)
            vehicles, total = await repo.search(
                make=make,
                model=model,
                limit=10,
            )
            if not vehicles:
                return None

            prices = [v.price for v in vehicles if v.price > 0]
            mileages = [v.mileage for v in vehicles if v.mileage > 0]

            if not prices:
                return None

            avg_price = sum(prices) / len(prices)
            avg_mileage = sum(mileages) / len(mileages) if mileages else 0
            mileage_factor = max(0.5, min(1.5, avg_mileage / max(mileage, 1))) if mileage else 1.0
            year_factor = 1.0 - (2025 - year) * 0.02
            suggested_price = avg_price * year_factor / mileage_factor

            return {
                "suggested_price": round(suggested_price, -3),
                "avg_market_price": round(avg_price, -3),
                "min_price": round(min(prices), -3),
                "max_price": round(max(prices), -3),
                "sample_size": len(vehicles),
                "factors": {
                    "avg_market": avg_price,
                    "mileage_factor": round(mileage_factor, 2),
                    "year_factor": round(year_factor, 2),
                },
            }

    def generate_title(self, data: VehicleData) -> str:
        parts = []
        if data.year:
            parts.append(str(data.year))
        if data.make:
            parts.append(data.make)
        if data.model:
            parts.append(data.model)

        if not parts:
            return "Vehicle for Sale"

        title = " ".join(parts)
        if len(title) > 70:
            title = title[:67] + "..."

        return title

    def generate_description(self, data: VehicleData) -> str:
        lines = []
        if data.make and data.model:
            lines.append(f"{data.year or ''} {data.make} {data.model} is available for sale.")
        if data.mileage:
            lines.append(f"Odometer reads {data.mileage:,} km.")
        if data.fuel_type:
            lines.append(f"Fuel type: {data.fuel_type}.")
        if data.location:
            lines.append(f"Located in {data.location}.")
        if data.condition:
            lines.append(f"Condition: {data.condition}.")
        if data.color:
            lines.append(f"Color: {data.color}.")
        if data.transmission:
            lines.append(f"Transmission: {data.transmission}.")
        if data.features:
            lines.append(f"Features: {', '.join(data.features[:8])}.")
        if data.maintenance_history:
            lines.append(f"Maintenance: {data.maintenance_history}")

        lines.append("")
        lines.append("For more details or to schedule a test drive, please contact.")
        lines.append("Price: Negotiable.")

        return "\n".join(lines)

    def calculate_quality_score(self, data: VehicleData) -> ListingQualityScore:
        present = sum(1 for f in self.REQUIRED_FIELDS if getattr(data, f, None) is not None)
        completeness = (present / len(self.REQUIRED_FIELDS)) * 100

        missing = [f for f in self.REQUIRED_FIELDS if getattr(data, f, None) is None]
        missing += [f for f in self.OPTIONAL_FIELDS if getattr(data, f, None) is None]

        quality = completeness
        if data.description:
            quality += 10
        if len(data.images) >= 5:
            quality += 10
        elif len(data.images) >= 3:
            quality += 5
        if data.features:
            quality += min(10, len(data.features) * 2)
        if data.maintenance_history:
            quality += 5

        quality = min(100, max(0, quality))

        seo_score = completeness * 0.6
        if data.description and len(data.description) > 100:
            seo_score += 20
        if data.features:
            seo_score += 10
        if len(data.images) >= 3:
            seo_score += 10
        seo_score = min(100, max(0, seo_score))

        suggestions = []
        if "description" in missing:
            suggestions.append("Add a detailed description highlighting vehicle condition and features")
        if "make" in missing:
            suggestions.append("Specify the vehicle make/brand")
        if "model" in missing:
            suggestions.append("Specify the vehicle model")
        if "year" in missing:
            suggestions.append("Add the manufacturing year")
        if "mileage" in missing or data.mileage == 0:
            suggestions.append("Provide the current odometer reading")
        if "price" in missing:
            suggestions.append("Set an asking price")
        if "location" in missing:
            suggestions.append("Add vehicle location")
        if len(data.images) < 5:
            suggestions.append(f"Add {5 - len(data.images)} more photos (minimum 5 recommended)")
        if not data.features:
            suggestions.append("List key features to attract more buyers")
        if not data.description:
            suggestions.append("A detailed description improves search ranking")

        return ListingQualityScore(
            quality_score=round(quality, 1),
            seo_score=round(seo_score, 1),
            missing_fields=missing,
            suggestions=suggestions[:5],
            completeness=round(completeness, 1),
        )

    def extract_vehicle_data(self, text: str) -> VehicleData:
        data = VehicleData()
        text_lower = text.lower()

        # Make: known brands in natural language or after a keyword
        make_patterns = [
            r"(?:make|brand)\s*(?:is|:)?\s*([A-Za-z\s]+)",
            r"(?:my|a|the)\s+(?:(\d{4})\s+)?([A-Za-z]+(?:\s+[A-Za-z]+)?)\s+(?:[A-Za-z0-9]+)",  # "my 2023 Ferrari SF90" or "a Ferrari SF90"
        ]
        makes_list = [
            "ferrari", "lamborghini", "porsche", "bentley", "rolls royce",
            "aston martin", "bugatti", "mclaren", "maserati", "toyota",
            "honda", "suzuki", "hyundai", "kia", "nissan", "mitsubishi",
            "bmw", "mercedes", "mercedes-benz", "audi", "ford",
            "volkswagen", "mahindra", "tata", "jeep", "mg", "skoda",
            "volvo", "mazda", "acura", "cadillac", "gmc", "chevrolet",
            "tesla", "peugeot", "jaguar", "land rover", "mini",
        ]
        for pat in make_patterns:
            m = re.search(pat, text, re.IGNORECASE)
            if m:
                candidate = m.group(1) if m.lastindex == 1 else m.group(2)
                if candidate:
                    c_lower = candidate.strip().lower()
                    for mk in makes_list:
                        if mk in c_lower:
                            data.make = mk.title()
                            break
                    if data.make:
                        break
        if not data.make:
            for mk in makes_list:
                if mk in text_lower:
                    data.make = mk.title()
                    break

        # Year
        year_match = re.search(r"(?<!\d)(19[4-9]\d|20[0-2]\d)(?!\d)", text)
        if year_match:
            data.year = int(year_match.group(1))

        # Model: after make or after known keywords
        if data.make:
            make_esc = re.escape(data.make.lower())
            model_pats = [
                rf"(?:model)\s*(?:is|:)?\s*([A-Za-z0-9\s-]+)",
                rf"{make_esc}\s+([A-Za-z0-9]+(?:\s+[A-Za-z0-9]+)?)",  # "Ferrari SF90 Stradale"
            ]
            for pat in model_pats:
                mm = re.search(pat, text, re.IGNORECASE)
                if mm:
                    val = mm.group(1).strip()
                    # Strip trailing year if accidentally captured, e.g. "Corolla 2023"
                    val = re.sub(r"\s+(19[4-9]\d|20[0-2]\d)$", "", val)
                    if len(val) > 1 and not any(kw in val.lower() for kw in ["with", "and", "for", "under", "for"]):
                        data.model = val
                        break

        # Mileage: "X miles/mi/km" or "mileage: X" or "Xkm" (no space)
        mileage_pats = [
            r"(?:mileage|miles|mi|km|kilometers?|odometer)\s*(?:is|:)?\s*(\d[\d,]*)\s*(?:miles|mi|km)?",
            r"(?<!\d)(\d{4,6})\s*(?:miles|mi|km)\b(?!\s*per)",
            r"(?<!\d)(\d{4,6})km(?!\w)",
        ]
        for pat in mileage_pats:
            m = re.search(pat, text, re.IGNORECASE)
            if m:
                data.mileage = int(m.group(1).replace(",", ""))
                break

        # Price: $, USD, NPR, Rs followed by number, or number followed by k
        price_pat = r"(?:\$|USD|price|cost|asking|for)\s*(?::|is)?\s*(?:\$|USD)?\s*(\d[\d,]*\.?\d*)\s*(?:k|K|thousand|million)?"
        npr_price = parse_price(text)  # "32 lakh", "1.2 crore", "Rs 25,00,000"
        price_match = None if npr_price else re.search(price_pat, text, re.IGNORECASE)
        if npr_price:
            data.price = npr_price
        elif price_match:
            val = float(price_match.group(1).replace(",", ""))
            # Check for k/m suffix after the number
            tail = text[price_match.end(1):price_match.end(0)].lower()
            if "k" in tail or "thousand" in tail:
                val *= 1000
            elif "m" in tail or "million" in tail:
                val *= 1000000
            data.price = val

        # Color
        color_match = re.search(r"(?:color|colour)\s*(?:is|:)?\s*([A-Za-z]+)", text, re.IGNORECASE)
        if color_match:
            data.color = color_match.group(1).capitalize()

        # Transmission
        trans_match = re.search(r"(?:transmission)\s*(?:is|:)?\s*([A-Za-z]+)", text, re.IGNORECASE)
        if trans_match:
            data.transmission = trans_match.group(1).capitalize()

        # Fuel type
        fuel_keywords = {
            "petrol": ["petrol", "gasoline"],
            "diesel": ["diesel"],
            "electric": ["electric", "ev"],
            "hybrid": ["hybrid", "hybrid"],
            "cng": ["cng"],
        }
        for fuel, keywords in fuel_keywords.items():
            if any(kw in text_lower for kw in keywords):
                data.fuel_type = fuel
                break

        # Location
        cities = ["kathmandu", "pokhara", "lalitpur", "bhaktapur", "chitwan",
                   "bharatpur", "biratnagar", "dharan", "butwal", "nepalgunj",
                   "hetauda", "damak", "tulsipur", "janakpur"]
        for city in cities:
            if city in text_lower:
                data.location = city.capitalize()
                break
        if not data.location:
            loc_pat = r"(?:in|at|location|from)\s+([A-Za-z\s]+)"
            loc_match = re.search(loc_pat, text, re.IGNORECASE)
            if loc_match:
                loc = loc_match.group(1).strip()
                if len(loc) > 2 and len(loc) < 30:
                    data.location = loc.title()

        return data
