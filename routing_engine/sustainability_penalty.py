"""
GreenFleetSim – Sustainability Penalty Model
=============================================
Computes CO₂ emissions, fuel costs, and sustainability scores.
Penalizes high-emission routes in the objective function.
"""

import logging

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from config.settings import VEHICLE_SPECS, SUSTAINABILITY_THRESHOLDS

logger = logging.getLogger(__name__)


class SustainabilityPenalty:
    """
    Sustainability scoring engine for fleet vehicles.

    Computes:
    - CO₂ emissions (kg) based on vehicle type and distance
    - Fuel cost (₹) based on mileage and fuel price
    - Sustainability score (0–100)
    - Penalty value for objective function integration
    """

    def __init__(self, vehicle_specs: dict = None):
        self.vehicle_specs = vehicle_specs or VEHICLE_SPECS
        self.thresholds = SUSTAINABILITY_THRESHOLDS

    def compute_co2(self, distance_km: float, vehicle_type: str) -> float:
        """
        Calculate CO₂ emissions for a route.

        Args:
            distance_km: Total distance in kilometers
            vehicle_type: Vehicle type string (e.g., 'Truck', 'Electric Van')

        Returns:
            CO₂ emissions in kilograms
        """
        spec = self.vehicle_specs.get(vehicle_type)
        if not spec:
            logger.warning(f"Unknown vehicle type '{vehicle_type}', defaulting to Diesel Van")
            spec = self.vehicle_specs["Diesel Van"]

        co2 = distance_km * spec["emission_factor_kg_per_km"]
        logger.debug(f"CO₂ for {vehicle_type} over {distance_km:.1f} km = {co2:.2f} kg")
        return co2

    def compute_fuel_cost(self, distance_km: float, vehicle_type: str) -> float:
        """
        Calculate fuel cost in Indian Rupees.

        Formula: (distance / mileage) × fuel_price

        Args:
            distance_km: Total distance in kilometers
            vehicle_type: Vehicle type string

        Returns:
            Fuel cost in ₹ (INR)
        """
        spec = self.vehicle_specs.get(vehicle_type)
        if not spec:
            logger.warning(f"Unknown vehicle type '{vehicle_type}', defaulting to Diesel Van")
            spec = self.vehicle_specs["Diesel Van"]

        fuel_consumed = distance_km / spec["mileage_km_per_liter"]
        cost = fuel_consumed * spec["fuel_price_inr_per_liter"]
        logger.debug(f"Fuel cost for {vehicle_type}: ₹{cost:,.2f}")
        return cost

    def compute_sustainability_score(
        self, distance_km: float, vehicle_type: str
    ) -> int:
        """
        Compute sustainability score (0–100) based on CO₂ per km.

        Higher score = greener route.

        Args:
            distance_km: Total route distance
            vehicle_type: Vehicle type string

        Returns:
            Sustainability score (0–100)
        """
        if distance_km <= 0:
            return 100

        co2 = self.compute_co2(distance_km, vehicle_type)
        co2_per_km = co2 / distance_km

        for _category, threshold in self.thresholds.items():
            if co2_per_km <= threshold["max_co2_per_km"]:
                low, high = threshold["score_range"]
                # Interpolate within range
                ratio = 1.0 - (co2_per_km / threshold["max_co2_per_km"])
                score = int(low + ratio * (high - low))
                return min(100, max(0, score))

        return 0

    def compute_penalty(
        self, distance_km: float, vehicle_type: str, weight: float = 1.0
    ) -> float:
        """
        Compute sustainability penalty for objective function.

        Higher emissions → higher penalty added to route cost.

        Args:
            distance_km: Total distance
            vehicle_type: Vehicle type string
            weight: Penalty weight multiplier

        Returns:
            Penalty value (positive float)
        """
        co2 = self.compute_co2(distance_km, vehicle_type)
        score = self.compute_sustainability_score(distance_km, vehicle_type)

        # Penalty inversely proportional to sustainability score
        # Score 100 → penalty 0, Score 0 → penalty = co2 * weight
        penalty = co2 * (1.0 - score / 100.0) * weight
        return penalty

    def get_all_metrics(
        self, distance_km: float, vehicle_type: str
    ) -> dict:
        """
        Compute all sustainability metrics at once.

        Args:
            distance_km: Total route distance
            vehicle_type: Vehicle type string

        Returns:
            Dict with co2_kg, fuel_cost_inr, sustainability_score, penalty
        """
        co2 = self.compute_co2(distance_km, vehicle_type)
        fuel_cost = self.compute_fuel_cost(distance_km, vehicle_type)
        score = self.compute_sustainability_score(distance_km, vehicle_type)
        penalty = self.compute_penalty(distance_km, vehicle_type)

        return {
            "co2_emissions_kg": round(co2, 3),
            "fuel_cost_inr": round(fuel_cost, 2),
            "sustainability_score": score,
            "penalty": round(penalty, 3),
            "vehicle_type": vehicle_type,
            "emission_factor": self.vehicle_specs.get(vehicle_type, {}).get(
                "emission_factor_kg_per_km", 0
            ),
        }

    def recommend_vehicle(
        self, distance_km: float, shipment_weight_kg: float
    ) -> str:
        """
        Recommend best vehicle type based on load and distance.

        Args:
            distance_km: Route distance
            shipment_weight_kg: Total shipment weight

        Returns:
            Recommended vehicle type string
        """
        eligible = []
        for name, spec in self.vehicle_specs.items():
            if shipment_weight_kg <= spec["max_load_kg"]:
                score = self.compute_sustainability_score(distance_km, name)
                fuel_cost = self.compute_fuel_cost(distance_km, name)
                eligible.append((name, score, fuel_cost))

        if not eligible:
            return "Truck"  # Fallback for overweight loads

        # Sort by sustainability score (desc), then fuel cost (asc)
        eligible.sort(key=lambda x: (-x[1], x[2]))
        return eligible[0][0]
