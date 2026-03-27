"""
GreenFleetSim – Configuration Settings
========================================
All tunable parameters for the optimization engine.
Modify values here to adjust system behavior without touching core logic.
"""


# ═══════════════════════════════════════════════════════════════
# OBJECTIVE FUNCTION WEIGHTS
# Minimize: α(Distance) + β(Traffic Adj Distance) + γ(Fuel Cost) + δ(CO₂)
# ═══════════════════════════════════════════════════════════════
OBJECTIVE_WEIGHTS = {
    "alpha_distance": 0.4,
    "beta_traffic": 0.2,
    "gamma_fuel": 0.2,
    "delta_co2": 0.2,
}


# ═══════════════════════════════════════════════════════════════
# ANT COLONY OPTIMIZATION PARAMETERS
# ═══════════════════════════════════════════════════════════════
ACO_PARAMS = {
    "num_ants": 30,
    "max_iterations": 150,
    "alpha": 1.0,               # pheromone influence
    "beta": 3.0,                # heuristic (distance) influence
    "evaporation_rate": 0.5,    # initial evaporation rate
    "evaporation_decay": 0.995, # decay applied per iteration
    "min_evaporation": 0.1,     # minimum evaporation rate
    "Q": 100.0,                 # pheromone deposit constant
    "elitist_weight": 2.0,      # extra pheromone for best-so-far ant
    "stagnation_limit": 25,     # early stop after N iterations with no improvement
}


# ═══════════════════════════════════════════════════════════════
# TRAFFIC MODEL
# ═══════════════════════════════════════════════════════════════
TRAFFIC_MULTIPLIERS = {
    "low": 1.0,
    "medium": 1.2,
    "high": 1.5,
}

DEFAULT_TRAFFIC_LEVEL = "medium"


# ═══════════════════════════════════════════════════════════════
# VEHICLE SPECIFICATIONS (BS6 India Norms)
# ═══════════════════════════════════════════════════════════════
VEHICLE_SPECS = {
    "Bike": {
        "emission_factor_kg_per_km": 0.03,
        "mileage_km_per_liter": 40.0,
        "fuel_price_inr_per_liter": 105.0,
        "max_load_kg": 20,
        "fuel_type": "Petrol",
    },
    "Electric Van": {
        "emission_factor_kg_per_km": 0.01,
        "mileage_km_per_liter": 6.0,   # km per kWh equivalent
        "fuel_price_inr_per_liter": 8.0, # ₹ per kWh
        "max_load_kg": 500,
        "fuel_type": "Electric",
    },
    "Diesel Van": {
        "emission_factor_kg_per_km": 0.15,
        "mileage_km_per_liter": 12.0,
        "fuel_price_inr_per_liter": 92.0,
        "max_load_kg": 1500,
        "fuel_type": "Diesel",
    },
    "Truck": {
        "emission_factor_kg_per_km": 0.25,
        "mileage_km_per_liter": 5.0,
        "fuel_price_inr_per_liter": 92.0,
        "max_load_kg": 10000,
        "fuel_type": "Diesel",
    },
}


# ═══════════════════════════════════════════════════════════════
# INDIA GEOGRAPHIC BOUNDARIES
# ═══════════════════════════════════════════════════════════════
INDIA_BOUNDING_BOX = {
    "lat_min": 6.5,
    "lat_max": 37.5,
    "lon_min": 68.0,
    "lon_max": 97.5,
}


# ═══════════════════════════════════════════════════════════════
# GOOGLE API (Optional – fallback dictionary included)
# ═══════════════════════════════════════════════════════════════
GOOGLE_API_KEY = ""  # Set your API key here for live geocoding/directions
USE_GOOGLE_DIRECTIONS = False  # Use Google Directions for road distances
USE_GOOGLE_GEOCODING = False   # Use Google Geocoding API for city lookup


# ═══════════════════════════════════════════════════════════════
# SUSTAINABILITY SCORING
# ═══════════════════════════════════════════════════════════════
SUSTAINABILITY_THRESHOLDS = {
    "excellent": {"max_co2_per_km": 0.02, "score_range": (90, 100)},
    "good":      {"max_co2_per_km": 0.05, "score_range": (70, 89)},
    "average":   {"max_co2_per_km": 0.15, "score_range": (40, 69)},
    "poor":      {"max_co2_per_km": 0.25, "score_range": (10, 39)},
    "critical":  {"max_co2_per_km": 1.00, "score_range": (0, 9)},
}


# ═══════════════════════════════════════════════════════════════
# PERFORMANCE
# ═══════════════════════════════════════════════════════════════
MAX_CITIES = 100
OPTIMIZATION_TIMEOUT_SECONDS = 10
ENABLE_PARALLEL_ANTS = True
MAX_WORKERS = 4


# ═══════════════════════════════════════════════════════════════
# API
# ═══════════════════════════════════════════════════════════════
API_HOST = "0.0.0.0"
API_PORT = 8000
CORS_ORIGINS = ["*"]
