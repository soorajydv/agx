import pytest
from app.agents.sell_agent.tools import SellAgentTools
from app.agents.sell_agent.schemas import VehicleData, ListingQualityScore


class TestSellAgentTools:
    def setup_method(self):
        self.tools = SellAgentTools()

    def test_generate_title_full(self):
        data = VehicleData(
            make="Toyota",
            model="Fortuner",
            year=2022,
            fuel_type="diesel",
            mileage=20000,
            price=8500000,
            location="Kathmandu",
        )
        title = self.tools.generate_title(data)
        assert "2022" in title
        assert "Toyota" in title
        assert "Fortuner" in title

    def test_generate_title_partial(self):
        data = VehicleData(make="Honda")
        title = self.tools.generate_title(data)
        assert title == "Honda"

    def test_generate_title_empty(self):
        data = VehicleData()
        title = self.tools.generate_title(data)
        assert title == "Vehicle for Sale"

    def test_generate_description(self):
        data = VehicleData(
            make="Toyota",
            model="Camry",
            year=2020,
            mileage=40000,
            fuel_type="petrol",
            location="Kathmandu",
            features=["Sunroof", "Leather Seats"],
        )
        desc = self.tools.generate_description(data)
        assert "2020 Toyota Camry" in desc
        assert "Kathmandu" in desc
        assert "Sunroof" in desc

    def test_calculate_quality_score_complete(self):
        data = VehicleData(
            make="Toyota", model="Camry", year=2020, fuel_type="petrol",
            mileage=40000, price=3500000, location="Kathmandu",
            description="Well maintained car", images=["a.jpg", "b.jpg", "c.jpg", "d.jpg", "e.jpg"],
        )
        score = self.tools.calculate_quality_score(data)
        assert score.quality_score > 80
        assert score.completeness == 100

    def test_calculate_quality_score_missing(self):
        data = VehicleData(make="Toyota")
        score = self.tools.calculate_quality_score(data)
        assert score.quality_score < 50
        assert "model" in score.missing_fields
        assert len(score.suggestions) > 0

    def test_extract_vehicle_data_basic(self):
        text = "I want to sell my 2020 Toyota Fortuner with 30000 km in Kathmandu"
        data = self.tools.extract_vehicle_data(text)
        assert data.make == "Toyota"
        assert data.model == "Fortuner"
        assert data.year == 2020
        assert data.mileage == 30000
        assert data.location == "Kathmandu"

    def test_extract_vehicle_data_price(self):
        text = "Asking price is Rs. 3500000"
        data = self.tools.extract_vehicle_data(text)
        assert data.price == 3500000

    def test_extract_vehicle_data_partial(self):
        text = "Selling my Honda City"
        data = self.tools.extract_vehicle_data(text)
        assert data.make == "Honda"
        assert data.model == "City"
        assert data.year is None
