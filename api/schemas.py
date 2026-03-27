"""
GreenFleetSim – API Schemas
==============================
Pydantic models for request/response validation.
"""

from pydantic import BaseModel, Field
from typing import Optional


# ═══════════════════════════════════════════════════════════════
# REQUEST MODELS
# ═══════════════════════════════════════════════════════════════

class CityInput(BaseModel):
    """Single city input for manual optimization."""
    name: str = Field(..., description="City name (Indian city)")
    lat: Optional[float] = Field(None, description="Latitude (auto-geocoded if omitted)")
    lon: Optional[float] = Field(None, description="Longitude (auto-geocoded if omitted)")


class ManualOptimizeRequest(BaseModel):
    """Request body for manual (non-CSV) optimization."""
    cities: list[str] = Field(
        ...,
        description="List of Indian city names",
        min_length=2,
        examples=[["Mumbai", "Delhi", "Bangalore", "Chennai"]],
    )
    vehicle_type: Optional[str] = Field(
        "Diesel Van",
        description="Vehicle type: Bike, Electric Van, Diesel Van, Truck",
    )
    use_ml_prediction: Optional[bool] = Field(
        True,
        description="Use ML model to predict optimal vehicle",
    )
    shipment_weight: Optional[float] = Field(
        100.0,
        description="Total shipment weight in kg",
    )
    traffic_level: Optional[str] = Field(
        "medium",
        description="Default traffic level: low, medium, high",
    )


# ═══════════════════════════════════════════════════════════════
# RESPONSE MODELS
# ═══════════════════════════════════════════════════════════════

class RouteCoordinate(BaseModel):
    """Single coordinate in the optimized route."""
    name: str
    lat: float
    lon: float


class OptimizationStats(BaseModel):
    """Optimization algorithm statistics."""
    aco_iterations: Optional[int] = None
    aco_best_cost: Optional[float] = None
    local_search_improvement_pct: Optional[float] = None
    total_time_seconds: Optional[float] = None
    cities_count: Optional[int] = None
    method: Optional[str] = None


class OptimizationResult(BaseModel):
    """Full optimization result (frontend-ready)."""
    status: str = Field(..., description="'success' or 'fallback'")
    optimized_route: list[str] = Field(..., description="Ordered city names")
    total_distance_km: float
    traffic_adjusted_distance: float
    fuel_cost_inr: float
    co2_emissions_kg: float
    sustainability_score: int = Field(..., ge=0, le=100)
    assigned_vehicle: str
    objective_value: float
    optimization_stats: OptimizationStats
    route_coordinates: list[RouteCoordinate]
    warning: Optional[str] = None
    ml_prediction: Optional[bool] = None
    csv_summary: Optional[dict] = None


class ErrorResponse(BaseModel):
    """Error response."""
    status: str = "error"
    message: str
    details: Optional[dict] = None


class HealthResponse(BaseModel):
    """Health check response."""
    status: str = "healthy"
    version: str = "1.0.0"
    service: str = "GreenFleetSim"
    modules: dict
