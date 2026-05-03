/// GPS location data model for the driver app.
class BusLocation {
  final double latitude;
  final double longitude;
  final double? speed;     // km/h
  final double? heading;   // degrees
  final DateTime timestamp;

  BusLocation({
    required this.latitude,
    required this.longitude,
    this.speed,
    this.heading,
    required this.timestamp,
  });

  Map<String, dynamic> toJson() => {
    'lat': latitude,
    'lng': longitude,
    'speed': speed,
    'heading': heading,
    'timestamp': timestamp.toIso8601String(),
  };
}
