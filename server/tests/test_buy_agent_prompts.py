"""
Comprehensive test prompts for the Buy Agent.

Run:  pytest tests/test_buy_agent_prompts.py -v
Or:   docker compose exec server pytest tests/test_buy_agent_prompts.py -v

Each test sends a prompt to /api/v1/agents/buy and asserts:
- Status 200
- Non-empty reply
- Suggestions (if applicable)
"""

import pytest
from httpx import AsyncClient, ASGITransport
from app.main import app

BASE_URL = "http://test"


@pytest.fixture
def client():
    transport = ASGITransport(app=app)
    return AsyncClient(transport=transport, base_url=BASE_URL)


TESTS = [
    # === BUDGET QUERIES ===
    ("budget_max_exact", "I want a car under $15,000"),
    ("budget_min_exact", "Show me cars above $20,000"),
    ("budget_range", "Looking for a vehicle between $8,000 and $15,000"),
    ("budget_npr_range", "SUV around 25 lakh to 50 lakh"),
    ("budget_high_end", "Premium cars over $50,000"),
    ("budget_low_end", "Cheapest cars available under $5,000"),

    # === FUEL TYPE QUERIES ===
    ("fuel_electric", "Looking for an electric car"),
    ("fuel_diesel", "Diesel cars for daily commute"),
    ("fuel_petrol", "Show me petrol cars"),
    ("fuel_hybrid", "Hybrid or electric vehicles under $30,000"),

    # === MAKE/MODEL QUERIES ===
    ("make_specific", "Show me Toyota cars"),
    ("make_unavailable", "I want a Lamborghini"),
    ("make_alternative", "Not Nissan, show me Honda instead"),
    ("make_multiple", "Do you have Honda or Toyota SUVs?"),
    ("model_specific", "Looking for a Fortuner"),
    ("make_switch", "Change to Suzuki"),

    # === BODY TYPE QUERIES ===
    ("body_suv", "I need an SUV for my family"),
    ("body_sedan", "Show me sedans"),
    ("body_hatchback", "Looking for a hatchback"),
    ("body_pickup", "Pickup trucks available?"),
    ("body_van", "Minivan or MPV for family"),

    # === TRANSMISSION QUERIES ===
    ("transmission_auto", "Automatic cars only"),
    ("transmission_manual", "Manual transmission SUV"),
    ("transmission_auto_suv", "Automatic SUV under 15 lakh"),

    # === LOCATION QUERIES ===
    ("location_specific", "Cars available in Kathmandu"),
    ("location_outside", "Vehicles in Pokhara"),
    ("location_local", "What's available near me in Lalitpur"),

    # === MULTI-PREFERENCE QUERIES ===
    ("multi_all", "Looking for a diesel SUV with automatic transmission in Kathmandu under 40 lakh"),
    ("multi_make_fuel", "Toyota hybrid cars under $25,000"),
    ("multi_body_budget", "Hatchback under 10 lakh with low mileage"),
    ("multi_year_budget", "Cars newer than 2020 under $18,000"),
    ("family_suv_diesel", "Need a family SUV, diesel, budget around 30-50 lakh"),

    # === INVENTORY/GENERAL QUERIES ===
    ("inventory_general", "What vehicles do you have?"),
    ("inventory_makes", "What brands are available?"),
    ("inventory_count", "How many cars are in your inventory"),
    ("inventory_greet", "Hi, I'm looking to buy a car"),

    # === COLOR QUERIES (should say not available) ===
    ("color_red", "I want a red car"),
    ("color_black", "Do you have black SUVs?"),
    ("color_blue", "Looking for a blue sedan"),

    # === USAGE/NEED QUERIES ===
    ("usage_offroad", "Need a vehicle for off-roading"),
    ("usage_commute", "Best car for daily city commute"),
    ("usage_family", "Family car with good mileage"),
    ("usage_commercial", "Commercial vehicle for business"),

    # === VAGUE/CLARIFICATION QUERIES ===
    ("vague_help", "I need help finding a car"),
    ("vague_suggest", "What do you recommend?"),
    ("vague_best", "Best cars in your inventory"),

    # === EDGE CASES ===
    ("empty_message", ""),
    ("single_word", "SUV"),
    ("symbols_only", "??? car ???"),
    ("very_long", "I'm looking for a white SUV with leather seats, sunroof, 4-wheel drive, under 50,000 km, budget around 20-30 lakhs, automatic transmission, diesel engine, 7-seater, good for family trips and daily commute in Kathmandu, preferred brands Toyota or Honda, year 2020 or newer"),

    # === MILEAGE QUERIES ===
    ("mileage_low", "Cars with under 20,000 km"),
    ("mileage_high", "High mileage but cheap cars"),

    # === YEAR QUERIES ===
    ("year_new", "Latest model cars 2023 or newer"),
    ("year_range", "Cars between 2018 and 2022"),
    ("year_old", "Older cars before 2015 under budget"),

    # === NEGATION QUERIES ===
    ("negation_fuel", "Not diesel, I want petrol"),
    ("negation_make", "Any brand except Toyota"),

    # === CONVERSATION FOLLOW-UP ===
    ("followup_first", "I need an SUV"),
    ("followup_second", "Make it automatic under 30 lakh"),
]


@pytest.mark.parametrize("name,message", TESTS)
@pytest.mark.asyncio
async def test_buy_agent_prompt(client, name, message):
    """Test that the buy agent responds to every prompt type without error."""
    payload = {
        "session_id": f"test_{name}",
        "message": message,
    }
    resp = await client.post("/api/v1/agents/buy", json=payload)
    assert resp.status_code == 200, f"{name}: expected 200, got {resp.status_code}: {resp.text}"

    data = resp.json()
    assert "reply" in data, f"{name}: missing 'reply' field"
    assert data["reply"], f"{name}: empty reply"
    assert "suggestions" in data, f"{name}: missing 'suggestions'"
    assert "session_id" in data, f"{name}: missing 'session_id'"

    if message.lower() and "color" not in name and "red" not in name and "black" not in name and "blue" not in name:
        assert len(data["reply"]) > 20, f"{name}: reply too short: {data['reply']}"
