import 'dart:math';

/// Maps service — OpenStreetMap integration utilities.
class MapsService {
  /// OpenStreetMap tile URL template
  static const String tileUrl = 'https://tile.openstreetmap.org/{z}/{x}/{y}.png';

  /// Attribution required by OSM
  static const String attribution = '© OpenStreetMap contributors';

  /// Calculate distance between two coordinates in km (Haversine formula).
  static double distanceKm(double lat1, double lng1, double lat2, double lng2) {
    const R = 6371.0;
    final dLat = _toRad(lat2 - lat1);
    final dLng = _toRad(lng2 - lng1);
    final a = sin(dLat / 2) * sin(dLat / 2) +
        cos(_toRad(lat1)) * cos(_toRad(lat2)) * sin(dLng / 2) * sin(dLng / 2);
    final c = 2 * atan2(sqrt(a), sqrt(1 - a));
    return R * c;
  }

  /// Format distance for display.
  static String formatDistance(double km) {
    if (km < 1.0) {
      return '${(km * 1000).round()} m';
    }
    return '${km.toStringAsFixed(1)} km';
  }

  /// Clamp a coordinate within valid lat/lng ranges.
  static double clampLat(double lat) => lat.clamp(-90.0, 90.0);
  static double clampLng(double lng) => lng.clamp(-180.0, 180.0);

  static double _toRad(double deg) => deg * pi / 180.0;
}
