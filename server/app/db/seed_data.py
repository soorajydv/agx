import uuid
import os
from datetime import datetime, timezone, timedelta
import random
import asyncio

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from passlib.context import CryptContext

from app.db.models.user import User
from app.db.models.vehicle import Vehicle
from app.db.models.listing import Listing
from app.db.models.pricing import PricingHistory
from app.db.models.conversation import AIConversation

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

NEPAL_CITIES = [
    "Kathmandu", "Pokhara", "Lalitpur", "Bhaktapur", "Chitwan",
    "Bharatpur", "Biratnagar", "Butwal", "Nepalgunj", "Dharan",
    "Janakpur", "Hetauda", "Birtamod", "Damak", "Tulsipur",
]

VEHICLES = [
    # Toyota
    {"make": "Toyota", "model": "Fortuner", "years": list(range(2018, 2025)), "fuel_types": ["diesel"], "base_price": (7500000, 15000000), "base_mileage": (15000, 80000), "features": ["4WD", "Sunroof", "Leather Seats", "Push Start", "7 Seats", "Rear AC", "Climate Control", "Cruise Control"]},
    {"make": "Toyota", "model": "Land Cruiser Prado", "years": list(range(2019, 2025)), "fuel_types": ["diesel", "petrol"], "base_price": (14000000, 25000000), "base_mileage": (10000, 60000), "features": ["4WD", "Sunroof", "Leather Seats", "360 Camera", "Cooled Seats", "JBL Audio", "Multi-Terrain", "KDSS Suspension"]},
    {"make": "Toyota", "model": "Hilux", "years": list(range(2017, 2025)), "fuel_types": ["diesel"], "base_price": (5500000, 9500000), "base_mileage": (20000, 100000), "features": ["4WD", "Differential Lock", "Roller Bed", "Bluetooth", "Reverse Camera", "Roof Rails", "Fog Lights"]},
    {"make": "Toyota", "model": "Camry", "years": list(range(2018, 2025)), "fuel_types": ["petrol", "hybrid"], "base_price": (6500000, 12000000), "base_mileage": (15000, 70000), "features": ["Leather Seats", "Sunroof", "Wireless Charging", "JBL Audio", "Ventilated Seats", "Memory Seats", "Ambient Lighting", "Head-Up Display"]},
    {"make": "Toyota", "model": "Corolla Cross", "years": list(range(2021, 2025)), "fuel_types": ["petrol", "hybrid"], "base_price": (5000000, 8500000), "base_mileage": (5000, 40000), "features": ["Sunroof", "LED Lights", "Toyota Safety Sense", "Apple CarPlay", "Digital Cluster", "Wireless Charging"]},
    {"make": "Toyota", "model": "RAV4", "years": list(range(2019, 2025)), "fuel_types": ["petrol", "hybrid"], "base_price": (6500000, 11000000), "base_mileage": (10000, 55000), "features": ["4WD", "Sunroof", "Power Tailgate", "Apple CarPlay", "Blind Spot Monitor", "Lane Assist", "Adaptive Cruise"]},
    {"make": "Toyota", "model": "Yaris", "years": list(range(2018, 2024)), "fuel_types": ["petrol"], "base_price": (2500000, 4000000), "base_mileage": (20000, 70000), "features": ["Touch Screen", "Reverse Camera", "Bluetooth", "Keyless Entry", "Auto AC", "LED DRLs"]},

    # Honda
    {"make": "Honda", "model": "CR-V", "years": list(range(2018, 2025)), "fuel_types": ["petrol", "hybrid"], "base_price": (6000000, 11000000), "base_mileage": (12000, 65000), "features": ["Panoramic Roof", "Leather", "Power Tailgate", "Honda Sensing", "Lane Watch", "7 Seats", "Wireless Charging"]},
    {"make": "Honda", "model": "City", "years": list(range(2018, 2025)), "fuel_types": ["petrol"], "base_price": (2800000, 4500000), "base_mileage": (15000, 75000), "features": ["Sunroof", "Touch Screen", "Reverse Camera", "Paddle Shifters", "Auto AC", "Cruise Control", "Rear AC Vents"]},
    {"make": "Honda", "model": "HR-V", "years": list(range(2019, 2025)), "fuel_types": ["petrol"], "base_price": (4500000, 7000000), "base_mileage": (10000, 50000), "features": ["Sunroof", "Magic Seats", "Honda Sensing", "Apple CarPlay", "Lane Assist", "Auto AC"]},
    {"make": "Honda", "model": "Accord", "years": list(range(2019, 2024)), "fuel_types": ["petrol", "hybrid"], "base_price": (7000000, 12000000), "base_mileage": (8000, 45000), "features": ["Leather", "Sunroof", "Wireless Charging", "Honda Sensing", "Memory Seats", "Head-Up Display", "Ventilated Seats"]},
    {"make": "Honda", "model": "Civic", "years": list(range(2018, 2024)), "fuel_types": ["petrol"], "base_price": (3500000, 5500000), "base_mileage": (15000, 70000), "features": ["Sunroof", "Digital Cluster", "Apple CarPlay", "Honda Sensing", "Dual Auto AC", "Paddle Shifters"]},

    # Suzuki
    {"make": "Suzuki", "model": "Swift", "years": list(range(2018, 2025)), "fuel_types": ["petrol"], "base_price": (1800000, 3200000), "base_mileage": (10000, 60000), "features": ["Touch Screen", "Reverse Camera", "Keyless Entry", "Auto AC", "Power Windows", "LED DRLs"]},
    {"make": "Suzuki", "model": "Vitara Brezza", "years": list(range(2019, 2025)), "fuel_types": ["petrol", "diesel"], "base_price": (2500000, 4000000), "base_mileage": (8000, 50000), "features": ["Sunroof", "Touch Screen", "Reverse Camera", "Push Start", "Cruise Control", "Auto AC"]},
    {"make": "Suzuki", "model": "Ertiga", "years": list(range(2018, 2025)), "fuel_types": ["petrol"], "base_price": (2200000, 3500000), "base_mileage": (15000, 70000), "features": ["7 Seats", "Touch Screen", "Rear AC", "Power Windows", "Keyless Entry", "Roof Rails"]},
    {"make": "Suzuki", "model": "Jimny", "years": list(range(2020, 2025)), "fuel_types": ["petrol"], "base_price": (3500000, 5500000), "base_mileage": (5000, 35000), "features": ["4WD", "Low Ratio", "Sunroof", "LED Lights", "Touch Screen", "Alloy Wheels"]},
    {"make": "Suzuki", "model": "Baleno", "years": list(range(2018, 2024)), "fuel_types": ["petrol"], "base_price": (2000000, 3200000), "base_mileage": (12000, 60000), "features": ["Touch Screen", "Reverse Camera", "Keyless Entry", "Auto AC", "LED DRLs", "Projector Lights"]},

    # Hyundai
    {"make": "Hyundai", "model": "Creta", "years": list(range(2018, 2025)), "fuel_types": ["petrol", "diesel"], "base_price": (3000000, 5500000), "base_mileage": (10000, 65000), "features": ["Sunroof", "Touch Screen", "Push Start", "Ventilated Seats", "BlueLink", "LED Lights", "Cruise Control"]},
    {"make": "Hyundai", "model": "Tucson", "years": list(range(2019, 2025)), "fuel_types": ["petrol", "diesel"], "base_price": (4500000, 7500000), "base_mileage": (10000, 55000), "features": ["Panoramic Roof", "Leather", "Ventilated Seats", "Wireless Charging", "Blind Spot", "360 Camera", "Smart Tailgate"]},
    {"make": "Hyundai", "model": "Santa Fe", "years": list(range(2020, 2025)), "fuel_types": ["diesel"], "base_price": (8000000, 12000000), "base_mileage": (8000, 40000), "features": ["7 Seats", "Panoramic Roof", "Leather", "360 Camera", "Heated Seats", "Wireless Charging", "Blind Spot Monitor"]},
    {"make": "Hyundai", "model": "Venue", "years": list(range(2019, 2025)), "fuel_types": ["petrol", "diesel"], "base_price": (2200000, 3800000), "base_mileage": (8000, 50000), "features": ["Sunroof", "Touch Screen", "Push Start", "Apple CarPlay", "Auto AC", "LED DRLs"]},
    {"make": "Hyundai", "model": "i20", "years": list(range(2018, 2024)), "fuel_types": ["petrol"], "base_price": (1800000, 3000000), "base_mileage": (10000, 60000), "features": ["Sunroof", "Touch Screen", "Reverse Camera", "Auto AC", "Wireless Charging", "LED Lights"]},

    # Kia
    {"make": "Kia", "model": "Seltos", "years": list(range(2019, 2025)), "fuel_types": ["petrol", "diesel"], "base_price": (2800000, 5000000), "base_mileage": (8000, 55000), "features": ["Sunroof", "Touch Screen", "Push Start", "Ventilated Seats", "UVO Connect", "LED Lights", "Sound Mood Lighting"]},
    {"make": "Kia", "model": "Sportage", "years": list(range(2020, 2025)), "fuel_types": ["petrol", "diesel"], "base_price": (5000000, 8500000), "base_mileage": (8000, 45000), "features": ["Panoramic Roof", "Leather", "360 Camera", "Heated Seats", "Wireless Charging", "Blind Spot", "Smart Tailgate"]},
    {"make": "Kia", "model": "Sonet", "years": list(range(2020, 2025)), "fuel_types": ["petrol", "diesel"], "base_price": (2000000, 3500000), "base_mileage": (5000, 40000), "features": ["Sunroof", "Touch Screen", "Push Start", "Auto AC", "LED DRLs", "Tilt Steering"]},
    {"make": "Kia", "model": "Carnival", "years": list(range(2020, 2025)), "fuel_types": ["diesel"], "base_price": (7000000, 12000000), "base_mileage": (10000, 50000), "features": ["7 Seats", "Sunroof", "Leather", "Power Sliding Doors", "Rear Entertainment", "Wireless Charging", "Dual AC"]},

    # Tata
    {"make": "Tata", "model": "Nexon", "years": list(range(2018, 2025)), "fuel_types": ["petrol", "diesel", "electric"], "base_price": (1800000, 3500000), "base_mileage": (5000, 55000), "features": ["Sunroof", "Touch Screen", "Push Start", "Auto AC", "LED DRLs", "Rain Sensing Wipers", "iRA Connected"]},
    {"make": "Tata", "model": "Harrier", "years": list(range(2019, 2025)), "fuel_types": ["diesel"], "base_price": (3500000, 5500000), "base_mileage": (8000, 50000), "features": ["Sunroof", "Touch Screen", "Leather", "Push Start", "Ambient Lighting", "Auto AC", "Cruise Control"]},
    {"make": "Tata", "model": "Safari", "years": list(range(2020, 2025)), "fuel_types": ["diesel"], "base_price": (4000000, 6500000), "base_mileage": (5000, 40000), "features": ["6 Seats", "Panoramic Roof", "Touch Screen", "Leather", "Captain Seats", "Auto AC", "Cruise Control", "iRA Connected"]},
    {"make": "Tata", "model": "Tiago", "years": list(range(2018, 2024)), "fuel_types": ["petrol", "electric"], "base_price": (800000, 1500000), "base_mileage": (10000, 60000), "features": ["Touch Screen", "Bluetooth", "Auto AC", "Power Windows", "Dual Airbags", "ABS"]},
    {"make": "Tata", "model": "Punch", "years": list(range(2021, 2025)), "fuel_types": ["petrol"], "base_price": (1200000, 2000000), "base_mileage": (3000, 30000), "features": ["Touch Screen", "Auto AC", "Push Start", "LED DRLs", "Hill Assist", "Reverse Camera"]},

    # Mahindra
    {"make": "Mahindra", "model": "Scorpio", "years": list(range(2018, 2025)), "fuel_types": ["diesel"], "base_price": (3500000, 6000000), "base_mileage": (15000, 80000), "features": ["Sunroof", "Touch Screen", "Push Start", "7 Seats", "Auto AC", "Cruise Control", "LED Lights"]},
    {"make": "Mahindra", "model": "XUV700", "years": list(range(2021, 2025)), "fuel_types": ["petrol", "diesel"], "base_price": (3500000, 6500000), "base_mileage": (3000, 35000), "features": ["Panoramic Roof", "Touch Screen", "Adrenox Connected", "Auto AC", "Blind Spot", "360 Camera", "AEBS"]},
    {"make": "Mahindra", "model": "Thar", "years": list(range(2020, 2025)), "fuel_types": ["petrol", "diesel"], "base_price": (2800000, 4500000), "base_mileage": (5000, 40000), "features": ["4WD", "Soft Top", "Touch Screen", "Auto AC", "LED Lights", "Cruise Control"]},
    {"make": "Mahindra", "model": "Bolero", "years": list(range(2018, 2024)), "fuel_types": ["diesel"], "base_price": (1800000, 2800000), "base_mileage": (20000, 100000), "features": ["7 Seats", "Power Steering", "AC", "Central Locking", "Power Windows", "Roof Carrier"]},

    # Ford
    {"make": "Ford", "model": "Everest", "years": list(range(2018, 2024)), "fuel_types": ["diesel"], "base_price": (7000000, 12000000), "base_mileage": (15000, 70000), "features": ["4WD", "Sunroof", "Leather", "7 Seats", "Push Start", "Terrain Management", "Rear AC", "Tow Bar"]},
    {"make": "Ford", "model": "Endeavour", "years": list(range(2018, 2021)), "fuel_types": ["diesel"], "base_price": (6000000, 10000000), "base_mileage": (20000, 80000), "features": ["4WD", "Sunroof", "Leather", "7 Seats", "Push Start", "Terrain Management", "Parking Camera"]},
    {"make": "Ford", "model": "Ranger", "years": list(range(2019, 2024)), "fuel_types": ["diesel"], "base_price": (5500000, 9000000), "base_mileage": (15000, 70000), "features": ["4WD", "Differential Lock", "Touch Screen", "Bluetooth", "Reverse Camera", "Roof Rails"]},

    # BMW
    {"make": "BMW", "model": "X1", "years": list(range(2019, 2025)), "fuel_types": ["petrol", "diesel"], "base_price": (7000000, 11000000), "base_mileage": (8000, 50000), "features": ["Panoramic Roof", "Leather", "iDrive", "Digital Cluster", "Adaptive LED", "Park Assist", "Harmon Kardon"]},
    {"make": "BMW", "model": "X3", "years": list(range(2019, 2025)), "fuel_types": ["petrol", "diesel"], "base_price": (10000000, 16000000), "base_mileage": (5000, 45000), "features": ["Panoramic Roof", "Leather", "iDrive", "Digital Cluster", "360 Camera", "Head-Up Display", "Vernasca Leather"]},
    {"make": "BMW", "model": "X5", "years": list(range(2020, 2025)), "fuel_types": ["diesel", "petrol"], "base_price": (15000000, 25000000), "base_mileage": (5000, 35000), "features": ["Panoramic Roof", "Merino Leather", "iDrive", "Laser Lights", "Bowers Wilkins", "Air Suspension", "Rear Entertainment"]},

    # Mercedes
    {"make": "Mercedes-Benz", "model": "GLA 200", "years": list(range(2019, 2025)), "fuel_types": ["petrol", "diesel"], "base_price": (7000000, 11000000), "base_mileage": (8000, 45000), "features": ["Panoramic Roof", "Artico Leather", "MBUX", "Digital Cluster", "LED Lights", "Parking Sensors"]},
    {"make": "Mercedes-Benz", "model": "GLC 300", "years": list(range(2019, 2025)), "fuel_types": ["petrol", "diesel"], "base_price": (11000000, 18000000), "base_mileage": (5000, 40000), "features": ["Panoramic Roof", "Leather", "MBUX", "Burmester Audio", "360 Camera", "Air Suspension", "Digital Light"]},
    {"make": "Mercedes-Benz", "model": "GLE 400", "years": list(range(2020, 2025)), "fuel_types": ["diesel"], "base_price": (16000000, 28000000), "base_mileage": (5000, 30000), "features": ["Panoramic Roof", "Nappa Leather", "MBUX", "Burmester 3D", "E-Active Body", "Rear Entertainment", "MBUX Interior Assist"]},
    {"make": "Mercedes-Benz", "model": "E 200", "years": list(range(2019, 2024)), "fuel_types": ["petrol", "diesel"], "base_price": (10000000, 16000000), "base_mileage": (8000, 45000), "features": ["Sunroof", "Leather", "MBUX", "Digital Cluster", "Burmester Audio", "Ambient Lighting"]},

    # Audi
    {"make": "Audi", "model": "Q3", "years": list(range(2019, 2025)), "fuel_types": ["petrol", "diesel"], "base_price": (6000000, 10000000), "base_mileage": (8000, 50000), "features": ["Panoramic Roof", "Leather", "Virtual Cockpit", "Bang & Olufsen", "LED Matrix", "Adaptive Cruise"]},
    {"make": "Audi", "model": "Q5", "years": list(range(2019, 2025)), "fuel_types": ["petrol", "diesel"], "base_price": (10000000, 16000000), "base_mileage": (5000, 40000), "features": ["Panoramic Roof", "Valcona Leather", "Virtual Cockpit", "Bang & Olufsen", "Matrix LED", "Air Suspension"]},
    {"make": "Audi", "model": "Q7", "years": list(range(2020, 2025)), "fuel_types": ["diesel", "petrol"], "base_price": (14000000, 22000000), "base_mileage": (5000, 35000), "features": ["Panoramic Roof", "Leather", "Virtual Cockpit", "Bang & Olufsen", "7 Seats", "Air Suspension", "HD Matrix LED"]},

    # Nissan
    {"make": "Nissan", "model": "X-Trail", "years": list(range(2018, 2024)), "fuel_types": ["petrol", "diesel"], "base_price": (4500000, 7500000), "base_mileage": (15000, 65000), "features": ["Sunroof", "Touch Screen", "Leather", "7 Seats", "Push Start", "360 Camera", "Auto AC"]},
    {"make": "Nissan", "model": "Kicks", "years": list(range(2019, 2024)), "fuel_types": ["petrol", "diesel"], "base_price": (2800000, 4500000), "base_mileage": (8000, 50000), "features": ["Sunroof", "Touch Screen", "Push Start", "Auto AC", "LED DRLs", "Cruise Control"]},
    {"make": "Nissan", "model": "Patrol", "years": list(range(2019, 2024)), "fuel_types": ["petrol"], "base_price": (18000000, 30000000), "base_mileage": (8000, 40000), "features": ["4WD", "Sunroof", "Leather", "Rear Entertainment", "Cooled Seats", "Hydraulic Suspension", "360 Camera"]},

    # Electric vehicles
    {"make": "Hyundai", "model": "Kona Electric", "years": list(range(2020, 2025)), "fuel_types": ["electric"], "base_price": (4000000, 5500000), "base_mileage": (5000, 35000), "features": ["Sunroof", "Touch Screen", "Push Start", "Wireless Charging", "Battery: 39.2 kWh", "Range: 452 km", "Fast Charging"]},
    {"make": "MG", "model": "ZS EV", "years": list(range(2021, 2025)), "fuel_types": ["electric"], "base_price": (3500000, 5000000), "base_mileage": (3000, 30000), "features": ["Sunroof", "Touch Screen", "Push Start", "Connected Car", "Battery: 44.5 kWh", "Range: 461 km", "V2L"]},
    {"make": "MG", "model": "4 EV", "years": list(range(2022, 2025)), "fuel_types": ["electric"], "base_price": (4000000, 6000000), "base_mileage": (2000, 25000), "features": ["Panoramic Roof", "Touch Screen", "Push Start", "Connected Car", "Battery: 64 kWh", "Range: 520 km", "V2L", "Fast Charge"]},
    {"make": "BYD", "model": "Atto 3", "years": list(range(2022, 2025)), "fuel_types": ["electric"], "base_price": (4500000, 6000000), "base_mileage": (2000, 25000), "features": ["Panoramic Roof", "Touch Screen", "Push Start", "Rotatable Display", "Battery: 60.5 kWh", "Range: 480 km", "V2L"]},
    {"make": "BYD", "model": "Seal", "years": list(range(2023, 2025)), "fuel_types": ["electric"], "base_price": (7000000, 9500000), "base_mileage": (1000, 15000), "features": ["Panoramic Roof", "Leather", "Touch Screen", "Head-Up Display", "Battery: 82.5 kWh", "Range: 570 km", "Fast Charging"]},
    {"make": "Tata", "model": "Nexon EV", "years": list(range(2021, 2025)), "fuel_types": ["electric"], "base_price": (2500000, 3800000), "base_mileage": (3000, 30000), "features": ["Sunroof", "Touch Screen", "Push Start", "Connected Car", "Battery: 40.5 kWh", "Range: 465 km", "Fast Charging"]},

    # Additional popular models
    {"make": "Volkswagen", "model": "Taigun", "years": list(range(2021, 2025)), "fuel_types": ["petrol"], "base_price": (2800000, 4500000), "base_mileage": (3000, 30000), "features": ["Sunroof", "Touch Screen", "Push Start", "Auto AC", "LED Lights", "Cruise Control", "Wireless Charging"]},
    {"make": "Volkswagen", "model": "Tiguan", "years": list(range(2019, 2024)), "fuel_types": ["petrol", "diesel"], "base_price": (5000000, 8000000), "base_mileage": (10000, 50000), "features": ["Sunroof", "Leather", "Touch Screen", "Push Start", "Digital Cluster", "Auto AC", "Panoramic Roof"]},
    {"make": "Skoda", "model": "Kushaq", "years": list(range(2021, 2025)), "fuel_types": ["petrol"], "base_price": (2500000, 4000000), "base_mileage": (3000, 30000), "features": ["Sunroof", "Touch Screen", "Push Start", "Auto AC", "LED Lights", "Cruise Control"]},
    {"make": "Skoda", "model": "Kodiaq", "years": list(range(2020, 2024)), "fuel_types": ["diesel", "petrol"], "base_price": (5500000, 8500000), "base_mileage": (8000, 45000), "features": ["Sunroof", "Leather", "7 Seats", "Touch Screen", "Push Start", "Auto AC", "360 Camera"]},
    {"make": "Jeep", "model": "Compass", "years": list(range(2018, 2024)), "fuel_types": ["petrol", "diesel"], "base_price": (3500000, 6000000), "base_mileage": (15000, 65000), "features": ["Sunroof", "Touch Screen", "Leather", "Push Start", "Auto AC", "Cruise Control", "LED Lights"]},
    {"make": "Jeep", "model": "Wrangler", "years": list(range(2020, 2024)), "fuel_types": ["petrol", "diesel"], "base_price": (9000000, 15000000), "base_mileage": (5000, 35000), "features": ["4WD", "Soft Top", "Touch Screen", "Push Start", "Auto AC", "LED Lights", "Tow Package"]},
    {"make": "Mitsubishi", "model": "Pajero Sport", "years": list(range(2018, 2024)), "fuel_types": ["diesel"], "base_price": (6000000, 10000000), "base_mileage": (20000, 80000), "features": ["4WD", "Sunroof", "Leather", "7 Seats", "Push Start", "Rear AC", "Super Select 4WD"]},
    {"make": "Mitsubishi", "model": "Outlander", "years": list(range(2019, 2024)), "fuel_types": ["petrol"], "base_price": (4500000, 7000000), "base_mileage": (10000, 50000), "features": ["Sunroof", "Touch Screen", "Leather", "7 Seats", "Push Start", "Auto AC", "LED Lights"]},
]

