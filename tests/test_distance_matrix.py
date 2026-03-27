"""
GreenFleetSim – Unit Tests: Distance Matrix
"""

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

import numpy as np
from routing_engine.distance_matrix import haversine, build_distance_matrix, get_route_distance


def test_haversine_mumbai_delhi():
    """Verify Haversine distance between Mumbai and Delhi (~1,148 km)."""
    dist = haversine(19.0760, 72.8777, 28.7041, 77.1025)
    assert 1100 < dist < 1200, f"Expected ~1148 km, got {dist:.1f} km"
    print(f"✅ Mumbai → Delhi: {dist:.1f} km")


def test_haversine_zero_distance():
    """Same point should return 0."""
    dist = haversine(19.0760, 72.8777, 19.0760, 72.8777)
    assert dist < 0.001, f"Expected ~0, got {dist}"
    print(f"✅ Zero distance: {dist:.6f} km")


def test_build_distance_matrix():
    """Build matrix for 3 cities and verify symmetry."""
    cities = [
        {"name": "Mumbai", "lat": 19.0760, "lon": 72.8777},
        {"name": "Delhi", "lat": 28.7041, "lon": 77.1025},
        {"name": "Chennai", "lat": 13.0827, "lon": 80.2707},
    ]
    matrix, names = build_distance_matrix(cities)

    assert matrix.shape == (3, 3), f"Expected (3,3), got {matrix.shape}"
    assert names == ["Mumbai", "Delhi", "Chennai"]

    # Symmetric
    for i in range(3):
        for j in range(3):
            assert abs(matrix[i][j] - matrix[j][i]) < 0.001

    # Diagonal is zero
    for i in range(3):
        assert matrix[i][i] == 0

    print(f"✅ 3x3 matrix built correctly")
    print(f"   Mumbai→Delhi: {matrix[0][1]:.1f} km")
    print(f"   Mumbai→Chennai: {matrix[0][2]:.1f} km")
    print(f"   Delhi→Chennai: {matrix[1][2]:.1f} km")


def test_get_route_distance():
    """Compute total route distance."""
    matrix = np.array([
        [0, 100, 200],
        [100, 0, 150],
        [200, 150, 0],
    ], dtype=np.float64)

    route = [0, 1, 2]
    dist = get_route_distance(route, matrix)
    # 0→1 (100) + 1→2 (150) + 2→0 (200) = 450
    assert dist == 450.0, f"Expected 450, got {dist}"
    print(f"✅ Route distance: {dist}")


if __name__ == "__main__":
    test_haversine_mumbai_delhi()
    test_haversine_zero_distance()
    test_build_distance_matrix()
    test_get_route_distance()
    print("\n✅ All distance matrix tests passed!")
