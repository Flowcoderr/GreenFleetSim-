"""
GreenFleetSim – Feature Extraction
====================================
Extracts ML features from optimized route results.
"""

import logging

logger = logging.getLogger(__name__)


def extract_route_features(
    total_distance_km: float,
    traffic_adjusted_distance: float,
    total_shipment_weight: float,
    stops_count: int,
) -> dict:
    """
    Extract features for ML vehicle type prediction.

    Args:
        total_distance_km: Total route distance
        traffic_adjusted_distance: Traffic-weighted distance
        total_shipment_weight: Sum of all shipment weights (kg)
        stops_count: Number of delivery stops

    Returns:
        Feature dict with all ML input features
    """
    avg_traffic_multiplier = (
        traffic_adjusted_distance / total_distance_km
        if total_distance_km > 0
        else 1.0
    )

    features = {
        "total_distance_km": round(total_distance_km, 2),
        "avg_traffic_multiplier": round(avg_traffic_multiplier, 4),
        "total_shipment_weight": round(total_shipment_weight, 2),
        "stops_count": stops_count,
    }

    logger.debug(f"Extracted features: {features}")
    return features


def features_to_array(features: dict) -> list[float]:
    """
    Convert feature dict to ordered array for model input.

    Args:
        features: Feature dict from extract_route_features

    Returns:
        List of float values in model input order
    """
    return [
        features["total_distance_km"],
        features["avg_traffic_multiplier"],
        features["total_shipment_weight"],
        features["stops_count"],
    ]
