"""
History feature extraction — historical average travel times between stops.
"""
import pandas as pd


def extract_history_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Compute historical averages from past trip data.

    Added columns:
        - historical_avg_minutes: average travel time for this stop pair
        - historical_std_minutes: standard deviation of travel time
    """
    if "travel_time_minutes" not in df.columns:
        return df

    # Group by route + stop to compute historical averages
    if "route_id" in df.columns and "stop_id" in df.columns:
        historical = (
            df.groupby(["route_id", "stop_id"])["travel_time_minutes"]
            .agg(["mean", "std"])
            .reset_index()
        )
        historical.columns = [
            "route_id",
            "stop_id",
            "historical_avg_minutes",
            "historical_std_minutes",
        ]
        historical["historical_std_minutes"] = historical["historical_std_minutes"].fillna(0)

        # Merge back
        df = df.merge(historical, on=["route_id", "stop_id"], how="left")
    else:
        # Fallback: use overall average
        df["historical_avg_minutes"] = df["travel_time_minutes"].expanding().mean()
        df["historical_std_minutes"] = df["travel_time_minutes"].expanding().std().fillna(0)

    return df
