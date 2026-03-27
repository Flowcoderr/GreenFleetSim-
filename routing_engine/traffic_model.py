"""
GreenFleetSim – Traffic Model
==============================
Applies traffic-level multipliers to distance matrices.
Supports per-edge traffic levels from CSV data or uniform application.
"""

import logging
import numpy as np

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config.settings import TRAFFIC_MULTIPLIERS, DEFAULT_TRAFFIC_LEVEL

logger = logging.getLogger(__name__)


class TrafficModel:
    """
    Applies traffic congestion multipliers to distance matrices.

    Traffic Levels:
        Low    → 1.0x (free flow)
        Medium → 1.2x (moderate congestion)
        High   → 1.5x (heavy congestion)
    """

    def __init__(self, multipliers: dict = None):
        self.multipliers = multipliers or TRAFFIC_MULTIPLIERS
        logger.info(f"TrafficModel initialized with multipliers: {self.multipliers}")

    def get_multiplier(self, level: str) -> float:
        """
        Get traffic multiplier for a given level.

        Args:
            level: Traffic level string ('low', 'medium', 'high')

        Returns:
            Multiplier float value
        """
        level_lower = level.strip().lower()
        if level_lower not in self.multipliers:
            logger.warning(
                f"Unknown traffic level '{level}', using default '{DEFAULT_TRAFFIC_LEVEL}'"
            )
            return self.multipliers.get(DEFAULT_TRAFFIC_LEVEL, 1.2)
        return self.multipliers[level_lower]

    def apply_uniform_traffic(
        self, distance_matrix: np.ndarray, level: str
    ) -> np.ndarray:
        """
        Apply a uniform traffic multiplier to the entire distance matrix.

        Args:
            distance_matrix: NxN distance matrix
            level: Traffic level ('low', 'medium', 'high')

        Returns:
            Traffic-adjusted distance matrix
        """
        multiplier = self.get_multiplier(level)
        adjusted = distance_matrix * multiplier
        logger.info(f"Applied uniform traffic '{level}' (x{multiplier}) to matrix")
        return adjusted

    def apply_per_edge_traffic(
        self,
        distance_matrix: np.ndarray,
        traffic_levels: dict[tuple[int, int], str],
    ) -> np.ndarray:
        """
        Apply per-edge traffic multipliers.

        Args:
            distance_matrix: NxN distance matrix
            traffic_levels: Dict mapping (i, j) city index pairs to traffic levels

        Returns:
            Traffic-adjusted distance matrix
        """
        adjusted = distance_matrix.copy()
        n = distance_matrix.shape[0]

        for (i, j), level in traffic_levels.items():
            if 0 <= i < n and 0 <= j < n:
                mult = self.get_multiplier(level)
                adjusted[i][j] = distance_matrix[i][j] * mult
                adjusted[j][i] = distance_matrix[j][i] * mult

        logger.info(f"Applied per-edge traffic to {len(traffic_levels)} edges")
        return adjusted

    def build_traffic_matrix_from_shipments(
        self,
        distance_matrix: np.ndarray,
        shipments: list[dict],
        city_index: dict[str, int],
    ) -> np.ndarray:
        """
        Build traffic-adjusted matrix from shipment data.

        Args:
            distance_matrix: NxN distance matrix
            shipments: List of shipment dicts with 'origin_city', 'destination_city', 'traffic_level'
            city_index: Mapping of city name to matrix index

        Returns:
            Traffic-adjusted distance matrix
        """
        # Start with uniform medium traffic
        adjusted = distance_matrix.copy()
        edge_traffic = {}

        for shipment in shipments:
            origin = shipment.get("origin_city", "")
            dest = shipment.get("destination_city", "")
            level = shipment.get("traffic_level", DEFAULT_TRAFFIC_LEVEL)

            if origin in city_index and dest in city_index:
                i, j = city_index[origin], city_index[dest]
                edge_traffic[(i, j)] = level

        if edge_traffic:
            adjusted = self.apply_per_edge_traffic(distance_matrix, edge_traffic)
        else:
            adjusted = self.apply_uniform_traffic(distance_matrix, DEFAULT_TRAFFIC_LEVEL)

        return adjusted

    def get_average_multiplier(self, traffic_levels: list[str]) -> float:
        """
        Compute average traffic multiplier from a list of levels.

        Args:
            traffic_levels: List of traffic level strings

        Returns:
            Average multiplier value
        """
        if not traffic_levels:
            return self.get_multiplier(DEFAULT_TRAFFIC_LEVEL)

        total = sum(self.get_multiplier(lvl) for lvl in traffic_levels)
        return total / len(traffic_levels)
