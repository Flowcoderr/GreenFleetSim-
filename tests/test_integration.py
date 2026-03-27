"""
GreenFleetSim – Integration Test
===================================
End-to-end: CSV → Geocoding → Validation → VRP Solver → ML Prediction → JSON Result
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import time
from data_pipeline.csv_loader import CSVLoader
from data_pipeline.geocoder import Geocoder
from data_pipeline.india_validator import IndiaValidator
from routing_engine.vrp_solver import VRPSolver
from ml_model.predictor import VehiclePredictor


def test_full_pipeline():
    """Run full optimization pipeline from CSV to JSON result."""
    print("═" * 60)
    print("GreenFleetSim – Integration Test")
    print("═" * 60)

    start = time.time()

    # Step 1: Load CSV
    print("\n📄 Step 1: Loading CSV...")
    loader = CSVLoader()
    csv_path = os.path.join(os.path.dirname(__file__), "..", "sample_data", "sample_shipments.csv")
    df = loader.load_csv(csv_path)
    summary = loader.get_summary(df)
    print(f"   Loaded {summary['total_shipments']} shipments")

    # Step 2: Extract and geocode cities
    print("\n🗺️ Step 2: Geocoding cities...")
    city_names = loader.extract_unique_cities(df)
    geocoder = Geocoder()
    cities, failed = geocoder.geocode_many(city_names)
    print(f"   Geocoded: {len(cities)}, Failed: {len(failed)} {failed}")

    assert len(cities) >= 2, "Need at least 2 geocoded cities"

    # Step 3: Validate India
    print("\n🇮🇳 Step 3: Validating India boundaries...")
    validator = IndiaValidator()
    valid_cities, errors = validator.validate_cities(cities)
    print(f"   Valid: {len(valid_cities)}, Rejected: {len(errors)}")
    assert len(valid_cities) >= 2, "Need at least 2 valid Indian cities"

    # Step 4: Run VRP Solver
    print("\n🐜 Step 4: Running VRP optimization...")
    shipments = loader.extract_shipments(df)
    solver = VRPSolver(
        cities=valid_cities,
        shipments=shipments,
        vehicle_type="Diesel Van",
    )
    result = solver.solve()
    print(f"   Status: {result['status']}")
    print(f"   Route: {' → '.join(result['optimized_route'])}")
    print(f"   Distance: {result['total_distance_km']} km")

    # Step 5: ML Vehicle Prediction
    print("\n🤖 Step 5: ML vehicle prediction...")
    predictor = VehiclePredictor()
    features = {
        "total_distance_km": result["total_distance_km"],
        "avg_traffic_multiplier": (
            result["traffic_adjusted_distance"] / result["total_distance_km"]
            if result["total_distance_km"] > 0 else 1.0
        ),
        "total_shipment_weight": sum(s["shipment_weight"] for s in shipments),
        "stops_count": len(valid_cities),
    }
    prediction = predictor.predict_with_confidence(features)
    print(f"   Predicted: {prediction['prediction']} (confidence: {prediction['confidence']:.2%})")
    print(f"   Probabilities: {prediction['probabilities']}")

    elapsed = time.time() - start

    # Validate result structure
    print("\n✅ Validating result structure...")
    required_keys = [
        "status", "optimized_route", "total_distance_km",
        "traffic_adjusted_distance", "fuel_cost_inr",
        "co2_emissions_kg", "sustainability_score",
        "assigned_vehicle", "objective_value",
        "route_coordinates",
    ]
    for key in required_keys:
        assert key in result, f"Missing key: {key}"
    print(f"   All {len(required_keys)} required fields present")

    assert result["total_distance_km"] > 0
    assert 0 <= result["sustainability_score"] <= 100
    assert len(result["optimized_route"]) == len(valid_cities)
    assert len(result["route_coordinates"]) == len(valid_cities)

    print(f"\n{'═' * 60}")
    print(f"✅ INTEGRATION TEST PASSED in {elapsed:.3f}s")
    print(f"{'═' * 60}")
    print(f"\n📊 Final Metrics:")
    print(f"   Distance:       {result['total_distance_km']:>10} km")
    print(f"   Traffic adj:    {result['traffic_adjusted_distance']:>10} km")
    print(f"   Fuel cost:      ₹{result['fuel_cost_inr']:>9,.2f}")
    print(f"   CO₂ emissions:  {result['co2_emissions_kg']:>10} kg")
    print(f"   Sustainability: {result['sustainability_score']:>10}/100")
    print(f"   Vehicle:        {result['assigned_vehicle']:>10}")
    print(f"   Opt time:       {elapsed:>10.3f}s")


def test_india_rejection():
    """Test that non-Indian cities are rejected."""
    print("\n🚫 Testing India-only enforcement...")
    validator = IndiaValidator()

    # Valid Indian city
    valid, _ = validator.validate_city({"name": "Mumbai", "lat": 19.076, "lon": 72.877})
    assert valid, "Mumbai should be valid"

    # Non-Indian city (London)
    valid, error = validator.validate_city({"name": "London", "lat": 51.507, "lon": -0.127})
    assert not valid, "London should be rejected"
    print(f"   ✅ London correctly rejected: {error}")

    # Non-Indian city (New York)
    valid, error = validator.validate_city({"name": "New York", "lat": 40.712, "lon": -74.006})
    assert not valid, "New York should be rejected"
    print(f"   ✅ New York correctly rejected: {error}")

    print("   ✅ India-only enforcement working")


if __name__ == "__main__":
    test_india_rejection()
    test_full_pipeline()
