"""
GreenFleetSim – Distance Matrix Generator
==========================================
Computes NxN distance matrix from city coordinates using Haversine formula.
Optional Google Directions API integration for road-distance accuracy.
"""

import math
import logging
import numpy as np
import requests

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config.settings import GOOGLE_API_KEY, USE_GOOGLE_DIRECTIONS

logger = logging.getLogger(__name__)


def haversine(lat1: float, lon1: float, lat2: float, lon2: float) -> float:
    """
    Calculate great-circle distance between two points on Earth.

    Args:
        lat1, lon1: Coordinates of point A (degrees)
        lat2, lon2: Coordinates of point B (degrees)

    Returns:
        Distance in kilometers
    """
    R = 6371.0  # Earth's radius in km

    dlat = math.radians(lat2 - lat1)
    dlon = math.radians(lon2 - lon1)
    a = (
        math.sin(dlat / 2) ** 2
        + math.cos(math.radians(lat1))
        * math.cos(math.radians(lat2))
        * math.sin(dlon / 2) ** 2
    )
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
    return R * c


def _google_road_distance(origin: tuple, destination: tuple) -> float | None:
    """
    Fetch road distance from Google Directions API.

    Args:
        origin: (lat, lon) tuple
        destination: (lat, lon) tuple

    Returns:
        Road distance in km, or None on failure
    """
    if not GOOGLE_API_KEY:
        return None

    try:
        url = "https://maps.googleapis.com/maps/api/directions/json"
        params = {
            "origin": f"{origin[0]},{origin[1]}",
            "destination": f"{destination[0]},{destination[1]}",
            "key": GOOGLE_API_KEY,
        }
        resp = requests.get(url, params=params, timeout=5)
        data = resp.json()

        if data["status"] == "OK":
            distance_m = data["routes"][0]["legs"][0]["distance"]["value"]
            return distance_m / 1000.0
    except Exception as e:
        logger.warning(f"Google Directions API error: {e}")

    return None


def build_distance_matrix(
    cities: list[dict],
    use_road_distance: bool = False,
) -> tuple[np.ndarray, list[str]]:
    """
    Build NxN distance matrix from list of city dicts.

    Args:
        cities: List of dicts with keys 'name', 'lat', 'lon'
        use_road_distance: If True and API key set, use Google Directions

    Returns:
        Tuple of (NxN numpy distance matrix in km, list of city names)
    """
    n = len(cities)
    city_names = [c["name"] for c in cities]
    matrix = np.zeros((n, n), dtype=np.float64)

    logger.info(f"Building {n}x{n} distance matrix for cities: {city_names}")

    for i in range(n):
        for j in range(i + 1, n):
            road_dist = None

            # Try Google road distance if enabled
            if use_road_distance and USE_GOOGLE_DIRECTIONS:
                road_dist = _google_road_distance(
                    (cities[i]["lat"], cities[i]["lon"]),
                    (cities[j]["lat"], cities[j]["lon"]),
                )

            if road_dist is not None:
                dist = road_dist
            else:
                # Fallback: Haversine with 1.3x road factor
                dist = haversine(
                    cities[i]["lat"], cities[i]["lon"],
                    cities[j]["lat"], cities[j]["lon"],
                ) * 1.3  # Road distance approximation factor

            matrix[i][j] = dist
            matrix[j][i] = dist

    logger.info(f"Distance matrix built successfully. Shape: {matrix.shape}")
    return matrix, city_names


def get_route_distance(
    route: list[int], distance_matrix: np.ndarray
) -> float:
    """
    Compute total distance of a given route.

    Args:
        route: List of city indices defining the route order
        distance_matrix: NxN distance matrix

    Returns:
        Total route distance in km
    """
    total = 0.0
    for i in range(len(route) - 1):
        total += distance_matrix[route[i]][route[i + 1]]
    # Return to depot
    if len(route) > 1:
        total += distance_matrix[route[-1]][route[0]]
    return total
