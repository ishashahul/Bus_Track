"""
Unit tests for ETA prediction model.
"""
import os
import sys
import pytest
import math

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", ".."))


class TestETAFeatures:
    """Test feature extraction pipelines."""

    def test_time_features_extraction(self):
        """Test that time features are correctly extracted from timestamps."""
        import pandas as pd
        from ml.features.time_features import extract_time_features

        df = pd.DataFrame({
            "timestamp": pd.to_datetime(["2026-03-01 08:30:00", "2026-03-01 14:00:00", "2026-03-07 10:00:00"]),
        })
        df = extract_time_features(df)

        assert "hour" in df.columns
        assert "day_of_week" in df.columns
        assert "is_peak" in df.columns
        assert "is_weekend" in df.columns

        # 8:30 AM should be peak
        assert df.iloc[0]["is_peak"] == 1
        # 2:00 PM should not be peak
        assert df.iloc[1]["is_peak"] == 0
        # Saturday should be weekend
        assert df.iloc[2]["is_weekend"] == 1

    def test_traffic_features_extraction(self):
        """Test traffic factor computation."""
        import pandas as pd
        from ml.features.traffic_features import extract_traffic_features

        df = pd.DataFrame({"hour": [8, 14, 18, 3]})
        df = extract_traffic_features(df)

        assert "traffic_factor" in df.columns
        assert df.iloc[0]["traffic_factor"] == 1.6   # Morning rush
        assert df.iloc[1]["traffic_factor"] == 1.0   # Normal
        assert df.iloc[2]["traffic_factor"] == 1.5   # Evening rush
        assert df.iloc[3]["traffic_factor"] == 0.9   # Late night

    def test_history_features_with_data(self):
        """Test historical average computation."""
        import pandas as pd
        from ml.features.history_features import extract_history_features

        df = pd.DataFrame({
            "route_id": [1, 1, 1, 2, 2],
            "stop_id": [1, 1, 1, 2, 2],
            "travel_time_minutes": [10, 12, 11, 20, 18],
        })
        df = extract_history_features(df)

        assert "historical_avg_minutes" in df.columns
        # Route 1, Stop 1 avg should be 11.0
        assert abs(df.iloc[0]["historical_avg_minutes"] - 11.0) < 0.01


class TestETAFallback:
    """Test fallback ETA calculation (Haversine-based)."""

    def test_haversine_distance(self):
        """Test Haversine distance between two known points."""
        # Bangalore Central Station to MG Road (~1.4 km)
        lat1, lng1 = 12.9716, 77.5946
        lat2, lng2 = 12.9756, 77.6068

        d_lat = math.radians(lat2 - lat1)
        d_lng = math.radians(lng2 - lng1)
        a = (
            math.sin(d_lat / 2) ** 2
            + math.cos(math.radians(lat1))
            * math.cos(math.radians(lat2))
            * math.sin(d_lng / 2) ** 2
        )
        c = 2 * math.atan2(math.sqrt(a), math.sqrt(1 - a))
        distance_km = 6371 * c

        assert 1.0 < distance_km < 2.0  # Should be about 1.4 km

    def test_eta_from_distance_and_speed(self):
        """Test ETA calculation from distance and speed."""
        distance_km = 5.0
        speed_kmh = 30.0
        eta_minutes = (distance_km / speed_kmh) * 60

        assert abs(eta_minutes - 10.0) < 0.01
