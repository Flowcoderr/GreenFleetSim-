"""
GreenFleetSim – Local Search Improvement
==========================================
Post-ACO refinement strategies:
  - 2-Opt swap (reverse sub-routes)
  - Or-Opt (relocate single/pair of cities)
  - Crossing edge removal
  - Full re-scoring after each improvement
"""

import logging
import numpy as np

logger = logging.getLogger(__name__)


class LocalSearch:
    """
    Local search improvement for VRP routes.

    Applied after ACO to refine solutions using neighborhood search
    operators that eliminate crossings and reduce total cost.
    """

    def __init__(self, distance_matrix: np.ndarray, traffic_matrix: np.ndarray = None):
        """
        Initialize local search.

        Args:
            distance_matrix: NxN raw distance matrix
            traffic_matrix: NxN traffic-adjusted matrix (uses distance if None)
        """
        self.distance_matrix = distance_matrix
        self.traffic_matrix = (
            traffic_matrix if traffic_matrix is not None else distance_matrix
        )
        self.n_cities = distance_matrix.shape[0]

    def _route_cost(self, route: list[int]) -> float:
        """Compute total cost of route using traffic-adjusted distances."""
        total = 0.0
        for i in range(len(route) - 1):
            total += self.traffic_matrix[route[i]][route[i + 1]]
        total += self.traffic_matrix[route[-1]][route[0]]
        return total

    def _route_raw_distance(self, route: list[int]) -> float:
        """Compute raw distance (no traffic)."""
        total = 0.0
        for i in range(len(route) - 1):
            total += self.distance_matrix[route[i]][route[i + 1]]
        total += self.distance_matrix[route[-1]][route[0]]
        return total

    def two_opt(self, route: list[int], max_no_improve: int = 50) -> list[int]:
        """
        Apply 2-opt local search to eliminate crossing edges.

        Repeatedly reverses sub-routes between pairs of edges
        if the reversal reduces total cost.

        Args:
            route: Initial route (list of city indices)
            max_no_improve: Stop after this many iterations with no improvement

        Returns:
            Improved route
        """
        best_route = route[:]
        best_cost = self._route_cost(best_route)
        improved = True
        no_improve_count = 0

        while improved and no_improve_count < max_no_improve:
            improved = False
            for i in range(1, len(best_route) - 1):
                for j in range(i + 1, len(best_route)):
                    # Create new route by reversing segment between i and j
                    new_route = (
                        best_route[:i]
                        + best_route[i : j + 1][::-1]
                        + best_route[j + 1 :]
                    )
                    new_cost = self._route_cost(new_route)

                    if new_cost < best_cost - 1e-10:
                        best_route = new_route
                        best_cost = new_cost
                        improved = True
                        no_improve_count = 0
                        break  # restart inner loops

                if improved:
                    break

            if not improved:
                no_improve_count += 1
                improved = True  # Keep trying
                if no_improve_count >= max_no_improve:
                    break

        return best_route

    def or_opt(self, route: list[int], segment_sizes: list[int] = None) -> list[int]:
        """
        Apply Or-opt: relocate segments of 1, 2, or 3 cities.

        Moves small segments to better positions in the route
        if it reduces total cost.

        Args:
            route: Current route
            segment_sizes: List of segment sizes to try (default: [1, 2, 3])

        Returns:
            Improved route
        """
        if segment_sizes is None:
            segment_sizes = [1, 2, 3]

        best_route = route[:]
        best_cost = self._route_cost(best_route)
        improved = True

        while improved:
            improved = False
            for seg_size in segment_sizes:
                for i in range(len(best_route)):
                    if i + seg_size > len(best_route):
                        continue

                    # Extract segment
                    segment = best_route[i : i + seg_size]
                    remaining = best_route[:i] + best_route[i + seg_size :]

                    if len(remaining) < 2:
                        continue

                    # Try inserting segment at every position in remaining
                    for j in range(1, len(remaining) + 1):
                        new_route = remaining[:j] + segment + remaining[j:]
                        new_cost = self._route_cost(new_route)

                        if new_cost < best_cost - 1e-10:
                            best_route = new_route
                            best_cost = new_cost
                            improved = True
                            break

                    if improved:
                        break
                if improved:
                    break

        return best_route

    def remove_crossings(self, route: list[int], cities: list[dict] = None) -> list[int]:
        """
        Remove edge crossings using geometric detection.

        If city coordinates are available, detect and fix edge crossings
        by swapping the segments.

        Args:
            route: Current route
            cities: List of city dicts with 'lat', 'lon' keys

        Returns:
            Route with crossings removed
        """
        if cities is None or len(cities) < 4:
            return route

        def segments_cross(p1, p2, p3, p4):
            """Check if line segment p1-p2 crosses p3-p4."""
            def cross_product(o, a, b):
                return (a[0] - o[0]) * (b[1] - o[1]) - (a[1] - o[1]) * (b[0] - o[0])

            d1 = cross_product(p3, p4, p1)
            d2 = cross_product(p3, p4, p2)
            d3 = cross_product(p1, p2, p3)
            d4 = cross_product(p1, p2, p4)

            if ((d1 > 0 and d2 < 0) or (d1 < 0 and d2 > 0)) and \
               ((d3 > 0 and d4 < 0) or (d3 < 0 and d4 > 0)):
                return True
            return False

        best_route = route[:]
        improved = True
        iterations = 0
        max_iterations = len(route) * 2

        while improved and iterations < max_iterations:
            improved = False
            iterations += 1

            for i in range(len(best_route) - 2):
                for j in range(i + 2, len(best_route)):
                    if j == len(best_route) - 1 and i == 0:
                        continue

                    ci1 = best_route[i]
                    ci2 = best_route[i + 1]
                    cj1 = best_route[j]
                    cj2 = best_route[(j + 1) % len(best_route)]

                    p1 = (cities[ci1]["lat"], cities[ci1]["lon"])
                    p2 = (cities[ci2]["lat"], cities[ci2]["lon"])
                    p3 = (cities[cj1]["lat"], cities[cj1]["lon"])
                    p4 = (cities[cj2]["lat"], cities[cj2]["lon"])

                    if segments_cross(p1, p2, p3, p4):
                        # Reverse segment between i+1 and j to uncross
                        best_route[i + 1 : j + 1] = best_route[i + 1 : j + 1][::-1]
                        improved = True
                        break

                if improved:
                    break

        return best_route

    def improve(
        self,
        route: list[int],
        cities: list[dict] = None,
        apply_2opt: bool = True,
        apply_or_opt: bool = True,
        apply_crossing_removal: bool = True,
    ) -> tuple[list[int], dict]:
        """
        Apply all local search improvements sequentially.

        Args:
            route: Initial route from ACO
            cities: List of city dicts for crossing detection
            apply_2opt: Whether to apply 2-opt
            apply_or_opt: Whether to apply Or-opt
            apply_crossing_removal: Whether to remove crossings

        Returns:
            Tuple of (improved_route, improvement_stats)
        """
        original_cost = self._route_cost(route)
        original_distance = self._route_raw_distance(route)
        current_route = route[:]

        logger.info(f"Local search starting. Initial cost: {original_cost:.2f}")

        # Stage 1: 2-Opt
        if apply_2opt:
            current_route = self.two_opt(current_route)
            cost_after_2opt = self._route_cost(current_route)
            logger.info(f"After 2-opt: cost = {cost_after_2opt:.2f}")

        # Stage 2: Or-Opt
        if apply_or_opt:
            current_route = self.or_opt(current_route)
            cost_after_oropt = self._route_cost(current_route)
            logger.info(f"After Or-opt: cost = {cost_after_oropt:.2f}")

        # Stage 3: Crossing removal
        if apply_crossing_removal and cities:
            current_route = self.remove_crossings(current_route, cities)
            cost_after_crossing = self._route_cost(current_route)
            logger.info(f"After crossing removal: cost = {cost_after_crossing:.2f}")

        final_cost = self._route_cost(current_route)
        final_distance = self._route_raw_distance(current_route)

        improvement_pct = (
            (original_cost - final_cost) / original_cost * 100
            if original_cost > 0
            else 0
        )

        stats = {
            "original_cost": round(original_cost, 2),
            "final_cost": round(final_cost, 2),
            "original_distance_km": round(original_distance, 2),
            "final_distance_km": round(final_distance, 2),
            "improvement_percent": round(improvement_pct, 2),
        }

        logger.info(
            f"Local search complete. Improvement: {improvement_pct:.2f}% "
            f"({original_cost:.2f} → {final_cost:.2f})"
        )

        return current_route, stats