LISTING_TITLES = [
    "Well Maintained {} {} {} for Sale in {}",
    "{} {} {} - Excellent Condition in {}",
    "Low Mileage {} {} {} Available in {}",
    "First Owner {} {} {} for Sale in {}",
    "Ready to Drive {} {} {} in {}",
    "Clean {} {} {} - Single Owner in {}",
    "Premium {} {} {} for Sale in {}",
    "Imported {} {} {} in Mint Condition - {}",
]

LISTING_DESCRIPTIONS = [
    "This {} {} has been meticulously maintained and is in excellent condition. Regular service history available. Perfect for family use with ample space and comfort features. Reasonable price for quick sale.",
    "Up for sale is my well-kept {} {}. The vehicle runs smoothly and has never been involved in any accident. All service records are available. Ideal for both city driving and long trips.",
    "Selling my {} {} due to upgrade. Vehicle is in top condition with complete service history at authorized dealership. No mechanical issues whatsoever. Test drive available in {}.",
    "Excellent opportunity to own this {} {}. One owner vehicle with comprehensive service records. Maintained with genuine spare parts. Ready for immediate delivery. Price is negotiable.",
    "{} {} in showroom condition. Driven carefully and serviced on time. Features include all original accessories. Best for someone looking for a reliable vehicle at a great price.",
]


