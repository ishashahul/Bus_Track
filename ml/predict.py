"""
ETA Prediction API — loads the trained model and predicts ETA for a bus.
Called by the Celery ETA task.
"""
import json
import logging
import os

import joblib
import numpy as np
import pandas as pd

logger = logging.getLogger("ml_predict")

MODEL_PATH = os.getenv(
    "ML_MODEL_PATH",
    os.path.join(os.path.dirname(__file__), "models", "xgboost_eta.pkl"),
)
STOP_MAPPING_PATH = os.path.join(os.path.dirname(__file__), "data", "stop_mapping.json")

# Lazy-loaded model
_model = None
_stop_mapping = None


def _load_model():
    """Load the trained XGBoost model."""
    global _model
    if _model is None:
        if not os.path.exists(MODEL_PATH):
            raise FileNotFoundError(f"Model not found at {MODEL_PATH}. Run ml/train.py first.")
        _model = joblib.load(MODEL_PATH)
        logger.info(f"✅ ML model loaded from {MODEL_PATH}")
    return _model


def _load_stop_mapping():
    """Load stop mapping data."""
    global _stop_mapping
    if _stop_mapping is None:
        if os.path.exists(STOP_MAPPING_PATH):
            with open(STOP_MAPPING_PATH) as f:
                _stop_mapping = json.load(f)
        else:
            _stop_mapping = {}
    return _stop_mapping


def predict_eta(
    bus_id: str,
    latitude: float,
    longitude: float,
    route_id: int,
    speed: float | None = None,
) -> list[dict]:
    """
    Predict ETA for a bus at upcoming stops on its route.

    Returns a list of ETA predictions, one per upcoming stop.
    """
    import math
    from datetime import datetime, timedelta, timezone

    model = _load_model()
    stop_mapping = _load_stop_mapping()

    # Get stops for this route
    route_stops = stop_mapping.get(str(route_id), [])
    if not route_stops:
        logger.warning(f"No stop mapping for route {route_id}")
        return []

    now = datetime.now(timezone.utc)
    hour = now.hour
    day_of_week = now.weekday()
    is_peak = 1 if hour in [7, 8, 9, 17, 18, 19] else 0
    is_weekend = 1 if day_of_week >= 5 else 0
    current_speed = speed if speed and speed > 0 else 20.0

    etas = []
    cumulative_time = 0.0

    for stop in route_stops:
        # Calculate distance to stop (Haversine)
        d_lat = math.radians(stop["latitude"] - latitude)
        d_lng = math.radians(stop["longitude"] - longitude)
        a = (
            math.sin(d_lat / 2) ** 2
            + math.cos(math.radians(latitude))
            * math.cos(math.radians(stop["latitude"]))
            * math.sin(d_lng / 2) ** 2
        )
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        distance_km = 6371 * c

        # Build feature vector
        features = pd.DataFrame([{
            "distance_km": distance_km,
            "speed_kmh": current_speed,
            "hour": hour,
            "day_of_week": day_of_week,
            "is_peak": is_peak,
            "is_weekend": is_weekend,
            "traffic_factor": 1.3 if is_peak else 1.0,
            "historical_avg_minutes": stop.get("avg_travel_minutes", 5.0),
            "stop_dwell_seconds": stop.get("avg_dwell_seconds", 30),
            "stops_remaining": len(route_stops) - route_stops.index(stop),
        }])

        try:
            predicted_minutes = float(model.predict(features)[0])
            predicted_minutes = max(0.5, predicted_minutes)  # Floor at 30 seconds
        except Exception as e:
            logger.error(f"Prediction error for stop {stop['name']}: {e}")
            predicted_minutes = (distance_km / current_speed) * 60

        cumulative_time += predicted_minutes
        eta_arrival = now + timedelta(minutes=cumulative_time)

        etas.append({
            "bus_id": bus_id,
            "stop_id": stop["id"],
            "stop_name": stop["name"],
            "eta_minutes": round(cumulative_time, 1),
            "eta_arrival": eta_arrival.isoformat(),
            "confidence": min(0.95, max(0.3, 1.0 - (distance_km * 0.02))),
            "distance_km": round(distance_km, 2),
        })

    return etas
