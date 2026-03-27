# 🌿 GreenFleetSim – Sustainable Fleet Optimization Platform

> AI-powered logistics optimization engine for India using Hybrid ACO + 2-Opt Local Search with sustainability-aware scoring.

---

## 🏗️ Architecture

```
GreenFleetSim/
├── config/
│   └── settings.py              # All configurable parameters
├── routing_engine/
│   ├── distance_matrix.py       # Haversine + Google Directions
│   ├── traffic_model.py         # Per-edge traffic multipliers
│   ├── sustainability_penalty.py # CO₂, fuel cost, scoring
│   ├── aco_core.py              # Improved ACO (elitist, adaptive)
│   ├── local_search.py          # 2-Opt, Or-Opt, crossing removal
│   └── vrp_solver.py            # Main orchestrator pipeline
├── data_pipeline/
│   ├── csv_loader.py            # Kaggle CSV parser
│   ├── geocoder.py              # 60+ Indian cities DB + Google API
│   └── india_validator.py       # Bounding box validation
├── ml_model/
│   ├── features.py              # Feature extraction
│   ├── model_trainer.py         # Synthetic data + RandomForest
│   └── predictor.py             # Vehicle type prediction
├── api/
│   ├── app.py                   # FastAPI application
│   ├── routes.py                # API endpoints
│   └── schemas.py               # Pydantic models
├── frontend/
│   ├── index.html               # SPA dashboard
│   ├── css/styles.css           # Dark glassmorphism theme
│   └── js/app.js                # Map + metrics rendering
├── tests/                       # Unit + integration tests
├── sample_data/                 # Sample shipment CSVs
└── requirements.txt
```

## 🚀 Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Run the server
python -m api.app

# Open browser
# http://localhost:8000
```

## 🔬 Optimization Pipeline

1. **Nearest Neighbor** → Initial solution
2. **Improved ACO** → Ant Colony Optimization with elitist ants + adaptive evaporation
3. **2-Opt Local Search** → Edge crossing removal + route refinement
4. **ML Vehicle Prediction** → RandomForest classifier assigns optimal vehicle
5. **Sustainability Scoring** → CO₂, fuel cost, and score (0–100)

## 📊 Objective Function

```
Minimize: α·Distance + β·TrafficAdjDist + γ·FuelCost + δ·CO₂
Where: α=0.4, β=0.2, γ=0.2, δ=0.2 (configurable)
```

## 🧪 Testing

```bash
python tests/test_distance_matrix.py
python tests/test_aco.py
python tests/test_integration.py
python tests/test_performance.py
```

## 🇮🇳 India-Only Enforcement

- Bounding box: lat [6.5°, 37.5°], lon [68.0°, 97.5°]
- Built-in geocoder: 60+ major Indian cities
- Non-Indian cities are automatically rejected

## 🌱 Vehicle Types

| Vehicle | Emission (kg/km) | Mileage | Max Load |
|---------|:-:|:-:|:-:|
| Bike | 0.03 | 40 km/l | 20 kg |
| Electric Van | 0.01 | 6 km/kWh | 500 kg |
| Diesel Van | 0.15 | 12 km/l | 1500 kg |
| Truck | 0.25 | 5 km/l | 10000 kg |
