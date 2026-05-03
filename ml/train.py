"""
ETA Model Training — trains an XGBoost regressor on historical trip data.
Features: distance, time-of-day, day-of-week, speed, traffic, historical averages.
Target: travel time in minutes to next stop.

Usage: python ml/train.py
"""
import os
import sys
import logging
import joblib
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from xgboost import XGBRegressor

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

from ml.features.time_features import extract_time_features
from ml.features.traffic_features import extract_traffic_features
from ml.features.history_features import extract_history_features

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("ml_trainer")

MODEL_PATH = os.path.join(os.path.dirname(__file__), "models", "xgboost_eta.pkl")
DATA_PATH = os.path.join(os.path.dirname(__file__), "data", "historical_trips.csv")


def load_data() -> pd.DataFrame:
    """Load and validate historical trip data."""
    logger.info(f"📂 Loading data from {DATA_PATH}")
    df = pd.read_csv(DATA_PATH, parse_dates=["timestamp"])
    logger.info(f"   Loaded {len(df)} records with columns: {list(df.columns)}")
    return df


def engineer_features(df: pd.DataFrame) -> pd.DataFrame:
    """Apply all feature engineering pipelines."""
    logger.info("⚙️  Engineering features...")

    # Time features
    df = extract_time_features(df)

    # Traffic features
    df = extract_traffic_features(df)

    # Historical average features
    df = extract_history_features(df)

    logger.info(f"   Final feature set: {list(df.columns)}")
    return df


def train_model(df: pd.DataFrame) -> XGBRegressor:
    """Train the XGBoost ETA model."""

    # Define feature columns
    feature_cols = [
        "distance_km",
        "speed_kmh",
        "hour",
        "day_of_week",
        "is_peak",
        "is_weekend",
        "traffic_factor",
        "historical_avg_minutes",
        "stop_dwell_seconds",
        "stops_remaining",
    ]

    # Filter to available columns
    available_cols = [c for c in feature_cols if c in df.columns]
    target_col = "travel_time_minutes"

    logger.info(f"🎯 Training with features: {available_cols}")
    logger.info(f"   Target: {target_col}")

    X = df[available_cols].fillna(0)
    y = df[target_col]

    # Split
    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42
    )

    # Train XGBoost
    model = XGBRegressor(
        n_estimators=200,
        max_depth=6,
        learning_rate=0.1,
        subsample=0.8,
        colsample_bytree=0.8,
        random_state=42,
        n_jobs=-1,
    )

    model.fit(
        X_train, y_train,
        eval_set=[(X_test, y_test)],
        verbose=False,
    )

    # Evaluate
    y_pred = model.predict(X_test)
    mae = mean_absolute_error(y_test, y_pred)
    rmse = np.sqrt(mean_squared_error(y_test, y_pred))
    r2 = r2_score(y_test, y_pred)

    logger.info(f"📊 Model performance:")
    logger.info(f"   MAE:  {mae:.2f} minutes")
    logger.info(f"   RMSE: {rmse:.2f} minutes")
    logger.info(f"   R²:   {r2:.4f}")

    # Feature importance
    importance = dict(zip(available_cols, model.feature_importances_))
    sorted_imp = sorted(importance.items(), key=lambda x: x[1], reverse=True)
    logger.info("   Feature importance:")
    for feat, imp in sorted_imp:
        logger.info(f"     {feat}: {imp:.4f}")

    return model


def save_model(model: XGBRegressor):
    """Save trained model to disk."""
    os.makedirs(os.path.dirname(MODEL_PATH), exist_ok=True)
    joblib.dump(model, MODEL_PATH)
    logger.info(f"💾 Model saved to {MODEL_PATH}")


if __name__ == "__main__":
    df = load_data()
    df = engineer_features(df)
    model = train_model(df)
    save_model(model)
    logger.info("✅ Training complete!")
