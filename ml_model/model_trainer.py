"""
GreenFleetSim – ML Model Trainer
==================================
Generates synthetic training data based on realistic Indian logistics rules
and trains a RandomForest classifier for vehicle type prediction.
"""

import logging
import os
import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.model_selection import cross_val_score
from sklearn.preprocessing import LabelEncoder
import joblib

logger = logging.getLogger(__name__)

# ═══════════════════════════════════════════════════════════════
# VEHICLE ASSIGNMENT RULES (Realistic Indian Logistics)
# ═══════════════════════════════════════════════════════════════
# Bike:         weight ≤ 20 kg,  distance ≤ 50 km
# Electric Van: weight ≤ 500 kg, distance ≤ 300 km, low/medium traffic
# Diesel Van:   weight ≤ 1500 kg
# Truck:        weight > 1500 kg or long-haul heavy loads


def _assign_vehicle_label(distance, traffic_mult, weight, stops):
    """Rule-based vehicle assignment for training data generation."""
    if weight <= 20 and distance <= 50:
        return "Bike"
    elif weight <= 500 and distance <= 300 and traffic_mult <= 1.25:
        return "Electric Van"
    elif weight <= 1500:
        return "Diesel Van"
    else:
        return "Truck"


def generate_synthetic_data(n_samples: int = 5000, seed: int = 42) -> pd.DataFrame:
    """
    Generate synthetic training data for vehicle type prediction.

    Simulates realistic Indian logistics scenarios with:
    - Distance: 10–3000 km (Indian inter-city range)
    - Traffic: 1.0–1.5 multiplier
    - Weight: 1–15000 kg
    - Stops: 2–50 cities

    Args:
        n_samples: Number of training samples
        seed: Random seed

    Returns:
        DataFrame with features and 'vehicle_type' label
    """
    rng = np.random.default_rng(seed)

    # Generate feature distributions matching Indian logistics
    distances = rng.exponential(scale=400, size=n_samples).clip(10, 3000)
    traffic_mults = rng.choice([1.0, 1.2, 1.5], size=n_samples, p=[0.3, 0.5, 0.2])
    weights = rng.exponential(scale=500, size=n_samples).clip(1, 15000)
    stops = rng.integers(2, 51, size=n_samples)

    # Assign labels using rules
    labels = [
        _assign_vehicle_label(d, t, w, s)
        for d, t, w, s in zip(distances, traffic_mults, weights, stops)
    ]

    df = pd.DataFrame({
        "total_distance_km": np.round(distances, 2),
        "avg_traffic_multiplier": traffic_mults,
        "total_shipment_weight": np.round(weights, 2),
        "stops_count": stops,
        "vehicle_type": labels,
    })

    logger.info(
        f"Generated {n_samples} synthetic samples. "
        f"Distribution: {df['vehicle_type'].value_counts().to_dict()}"
    )
    return df


def train_model(
    output_path: str = None,
    n_samples: int = 5000,
    n_estimators: int = 100,
) -> tuple[RandomForestClassifier, LabelEncoder, dict]:
    """
    Train RandomForest vehicle type classifier.

    Args:
        output_path: Path to save model (.joblib)
        n_samples: Number of synthetic training samples
        n_estimators: Number of trees in the forest

    Returns:
        Tuple of (trained_model, label_encoder, metrics_dict)
    """
    if output_path is None:
        output_path = os.path.join(
            os.path.dirname(__file__), "vehicle_model.joblib"
        )

    logger.info("Training vehicle type prediction model...")

    # Generate data
    df = generate_synthetic_data(n_samples)

    # Prepare features and labels
    feature_cols = [
        "total_distance_km", "avg_traffic_multiplier",
        "total_shipment_weight", "stops_count",
    ]
    X = df[feature_cols].values
    le = LabelEncoder()
    y = le.fit_transform(df["vehicle_type"])

    # Train RandomForest
    model = RandomForestClassifier(
        n_estimators=n_estimators,
        max_depth=10,
        min_samples_split=5,
        min_samples_leaf=2,
        random_state=42,
        n_jobs=-1,
    )

    # Cross-validation
    cv_scores = cross_val_score(model, X, y, cv=5, scoring="accuracy")
    logger.info(
        f"Cross-validation accuracy: {cv_scores.mean():.4f} "
        f"(±{cv_scores.std():.4f})"
    )

    # Fit on full data
    model.fit(X, y)

    # Feature importance
    importance = dict(zip(feature_cols, model.feature_importances_))
    logger.info(f"Feature importance: {importance}")

    # Save model and encoder
    model_data = {
        "model": model,
        "label_encoder": le,
        "feature_columns": feature_cols,
    }
    joblib.dump(model_data, output_path)
    logger.info(f"Model saved to: {output_path}")

    metrics = {
        "cv_accuracy_mean": round(cv_scores.mean(), 4),
        "cv_accuracy_std": round(cv_scores.std(), 4),
        "feature_importance": {k: round(v, 4) for k, v in importance.items()},
        "classes": le.classes_.tolist(),
        "n_samples": n_samples,
        "n_estimators": n_estimators,
    }

    return model, le, metrics


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    model, le, metrics = train_model()
    print(f"\nTraining complete!")
    print(f"Accuracy: {metrics['cv_accuracy_mean']:.2%}")
    print(f"Classes: {metrics['classes']}")
    print(f"Feature importance: {metrics['feature_importance']}")
