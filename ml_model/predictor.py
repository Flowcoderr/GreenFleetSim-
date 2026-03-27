"""
GreenFleetSim – Vehicle Type Predictor
========================================
ML-powered vehicle type prediction from route features.
Uses pre-trained RandomForest model.
"""

import logging
import os
import numpy as np
import joblib

from ml_model.features import features_to_array

logger = logging.getLogger(__name__)

MODEL_PATH = os.path.join(os.path.dirname(__file__), "vehicle_model.joblib")


class VehiclePredictor:
    """
    Predicts optimal vehicle type from route optimization features.

    Classes: Bike, Electric Van, Diesel Van, Truck

    Uses pre-trained RandomForest model. If model file not found,
    triggers training automatically.
    """

    def __init__(self, model_path: str = None):
        """
        Initialize predictor.

        Args:
            model_path: Path to saved model file (.joblib)
        """
        self.model_path = model_path or MODEL_PATH
        self.model = None
        self.label_encoder = None
        self.feature_columns = None
        self._load_model()

    def _load_model(self):
        """Load pre-trained model or train a new one."""
        if os.path.exists(self.model_path):
            try:
                model_data = joblib.load(self.model_path)
                self.model = model_data["model"]
                self.label_encoder = model_data["label_encoder"]
                self.feature_columns = model_data["feature_columns"]
                logger.info(f"Model loaded from {self.model_path}")
                return
            except Exception as e:
                logger.warning(f"Failed to load model: {e}")

        # Auto-train if model not found
        logger.info("Model not found. Training new model...")
        from ml_model.model_trainer import train_model

        self.model, self.label_encoder, metrics = train_model(self.model_path)
        self.feature_columns = [
            "total_distance_km", "avg_traffic_multiplier",
            "total_shipment_weight", "stops_count",
        ]
        logger.info(f"New model trained. Accuracy: {metrics['cv_accuracy_mean']:.2%}")

    def predict(self, features: dict) -> str:
        """
        Predict optimal vehicle type.

        Args:
            features: Dict with keys:
                - total_distance_km (float)
                - avg_traffic_multiplier (float)
                - total_shipment_weight (float)
                - stops_count (int)

        Returns:
            Predicted vehicle type string
        """
        if self.model is None:
            logger.error("Model not loaded. Using rule-based fallback.")
            return self._rule_based_fallback(features)

        feature_array = np.array([features_to_array(features)])
        prediction = self.model.predict(feature_array)
        vehicle_type = self.label_encoder.inverse_transform(prediction)[0]

        logger.info(
            f"Predicted vehicle: {vehicle_type} | "
            f"Features: dist={features['total_distance_km']:.0f}km, "
            f"weight={features['total_shipment_weight']:.0f}kg, "
            f"stops={features['stops_count']}"
        )
        return vehicle_type

    def predict_with_confidence(self, features: dict) -> dict:
        """
        Predict vehicle type with class probabilities.

        Args:
            features: Feature dict

        Returns:
            Dict with 'prediction', 'confidence', and 'probabilities'
        """
        if self.model is None:
            vehicle = self._rule_based_fallback(features)
            return {
                "prediction": vehicle,
                "confidence": 1.0,
                "probabilities": {vehicle: 1.0},
                "method": "rule_based",
            }

        feature_array = np.array([features_to_array(features)])
        prediction = self.model.predict(feature_array)
        probabilities = self.model.predict_proba(feature_array)[0]

        vehicle_type = self.label_encoder.inverse_transform(prediction)[0]
        prob_dict = {
            cls: round(float(prob), 4)
            for cls, prob in zip(self.label_encoder.classes_, probabilities)
        }
        confidence = float(max(probabilities))

        return {
            "prediction": vehicle_type,
            "confidence": round(confidence, 4),
            "probabilities": prob_dict,
            "method": "random_forest",
        }

    def _rule_based_fallback(self, features: dict) -> str:
        """
        Simple rule-based vehicle assignment fallback.

        Used when ML model is unavailable.

        Args:
            features: Feature dict

        Returns:
            Vehicle type string
        """
        dist = features.get("total_distance_km", 0)
        weight = features.get("total_shipment_weight", 0)
        traffic = features.get("avg_traffic_multiplier", 1.0)

        if weight <= 20 and dist <= 50:
            return "Bike"
        elif weight <= 500 and dist <= 300 and traffic <= 1.25:
            return "Electric Van"
        elif weight <= 1500:
            return "Diesel Van"
        else:
            return "Truck"
