#!/bin/bash
# Comprehensive manual test script for Buy Agent
# Usage: bash tests/test_buy_agent_curl.sh [base_url]
# Default base_url: http://localhost:8000

BASE_URL="${1:-http://localhost:8000}"
ENDPOINT="$BASE_URL/api/v1/agents/buy"
PASS=0
FAIL=0
RESULTS=""

test_prompt() {
    local name="$1"
    local message="$2"
    local session_id="manual_$(echo "$name" | tr ' ' '_')"

    echo "--- [$name] ---"
    echo "Q: $message"

    local resp
    resp=$(curl -s -w "\n%{http_code}" -X POST "$ENDPOINT" \
        -H "Content-Type: application/json" \
        -d "{\"session_id\": \"$session_id\", \"message\": \"$message\"}" 2>/dev/null)

    local http_code
    http_code=$(echo "$resp" | tail -1)
    local body
    body=$(echo "$resp" | sed '$d')

    local reply
    reply=$(echo "$body" | python3 -c "import sys,json; print(json.load(sys.stdin).get('reply',''))" 2>/dev/null)

    if [ "$http_code" = "200" ] && [ -n "$reply" ]; then
        echo "✓ Status=$http_code | Reply: ${reply:0:120}..."
        PASS=$((PASS + 1))
        RESULTS="$RESULTS  ✓ $name\n"
    else
        echo "✗ Status=$http_code | Reply: ${reply:0:120}..."
        FAIL=$((FAIL + 1))
        RESULTS="$RESULTS  ✗ $name\n"
    fi
    echo ""
}

echo "=========================================="
echo "  BUY AGENT - COMPREHENSIVE TEST SUITE"
echo "  Endpoint: $ENDPOINT"
echo "  $(date)"
echo "=========================================="
echo ""

# === BUDGET QUERIES ===
test_prompt "budget_exact" "I want a car under \$15,000"
test_prompt "budget_min" "Show me cars above \$20,000"
test_prompt "budget_range" "Looking for a vehicle between \$8,000 and \$15,000"
test_prompt "budget_npr" "SUV around 25 lakh to 50 lakh"

# === FUEL TYPE QUERIES ===
test_prompt "fuel_electric" "Looking for an electric car"
test_prompt "fuel_diesel" "Diesel cars for daily commute"
test_prompt "fuel_petrol" "Show me petrol cars"
test_prompt "fuel_hybrid" "Hybrid or electric vehicles under \$30,000"

# === MAKE/MODEL QUERIES ===
test_prompt "make_specific" "Show me Toyota cars"
test_prompt "make_unavailable" "I want a Lamborghini"
test_prompt "make_switch" "Not Nissan, show me Honda instead"
test_prompt "model_specific" "Looking for a Fortuner"

# === BODY TYPE QUERIES ===
test_prompt "body_suv" "I need an SUV for my family"
test_prompt "body_sedan" "Show me sedans"
test_prompt "body_hatchback" "Looking for a hatchback"

# === TRANSMISSION QUERIES ===
test_prompt "transmission_auto" "Automatic cars only"
test_prompt "transmission_manual" "Manual transmission SUV"
test_prompt "transmission_auto_suv" "Automatic SUV under 15 lakh"

# === LOCATION QUERIES ===
test_prompt "location_kathmandu" "Cars available in Kathmandu"
test_prompt "location_pokhara" "Vehicles in Pokhara"

# === MULTI-PREFERENCE QUERIES ===
test_prompt "multi_diesel_auto_suv" "Looking for a diesel SUV with automatic transmission in Kathmandu under 40 lakh"
test_prompt "multi_toyota_hybrid" "Toyota hybrid cars under \$25,000"
test_prompt "family_suv" "Need a family SUV, diesel, budget around 30-50 lakh"

# === INVENTORY QUERIES ===
test_prompt "inventory_all" "What vehicles do you have?"
test_prompt "inventory_brands" "What brands are available?"
test_prompt "inventory_count" "How many cars are in your inventory"

# === COLOR QUERIES ===
test_prompt "color_red" "I want a red car"
test_prompt "color_black" "Do you have black SUVs?"

# === USAGE QUERIES ===
test_prompt "usage_offroad" "Need a vehicle for off-roading"
test_prompt "usage_commute" "Best car for daily city commute"
test_prompt "usage_family" "Family car with good mileage"

# === VAGUE QUERIES ===
test_prompt "vague_help" "I need help finding a car"
test_prompt "vague_suggest" "What do you recommend?"

# === EDGE CASES ===
test_prompt "edge_single" "SUV"
test_prompt "edge_greet" "Hi, I'm looking to buy a car"

# === YEAR/MILEAGE QUERIES ===
test_prompt "year_new" "Cars 2023 or newer under 20 lakh"
test_prompt "mileage_low" "Cars with under 20,000 km"

echo "=========================================="
echo "  RESULTS"
echo "  PASSED: $PASS"
echo "  FAILED: $FAIL"
echo "  TOTAL:  $((PASS + FAIL))"
echo -e "$RESULTS"
echo "=========================================="
