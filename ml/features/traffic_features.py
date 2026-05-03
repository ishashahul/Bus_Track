"""
Traffic feature extraction — estimates traffic conditions from time-of-day heuristics.
"""
import pandas as pd


def extract_traffic_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add traffic-related features based on time-of-day patterns.

    Traffic factor:
        - 1.0: Free flow (night, mid-day)
        - 1.3: Moderate (pre-peak, post-peak)
        - 1.6: Heavy (morning peak 8-9 AM)
        - 1.5: Heavy (evening peak 5-7 PM)
        - 0.9: Light (late night, early morning)
    """
    if "hour" not in df.columns:
        if "timestamp" in df.columns:
            df["hour"] = pd.to_datetime(df["timestamp"]).dt.hour
        else:
            df["hour"] = 12  # Default

    def _traffic_factor(hour: int) -> float:
        if hour in [8, 9]:
            return 1.6  # Morning rush
        elif hour in [17, 18, 19]:
            return 1.5  # Evening rush
        elif hour in [7, 10, 16, 20]:
            return 1.3  # Pre/post peak
        elif hour in [0, 1, 2, 3, 4, 5]:
            return 0.9  # Late night
        else:
            return 1.0  # Normal

    df["traffic_factor"] = df["hour"].apply(_traffic_factor)

    return df
