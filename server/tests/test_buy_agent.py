import pytest
from app.agents.buy_agent.tools import BuyAgentTools
from app.agents.buy_agent.schemas import UserPreferences


class TestBuyAgentTools:
    def setup_method(self):
        self.tools = BuyAgentTools()

    def test_extract_preferences_budget_only(self):
        text = "I have a budget of 50 lakhs"
        prefs = self.tools.extract_preferences(text)
        assert prefs.budget_max == 5000000

    def test_extract_preferences_budget_range(self):
        text = "Looking for cars between 20 and 40 lakhs"
        prefs = self.tools.extract_preferences(text)
        assert prefs.budget_min == 2000000
        assert prefs.budget_max == 4000000

    def test_extract_preferences_fuel_type(self):
        text = "I want a diesel SUV"
        prefs = self.tools.extract_preferences(text)
        assert prefs.fuel_type == "diesel"

    def test_extract_preferences_make(self):
        text = "Looking for a Toyota in Kathmandu"
        prefs = self.tools.extract_preferences(text)
        assert prefs.make == "Toyota"
        assert prefs.location == "Kathmandu"

    def test_extract_preferences_year(self):
        text = "Looking for cars from 2020 to 2024"
        prefs = self.tools.extract_preferences(text)
        assert prefs.year_min == 2020
        assert prefs.year_max == 2024

    def test_extract_preferences_mileage(self):
        text = "Under 50000 km"
        prefs = self.tools.extract_preferences(text)
        assert prefs.max_mileage == 50000

    def test_rank_vehicles_budget(self):
        vehicles = [
            {"id": "1", "make": "Toyota", "model": "Camry", "year": 2020,
             "fuel_type": "petrol", "mileage": 30000, "price": 3500000,
             "currency": "NPR", "location": "Kathmandu"},
            {"id": "2", "make": "Honda", "model": "Civic", "year": 2021,
             "fuel_type": "petrol", "mileage": 20000, "price": 4500000,
             "currency": "NPR", "location": "Pokhara"},
        ]
        prefs = UserPreferences(budget_max=4000000, fuel_type="petrol")
        rankings = self.tools.rank_vehicles(vehicles, prefs)
        assert len(rankings) == 2
        assert rankings[0].vehicle_id == "1"
        assert rankings[0].score > rankings[1].score

    def test_rank_vehicles_empty(self):
        rankings = self.tools.rank_vehicles([], UserPreferences())
        assert rankings == []

    def test_rank_vehicles_fuel_preference(self):
        vehicles = [
            {"id": "1", "make": "Toyota", "model": "Fortuner", "year": 2022,
             "fuel_type": "diesel", "mileage": 10000, "price": 8000000,
             "currency": "NPR", "location": "Kathmandu"},
            {"id": "2", "make": "Honda", "model": "City", "year": 2023,
             "fuel_type": "petrol", "mileage": 5000, "price": 4000000,
             "currency": "NPR", "location": "Kathmandu"},
        ]
        prefs = UserPreferences(fuel_type="diesel")
        rankings = self.tools.rank_vehicles(vehicles, prefs)
        assert rankings[0].vehicle_id == "1"


class TestBuyAgentSchemas:
    def test_user_preferences_defaults(self):
        prefs = UserPreferences()
        assert prefs.budget_min is None
        assert prefs.budget_max is None
        assert prefs.fuel_type is None

    def test_user_preferences_partial(self):
        prefs = UserPreferences(budget_max=5000000, fuel_type="diesel")
        assert prefs.budget_max == 5000000
        assert prefs.fuel_type == "diesel"
        assert prefs.make is None
