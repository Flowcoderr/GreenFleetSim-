"""
GreenFleetSim – Unit Tests: ACO + Local Search
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import numpy as np
from routing_engine.distance_matrix import build_distance_matrix
from routing_engine.aco_core import ImprovedACO
from routing_engine.local_search import LocalSearch


def _get_test_cities():
    """Return 8 test Indian cities."""
    return [
        {"name": "Mumbai", "lat": 19.0760, "lon": 72.8777},
        {"name": "Delhi", "lat": 28.7041, "lon": 77.1025},
        {"name": "Bangalore", "lat": 12.9716, "lon": 77.5946},
        {"name": "Chennai", "lat": 13.0827, "lon": 80.2707},
        {"name": "Hyderabad", "lat": 17.3850, "lon": 78.4867},
        {"name": "Pune", "lat": 18.5204, "lon": 73.8567},
        {"name": "Jaipur", "lat": 26.9124, "lon": 75.7873},
        {"name": "Kolkata", "lat": 22.5726, "lon": 88.3639},
    ]


def test_aco_produces_valid_route():
    """ACO should produce a valid route visiting all cities."""
    cities = _get_test_cities()
    matrix, names = build_distance_matrix(cities)

    # Use fewer iterations for testing
    params = {
        "num_ants": 10,
        "max_iterations": 30,
        "alpha": 1.0,
        "beta": 3.0,
        "evaporation_rate": 0.5,
        "evaporation_decay": 0.995,
        "min_evaporation": 0.1,
        "Q": 100.0,
        "elitist_weight": 2.0,
        "stagnation_limit": 15,
    }

    aco = ImprovedACO(matrix, params=params)
    route, cost = aco.optimize()

    # All cities visited
    assert len(route) == len(cities), f"Expected {len(cities)} cities, got {len(route)}"
    assert set(route) == set(range(len(cities))), "Not all cities visited"
    assert cost > 0, "Cost should be positive"

    print(f"✅ ACO valid route: {[names[i] for i in route]}")
    print(f"   Cost: {cost:.2f}")
    print(f"   Stats: {aco.get_stats()['iterations_run']} iterations")


def test_nearest_neighbor():
    """Nearest neighbor should produce a valid initial solution."""
    cities = _get_test_cities()
    matrix, names = build_distance_matrix(cities)

    aco = ImprovedACO(matrix)
    nn_route = aco.nearest_neighbor_solution(0)

    assert len(nn_route) == len(cities)
    assert set(nn_route) == set(range(len(cities)))
    assert nn_route[0] == 0  # Starts from city 0

    print(f"✅ NN route: {[names[i] for i in nn_route]}")


def test_local_search_improves():
    """Local search should improve or maintain ACO solution."""
    cities = _get_test_cities()
    matrix, names = build_distance_matrix(cities)

    aco = ImprovedACO(matrix, params={
        "num_ants": 10, "max_iterations": 20,
        "alpha": 1.0, "beta": 3.0,
        "evaporation_rate": 0.5, "evaporation_decay": 0.995,
        "min_evaporation": 0.1, "Q": 100.0,
        "elitist_weight": 2.0, "stagnation_limit": 10,
    })
    aco_route, aco_cost = aco.optimize()

    ls = LocalSearch(matrix)
    improved_route, stats = ls.improve(aco_route, cities=cities)

    # Should still visit all cities
    assert len(improved_route) == len(cities)
    assert set(improved_route) == set(range(len(cities)))

    # Cost should be equal or better
    improved_cost = ls._route_cost(improved_route)
    assert improved_cost <= aco_cost + 1e-6, "Local search made route worse!"

    print(f"✅ Local search: {stats['improvement_percent']:.2f}% improvement")
    print(f"   ACO cost: {aco_cost:.2f} → LS cost: {improved_cost:.2f}")


def test_two_opt():
    """2-opt should not worsen the solution."""
    matrix = np.array([
        [0, 100, 200, 300],
        [100, 0, 150, 250],
        [200, 150, 0, 100],
        [300, 250, 100, 0],
    ], dtype=np.float64)

    ls = LocalSearch(matrix)
    original = [0, 2, 1, 3]  # Intentionally suboptimal
    improved = ls.two_opt(original)

    original_cost = ls._route_cost(original)
    improved_cost = ls._route_cost(improved)

    assert improved_cost <= original_cost + 1e-6
    print(f"✅ 2-opt: {original_cost:.2f} → {improved_cost:.2f}")


if __name__ == "__main__":
    test_nearest_neighbor()
    test_aco_produces_valid_route()
    test_two_opt()
    test_local_search_improves()
    print("\n✅ All ACO + Local Search tests passed!")
