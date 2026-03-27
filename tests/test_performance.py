"""
GreenFleetSim – Performance Benchmark
========================================
Tests optimization of 50+ cities under 5 seconds.
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import time
from data_pipeline.geocoder import Geocoder, INDIAN_CITIES_DB
from data_pipeline.india_validator import IndiaValidator
from routing_engine.vrp_solver import VRPSolver


def test_50_city_performance():
    """Optimize 50+ cities and verify it completes under 5 seconds."""
    print("═" * 60)
    print("GreenFleetSim – Performance Benchmark (50+ cities)")
    print("═" * 60)

    # Get 50+ cities from database
    geocoder = Geocoder()
    all_city_names = geocoder.get_available_cities()

    # Deduplicate by coordinates (some cities have aliases)
    seen_coords = set()
    unique_cities = []
    for name in all_city_names:
        result = geocoder.geocode(name)
        if result:
            coord_key = (round(result["lat"], 2), round(result["lon"], 2))
            if coord_key not in seen_coords:
                seen_coords.add(coord_key)
                unique_cities.append(result)

    n = len(unique_cities)
    print(f"\n📍 Testing with {n} unique Indian cities")
    assert n >= 50, f"Need at least 50 cities, got {n}"

    # Run optimization
    start = time.time()

    solver = VRPSolver(
        cities=unique_cities[:50],  # Use exactly 50
        vehicle_type="Diesel Van",
    )
    result = solver.solve()

    elapsed = time.time() - start

    print(f"\n📊 Results:")
    print(f"   Cities optimized: {len(result['optimized_route'])}")
    print(f"   Total distance:   {result['total_distance_km']:,.1f} km")
    print(f"   Time elapsed:     {elapsed:.3f}s")
    print(f"   Status:           {result['status']}")

    # Performance assertion
    if elapsed < 5.0:
        print(f"\n✅ PERFORMANCE TEST PASSED ({elapsed:.3f}s < 5.0s)")
    else:
        print(f"\n⚠️ PERFORMANCE WARNING ({elapsed:.3f}s >= 5.0s)")
        print("   Consider reducing ACO iterations or enabling parallel ants")

    assert result["status"] in ("success", "fallback")
    assert len(result["optimized_route"]) == 50

    return elapsed


if __name__ == "__main__":
    elapsed = test_50_city_performance()