def random_price(base_min: int, base_max: int) -> float:
    factor = random.uniform(0.85, 1.15)
    price = random.randint(base_min, base_max) * factor
    return round(price / 10000) * 10000


def random_mileage(base_min: int, base_max: int, year: int) -> int:
    age = 2025 - year
    avg_yearly = random.randint(base_min // max(age, 1), base_max // max(age, 1))
    mileage = avg_yearly * age
    return max(500, min(mileage, 150000))


def generate_vehicles(count: int = 200) -> list[dict]:
    vehicles = []
    for _ in range(count):
        spec = random.choice(VEHICLES)
        year = random.choice(spec["years"])
        fuel = random.choice(spec["fuel_types"])
        location = random.choice(NEPAL_CITIES)
        min_p, max_p = spec["base_price"]
        price = random_price(min_p, max_p)
        mileage = random_mileage(spec["base_mileage"][0], spec["base_mileage"][1], year)
        features_sample = random.sample(spec["features"], k=min(random.randint(4, len(spec["features"])), len(spec["features"])))

        desc = random.choice(LISTING_DESCRIPTIONS).format(spec["make"], spec["model"], location)

        vehicles.append({
            "make": spec["make"],
            "model": spec["model"],
            "year": year,
            "fuel_type": fuel,
            "mileage": mileage,
            "price": price,
            "currency": "NPR",
            "location": location,
            "description": desc,
            "features": {f: True for f in features_sample},
            "images": [],
            "status": "available",
        })
    return vehicles


TEST_USERS = [
    {
        "email": "admin@agx.com",
        "password": "admin123",
        "full_name": "Admin User",
        "role": "admin",
        "is_active": True,
    },
    {
        "email": "buyer@agx.com",
        "password": "buyer123",
        "full_name": "Ram Sharma",
        "role": "user",
        "is_active": True,
    },
    {
        "email": "seller@agx.com",
        "password": "seller123",
        "full_name": "Sita Poudel",
        "role": "user",
        "is_active": True,
    },
    {
        "email": "test@agx.com",
        "password": "test1234",
        "full_name": "Test User",
        "role": "user",
        "is_active": True,
    },
]


async def seed_database(db: AsyncSession, vehicle_count: int = 200):
    from sqlalchemy import text

    result = await db.execute(text("SELECT COUNT(*) FROM users"))
    existing_users = result.scalar() or 0
    if existing_users > 1:
        return {"status": "already_seeded", "users": existing_users}

    created_users = []
    for u in TEST_USERS:
        user = User(
            id=uuid.uuid4(),
            email=u["email"],
            hashed_password=pwd_context.hash(u["password"]),
            full_name=u["full_name"],
            role=u["role"],
            is_active=u["is_active"],
        )
        db.add(user)
        created_users.append(user)
    await db.flush()

    vehicles = generate_vehicles(vehicle_count)
    created_vehicles = []
    for v_data in vehicles:
        v = Vehicle(
            id=uuid.uuid4(),
            make=v_data["make"],
            model=v_data["model"],
            year=v_data["year"],
            fuel_type=v_data["fuel_type"],
            mileage=v_data["mileage"],
            price=v_data["price"],
            currency=v_data["currency"],
            location=v_data["location"],
            description=v_data["description"],
            features=v_data["features"],
            images=v_data["images"],
            status=v_data["status"],
        )
        db.add(v)
        created_vehicles.append(v)
    await db.flush()

    listings = []
    seller_user = created_users[2]
    for v in created_vehicles[:30]:
        title = random.choice(LISTING_TITLES).format(v.make, v.model, v.year, v.location)
        listing = Listing(
            id=uuid.uuid4(),
            user_id=seller_user.id,
            vehicle_id=v.id,
            title=title,
            description=v.description,
            status=random.choice(["active", "active", "active", "draft", "sold"]),
            quality_score=round(random.uniform(60, 98), 1),
            seo_score=round(random.uniform(55, 95), 1),
            price_suggestion=v.price,
        )
        db.add(listing)
        listings.append(listing)

    for v in created_vehicles[:50]:
        ph = PricingHistory(
            id=uuid.uuid4(),
            vehicle_id=v.id,
            price=v.price,
            currency="NPR",
            source="seller_input",
        )
        db.add(ph)

        if random.random() > 0.5:
            ph2 = PricingHistory(
                id=uuid.uuid4(),
                vehicle_id=v.id,
                price=v.price * random.uniform(0.9, 1.1),
                currency="NPR",
                source="market_estimate",
            )
            db.add(ph2)

    sample_conv = AIConversation(
        id=uuid.uuid4(),
        user_id=created_users[1].id,
        session_id="sample-buy-session",
        agent_type="buy",
        messages=[
            {"role": "user", "content": "I'm looking for a SUV under 50 lakhs in Kathmandu"},
            {"role": "assistant", "content": "I can help you find a great SUV! Let me look at what's available under NRs. 50,00,000 in Kathmandu. Do you have any preference for fuel type - petrol, diesel, or perhaps an EV?"},
            {"role": "user", "content": "Diesel would be good"},
            {"role": "assistant", "content": "Excellent choice! I've found several diesel SUVs in Kathmandu within your budget. The top picks include Hyundai Creta, Kia Seltos, and Tata Harrier. Would you like to see details on any specific model?"},
        ],
        metadata={"source": "sample_data"},
    )
    db.add(sample_conv)

    await db.commit()

    return {
        "status": "seeded",
        "users": len(created_users),
        "vehicles": len(created_vehicles),
        "listings": len(listings),
        "conversations": 1,
        "test_credentials": {u.email: u.full_name for u in created_users},
    }


def parse_csv_price(value: str) -> float:
    value = value.strip().replace("$", "").replace(",", "")
    if "-" in value:
        parts = value.split("-")
        value = parts[0].strip()
    try:
        return float(value)
    except ValueError:
        return 50000.0


def parse_csv_hp(value: str) -> str:
    value = value.strip()
    if "-" in value:
        parts = value.split("-")
        return parts[1].strip().replace("hp", "").strip() + " hp"
    return value


def normalize_fuel_type(value: str) -> str:
    fuel = value.strip().lower()
    mapping = {
        "petrol": "petrol",
        "diesel": "diesel",
        "electric": "electric",
        "hybrid": "hybrid",
        "plug in hyrbrid": "plug-in hybrid",
        "plug-in hybrid": "plug-in hybrid",
        "hybrid (petrol)": "hybrid",
        "hybrid (gas + electric)": "hybrid",
        "hybrid / plug-in": "plug-in hybrid",
        "diesel hybrid": "diesel hybrid",
        "diesel/petrol": "petrol/diesel",
        "petrol, diesel": "petrol/diesel",
        "petrol, hybrid": "petrol/hybrid",
        "petrol/diesel": "petrol/diesel",
        "petrol/ev": "petrol/electric",
        "petrol/hybrid": "petrol/hybrid",
        "petrol/awd": "petrol",
        "gas / hybrid": "hybrid",
        "hybrid/petrol": "petrol/hybrid",
        "hybrid/electric": "hybrid",
        "cng/petrol": "cng/petrol",
        "hydrogen": "hydrogen",
    }
    return mapping.get(fuel, fuel)


CSV_PATH = os.path.join(os.path.dirname(__file__), "..", "..", "data", "cars_dataset_2025.csv")


def generate_vehicles_from_csv() -> list[dict]:
    import csv

    vehicles = []
    with open(CSV_PATH, "r", encoding="latin-1") as f:
        reader = csv.DictReader(f)
        for row in reader:
            make = row.get("Company Names", "").strip().title()
            model = row.get("Cars Names", "").strip()
            engine = row.get("Engines", "").strip()
            cc = row.get("CC/Battery Capacity", "").strip()
            hp = parse_csv_hp(row.get("HorsePower", ""))
            top_speed = row.get("Total Speed", "").strip()
            performance = row.get("Performance(0 - 100 )KM/H", "").strip()
            price_str = row.get("Cars Prices", "$0")
            fuel_raw = row.get("Fuel Types", "petrol").strip()
            seats = row.get("Seats", "").strip()
            torque = row.get("Torque", "").strip()

            fuel = normalize_fuel_type(fuel_raw)
            price = parse_csv_price(price_str)
            year = random.randint(2020, 2025)

            mileage_val = random.randint(5000, 80000)
            location = random.choice(NEPAL_CITIES) if random.random() > 0.5 else "International"

            features = {}
            if engine:
                features["Engine"] = engine
            if cc:
                features["Displacement"] = cc
            if hp:
                features["Horsepower"] = hp
            if top_speed:
                features["Top Speed"] = top_speed
            if performance:
                features["0-100 km/h"] = performance
            if seats:
                features["Seats"] = seats
            if torque:
                features["Torque"] = torque

            desc = f"{make} {model} - {hp}, {engine}, {fuel}. Top speed: {top_speed}, 0-100 km/h: {performance}. Price: ${price:,.0f}"

            vehicles.append({
                "make": make,
                "model": model,
                "year": year,
                "fuel_type": fuel,
                "mileage": mileage_val,
                "price": price,
                "currency": "USD",
                "location": location,
                "description": desc,
                "features": features,
                "images": [],
                "status": "available",
            })
    return vehicles


async def seed_database_from_csv(db: AsyncSession):
    from sqlalchemy import text

    existing = await db.execute(text("SELECT COUNT(*) FROM users"))
    existing_user_count = existing.scalar() or 0

    if existing_user_count > 1:
        result = await db.execute(select(User).limit(4))
        created_users = list(result.scalars().all())
    else:
        created_users = []
        for u in TEST_USERS:
            user = User(
                id=uuid.uuid4(),
                email=u["email"],
                hashed_password=pwd_context.hash(u["password"]),
                full_name=u["full_name"],
                role=u["role"],
                is_active=u["is_active"],
            )
            db.add(user)
            created_users.append(user)
        await db.flush()

    vehicles = generate_vehicles_from_csv()
    created_vehicles = []
    for v_data in vehicles:
        v = Vehicle(
            id=uuid.uuid4(),
            make=v_data["make"],
            model=v_data["model"],
            year=v_data["year"],
            fuel_type=v_data["fuel_type"],
            mileage=v_data["mileage"],
            price=v_data["price"],
            currency=v_data["currency"],
            location=v_data["location"],
            description=v_data["description"],
            features=v_data["features"],
            images=v_data["images"],
            status=v_data["status"],
        )
        db.add(v)
        created_vehicles.append(v)
    await db.flush()

    seller_user = created_users[2] if len(created_users) > 2 else created_users[-1]
    listings = []
    for v in created_vehicles[:30]:
        title = random.choice(LISTING_TITLES).format(v.make, v.model, v.year, v.location)
        listing = Listing(
            id=uuid.uuid4(),
            user_id=seller_user.id,
            vehicle_id=v.id,
            title=title,
            description=v.description,
            status=random.choice(["active", "active", "active", "draft", "sold"]),
            quality_score=round(random.uniform(60, 98), 1),
            seo_score=round(random.uniform(55, 95), 1),
            price_suggestion=v.price,
        )
        db.add(listing)
        listings.append(listing)

    for v in created_vehicles[:50]:
        ph = PricingHistory(
            id=uuid.uuid4(),
            vehicle_id=v.id,
            price=v.price,
            currency="USD",
            source="seller_input",
        )
        db.add(ph)

        if random.random() > 0.5:
            ph2 = PricingHistory(
                id=uuid.uuid4(),
                vehicle_id=v.id,
                price=v.price * random.uniform(0.9, 1.1),
                currency="USD",
                source="market_estimate",
            )
            db.add(ph2)

    buyer_user = created_users[1] if len(created_users) > 1 else created_users[0]
    sample_conv = AIConversation(
        id=uuid.uuid4(),
        user_id=buyer_user.id,
        session_id="sample-buy-session",
        agent_type="buy",
        messages=[
            {"role": "user", "content": "I'm looking for a sports car under $100k"},
            {"role": "assistant", "content": "I can help you find a great sports car! Let me look at what's available under $100,000. Do you have any preference for make or fuel type?"},
            {"role": "user", "content": "Preferably a European petrol"},
            {"role": "assistant", "content": "Excellent choice! I've found several European petrol sports cars within your budget. Top picks include the Porsche 718 Cayman, BMW M240i, and Audi TT RS. Would you like to see details on any specific model?"},
        ],
        metadata={"source": "csv_sample_data"},
    )
    db.add(sample_conv)

    await db.commit()

    return {
        "status": "seeded",
        "users": len(created_users),
        "vehicles": len(created_vehicles),
        "listings": len(listings),
        "conversations": 1,
        "test_credentials": {u.email: u.full_name for u in created_users},
    }
