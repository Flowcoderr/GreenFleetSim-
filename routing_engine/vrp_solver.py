"""
GreenFleetSim – VRP Solver (Main Orchestrator)
===============================================
End-to-end pipeline:
  1. Build distance matrix from geocoded cities
  2. Apply traffic model
  3. Generate initial solution (Nearest Neighbor)
  4. Optimize with Improved ACO
  5. Refine with 2-Opt Local Search
  6. Compute final metrics (distance, fuel, CO₂, sustainability)
  7. Return structured JSON result
"""

import logging
import time
import numpy as np

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from config.settings import OBJECTIVE_WEIGHTS, OPTIMIZATION_TIMEOUT_SECONDS
from routing_engine.distance_matrix import build_distance_matrix, get_route_distance
from routing_engine.traffic_model import TrafficModel
from routing_engine.sustainability_penalty import SustainabilityPenalty
from routing_engine.aco_core import ImprovedACO
from routing_engine.local_search import LocalSearch

logger = logging.getLogger(__name__)


def _sanitize(obj):
    """Recursively convert numpy types to native Python for JSON serialization."""
    if isinstance(obj, dict):
        return {k: _sanitize(v) for k, v in obj.items()}
    elif isinstance(obj, (list, tuple)):
        return [_sanitize(v) for v in obj]
    elif isinstance(obj, (np.integer,)):
        return int(obj)
    elif isinstance(obj, (np.floating,)):
        return float(obj)
    elif isinstance(obj, np.ndarray):
        return obj.tolist()
    return obj


