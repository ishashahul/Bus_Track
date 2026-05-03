"""
Time feature extraction — hour, day-of-week, peak detection, weekend flag.
"""
import pandas as pd


def extract_time_features(df: pd.DataFrame) -> pd.DataFrame:
    """
    Extract temporal features from the timestamp column.

    Added columns:
        - hour: 0-23
        - day_of_week: 0=Monday, 6=Sunday
        - is_peak: 1 if during rush hours (7-9 AM, 5-7 PM)
        - is_weekend: 1 if Saturday or Sunday
        - time_bin: categorized time period (dawn/morning/midday/afternoon/evening/night)
    """
    if "timestamp" in df.columns:
        ts = pd.to_datetime(df["timestamp"])
        df["hour"] = ts.dt.hour
        df["day_of_week"] = ts.dt.dayofweek
    else:
        # Use defaults if no timestamp
        if "hour" not in df.columns:
            df["hour"] = 12
        if "day_of_week" not in df.columns:
            df["day_of_week"] = 2  # Wednesday

    # Peak hours: 7-9 AM and 5-7 PM
    df["is_peak"] = df["hour"].apply(lambda h: 1 if h in [7, 8, 9, 17, 18, 19] else 0)

    # Weekend flag
    df["is_weekend"] = df["day_of_week"].apply(lambda d: 1 if d >= 5 else 0)

    # Time bins for additional granularity
    def _time_bin(hour: int) -> str:
        if 5 <= hour < 7:
            return "dawn"
        elif 7 <= hour < 10:
            return "morning_peak"
        elif 10 <= hour < 13:
            return "midday"
        elif 13 <= hour < 16:
            return "afternoon"
        elif 16 <= hour < 20:
            return "evening_peak"
        else:
            return "night"

    df["time_bin"] = df["hour"].apply(_time_bin)

    return df
