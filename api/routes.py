"""
GreenFleetSim – API Routes
=============================
FastAPI endpoints for fleet optimization.
"""

import logging
import time
from fastapi import APIRouter, UploadFile, File, HTTPException

import sys, os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from api.schemas import (
    ManualOptimizeRequest,
    OptimizationResult,
    ErrorResponse,
    HealthResponse,
)
from data_pipeline.csv_loader import CSVLoader
from data_pipeline.geocoder import Geocoder
from data_pipeline.india_validator import IndiaValidator
from routing_engine.vrp_solver import VRPSolver
from ml_model.predictor import VehiclePredictor

logger = logging.getLogger(__name__)
router = APIRouter()

# Initialize shared services
geocoder = Geocoder()
validator = IndiaValidator()
predictor = VehiclePredictor()


@router.get("/health", response_model=HealthResponse)
async def health_check():
    """System health check endpoint."""
    return HealthResponse(
        status="healthy",
        version="1.0.0",
        service="GreenFleetSim – Sustainable Fleet Optimization",
        modules={
            "routing_engine": "active",
            "data_pipeline": "active",
            "ml_model": "active" if predictor.model is not None else "loading",
            "geocoder_cities": len(geocoder.get_available_cities()),
        },
    )


@router.post("/optimize")
async def optimize_from_csv(file: UploadFile = File(...)):
    """
    Upload a CSV file and run full optimization pipeline.

    Expected CSV columns:
    - origin_city, destination_city, shipment_weight, traffic_level, delivery_priority

    Returns optimized route with metrics.
    """
    start_time = time.time()

    try:
        # ── Step 1: Load CSV ──────────────────────────────────
        content = await file.read()
        loader = CSVLoader()
        df = loader.load_csv(content)
        csv_summary = loader.get_summary(df)

        logger.info(f"CSV loaded: {csv_summary['total_shipments']} shipments")

        # ── Step 2: Extract and geocode cities ────────────────
        city_names = loader.extract_unique_cities(df)
        if len(city_names) < 2:
            raise HTTPException(
                status_code=400,
                detail="CSV must contain at least 2 unique cities",
            )

        cities, failed = geocoder.geocode_many(city_names)
        if not cities or len(cities) < 2:
            raise HTTPException(
                status_code=400,
                detail=f"Could not geocode enough cities. Failed: {failed}",
            )

        # ── Step 3: Validate India-only ───────────────────────
        valid_cities, errors = validator.validate_cities(cities)
        if len(valid_cities) < 2:
            raise HTTPException(
                status_code=400,
                detail=f"Not enough valid Indian cities. Errors: {errors}",
            )

        # ── Step 4: Extract shipments ─────────────────────────
        shipments = loader.extract_shipments(df)
        total_weight = sum(s["shipment_weight"] for s in shipments)

        # ── Step 5: Run VRP optimization ──────────────────────
        solver = VRPSolver(
            cities=valid_cities,
            shipments=shipments,
            vehicle_type="Diesel Van",
        )
        result = solver.solve_with_ml_prediction(predictor)

        # Add CSV summary and ML prediction details
        result["csv_summary"] = csv_summary
        ml_pred = predictor.predict_with_confidence({
            "total_distance_km": result["total_distance_km"],
            "avg_traffic_multiplier": (
                result["traffic_adjusted_distance"] / result["total_distance_km"]
                if result["total_distance_km"] > 0 else 1.0
            ),
            "total_shipment_weight": total_weight,
            "stops_count": len(valid_cities),
        })
        result["ml_confidence"] = ml_pred["confidence"]
        result["ml_probabilities"] = ml_pred["probabilities"]

        elapsed = time.time() - start_time
        result["optimization_stats"]["total_time_seconds"] = round(elapsed, 3)

        logger.info(f"Optimization complete in {elapsed:.3f}s")
        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Optimization error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.post("/optimize-manual")
async def optimize_manual(request: ManualOptimizeRequest):
    """
    Run optimization from a manual city list.

    Accepts city names directly (no CSV upload needed).
    """
    start_time = time.time()

    try:
        # Geocode cities
        cities, failed = geocoder.geocode_many(request.cities)
        if failed:
            logger.warning(f"Failed to geocode: {failed}")

        if len(cities) < 2:
            raise HTTPException(
                status_code=400,
                detail=f"Need at least 2 valid Indian cities. Failed: {failed}",
            )

        # Validate India-only
        valid_cities, errors = validator.validate_cities(cities)
        if len(valid_cities) < 2:
            raise HTTPException(
                status_code=400,
                detail=f"Not enough valid Indian cities. Errors: {errors}",
            )

        # Build synthetic shipments
        shipments = [
            {
                "origin_city": valid_cities[i]["name"],
                "destination_city": valid_cities[(i + 1) % len(valid_cities)]["name"],
                "shipment_weight": request.shipment_weight / len(valid_cities),
                "traffic_level": request.traffic_level,
                "delivery_priority": "medium",
            }
            for i in range(len(valid_cities))
        ]

        # Run solver
        solver = VRPSolver(
            cities=valid_cities,
            shipments=shipments,
            vehicle_type=request.vehicle_type,
        )

        if request.use_ml_prediction:
            result = solver.solve_with_ml_prediction(predictor)
        else:
            result = solver.solve()

        elapsed = time.time() - start_time
        result["optimization_stats"]["total_time_seconds"] = round(elapsed, 3)

        return result

    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Manual optimization error: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@router.get("/cities")
async def list_available_cities():
    """List all cities available in the built-in geocoder database."""
    return {
        "cities": geocoder.get_available_cities(),
        "count": len(geocoder.get_available_cities()),
    }