class VRPSolver:
    """
    Multi-City Vehicle Routing Problem Solver.

    Orchestrates the full optimization pipeline:
    Nearest Neighbor → ACO → Local Search → Scoring

    Objective Function:
        min α·Distance + β·TrafficAdjDist + γ·FuelCost + δ·CO₂
    """

    def __init__(
        self,
        cities: list[dict],
        shipments: list[dict] = None,
        vehicle_type: str = "Diesel Van",
        weights: dict = None,
    ):
        """
        Initialize solver.

        Args:
            cities: List of dicts with 'name', 'lat', 'lon'
            shipments: Optional list of shipment dicts for traffic data
            vehicle_type: Default vehicle type for sustainability scoring
            weights: Objective function weights (uses config defaults)
        """
        self.cities = cities
        self.shipments = shipments or []
        self.vehicle_type = vehicle_type
        self.weights = weights or OBJECTIVE_WEIGHTS
        self.n_cities = len(cities)

        # Build city index mapping
        self.city_index = {c["name"]: i for i, c in enumerate(cities)}

        # Initialize sub-modules
        self.traffic_model = TrafficModel()
        self.sustainability = SustainabilityPenalty()

        # Build distance matrix
        self.distance_matrix, self.city_names = build_distance_matrix(cities)

        # Build traffic-adjusted matrix
        if shipments:
            self.traffic_matrix = self.traffic_model.build_traffic_matrix_from_shipments(
                self.distance_matrix, shipments, self.city_index
            )
        else:
            self.traffic_matrix = self.traffic_model.apply_uniform_traffic(
                self.distance_matrix, "medium"
            )

        logger.info(
            f"VRPSolver initialized with {self.n_cities} cities, "
            f"vehicle: {self.vehicle_type}"
        )

    def compute_objective(
        self, route: list[int], vehicle_type: str = None
    ) -> dict:
        """
        Compute full objective function value and all metrics.

        Args:
            route: List of city indices
            vehicle_type: Override vehicle type

        Returns:
            Dict with all metrics and objective value
        """
        vtype = vehicle_type or self.vehicle_type

        # Raw distance
        raw_distance = 0.0
        for i in range(len(route) - 1):
            raw_distance += self.distance_matrix[route[i]][route[i + 1]]
        raw_distance += self.distance_matrix[route[-1]][route[0]]

        # Traffic-adjusted distance
        traffic_distance = 0.0
        for i in range(len(route) - 1):
            traffic_distance += self.traffic_matrix[route[i]][route[i + 1]]
        traffic_distance += self.traffic_matrix[route[-1]][route[0]]

        # Sustainability metrics
        metrics = self.sustainability.get_all_metrics(raw_distance, vtype)

        # Objective function
        objective = (
            self.weights["alpha_distance"] * raw_distance
            + self.weights["beta_traffic"] * traffic_distance
            + self.weights["gamma_fuel"] * metrics["fuel_cost_inr"]
            + self.weights["delta_co2"] * metrics["co2_emissions_kg"]
        )

        return {
            "objective_value": round(objective, 2),
            "total_distance_km": round(raw_distance, 2),
            "traffic_adjusted_distance": round(traffic_distance, 2),
            "fuel_cost_inr": metrics["fuel_cost_inr"],
            "co2_emissions_kg": metrics["co2_emissions_kg"],
            "sustainability_score": metrics["sustainability_score"],
            "vehicle_type": vtype,
        }

    def solve(self) -> dict:
        """
        Run the full optimization pipeline.

        Pipeline:
            1. Improved ACO optimization
            2. 2-Opt + Or-Opt local search refinement
            3. Compute final objective and metrics
            4. Build structured result

        Returns:
            Structured optimization result dict (frontend-ready JSON)
        """
        start_time = time.time()
        logger.info("=" * 60)
        logger.info("GreenFleetSim VRP Solver – Starting optimization")
        logger.info("=" * 60)

        try:
            # ── Stage 1: ACO Optimization ──────────────────────────
            logger.info("Stage 1: Running Improved ACO...")
            aco = ImprovedACO(
                distance_matrix=self.distance_matrix,
                traffic_matrix=self.traffic_matrix,
            )
            aco_route, aco_cost = aco.optimize()
            aco_stats = aco.get_stats()

            # ── Stage 2: Local Search Refinement ───────────────────
            logger.info("Stage 2: Applying Local Search improvements...")
            local_search = LocalSearch(
                distance_matrix=self.distance_matrix,
                traffic_matrix=self.traffic_matrix,
            )
            improved_route, ls_stats = local_search.improve(
                route=aco_route,
                cities=self.cities,
            )

            # ── Stage 3: Final Scoring ─────────────────────────────
            logger.info("Stage 3: Computing final metrics...")
            final_metrics = self.compute_objective(improved_route)

            # Build city sequence
            city_sequence = [self.city_names[i] for i in improved_route]

            elapsed = time.time() - start_time

            # ── Build Result ───────────────────────────────────────
            result = {
                "status": "success",
                "optimized_route": city_sequence,
                "route_indices": improved_route,
                "total_distance_km": final_metrics["total_distance_km"],
                "traffic_adjusted_distance": final_metrics["traffic_adjusted_distance"],
                "fuel_cost_inr": final_metrics["fuel_cost_inr"],
                "co2_emissions_kg": final_metrics["co2_emissions_kg"],
                "sustainability_score": final_metrics["sustainability_score"],
                "assigned_vehicle": final_metrics["vehicle_type"],
                "objective_value": final_metrics["objective_value"],
                "optimization_stats": {
                    "aco_iterations": aco_stats["iterations_run"],
                    "aco_best_cost": round(aco_stats["best_cost"], 2),
                    "local_search_improvement_pct": ls_stats["improvement_percent"],
                    "total_time_seconds": round(elapsed, 3),
                    "cities_count": self.n_cities,
                },
                "route_coordinates": [
                    {
                        "name": self.cities[i]["name"],
                        "lat": self.cities[i]["lat"],
                        "lon": self.cities[i]["lon"],
                    }
                    for i in improved_route
                ],
            }

            logger.info(
                f"Optimization complete in {elapsed:.3f}s | "
                f"Distance: {final_metrics['total_distance_km']} km | "
                f"Fuel: ₹{final_metrics['fuel_cost_inr']:,.2f} | "
                f"CO₂: {final_metrics['co2_emissions_kg']} kg | "
                f"Score: {final_metrics['sustainability_score']}/100"
            )

            return _sanitize(result)

        except Exception as e:
            elapsed = time.time() - start_time
            logger.error(f"Optimization failed after {elapsed:.3f}s: {e}")

            # Fallback: return nearest-neighbor solution
            logger.info("Falling back to nearest-neighbor solution...")
            return self._fallback_solution(str(e))

    def _fallback_solution(self, error_msg: str) -> dict:
        """
        Failsafe routing using simple nearest-neighbor.

        Args:
            error_msg: Error that triggered fallback

        Returns:
            Basic result dict
        """
        from routing_engine.aco_core import ImprovedACO

        aco = ImprovedACO(self.distance_matrix, self.traffic_matrix)
        nn_route = aco.nearest_neighbor_solution(0)
        metrics = self.compute_objective(nn_route)
        city_sequence = [self.city_names[i] for i in nn_route]

        return _sanitize({
            "status": "fallback",
            "warning": f"ACO optimization failed: {error_msg}. Using nearest-neighbor.",
            "optimized_route": city_sequence,
            "route_indices": nn_route,
            "total_distance_km": metrics["total_distance_km"],
            "traffic_adjusted_distance": metrics["traffic_adjusted_distance"],
            "fuel_cost_inr": metrics["fuel_cost_inr"],
            "co2_emissions_kg": metrics["co2_emissions_kg"],
            "sustainability_score": metrics["sustainability_score"],
            "assigned_vehicle": metrics["vehicle_type"],
            "objective_value": metrics["objective_value"],
            "optimization_stats": {"method": "nearest_neighbor_fallback"},
            "route_coordinates": [
                {
                    "name": self.cities[i]["name"],
                    "lat": self.cities[i]["lat"],
                    "lon": self.cities[i]["lon"],
                }
                for i in nn_route
            ],
        })

    def solve_with_ml_prediction(self, predictor) -> dict:
        """
        Solve VRP and then use ML predictor to assign optimal vehicle.

        Args:
            predictor: VehiclePredictor instance

        Returns:
            Result dict with ML-assigned vehicle and recomputed metrics
        """
        # First pass: solve with default vehicle
        result = self.solve()

        if result["status"] == "success":
            # Extract features for ML prediction
            features = {
                "total_distance_km": result["total_distance_km"],
                "avg_traffic_multiplier": (
                    result["traffic_adjusted_distance"] / result["total_distance_km"]
                    if result["total_distance_km"] > 0
                    else 1.0
                ),
                "total_shipment_weight": sum(
                    s.get("shipment_weight", 0) for s in self.shipments
                ),
                "stops_count": self.n_cities,
            }

            # ML prediction
            predicted_vehicle = predictor.predict(features)
            logger.info(f"ML predicted vehicle: {predicted_vehicle}")

            # Recompute metrics with predicted vehicle
            final_metrics = self.compute_objective(
                result["route_indices"], predicted_vehicle
            )

            result["assigned_vehicle"] = predicted_vehicle
            result["fuel_cost_inr"] = final_metrics["fuel_cost_inr"]
            result["co2_emissions_kg"] = final_metrics["co2_emissions_kg"]
            result["sustainability_score"] = final_metrics["sustainability_score"]
            result["objective_value"] = final_metrics["objective_value"]
            result["ml_prediction"] = True

        return _sanitize(result)
