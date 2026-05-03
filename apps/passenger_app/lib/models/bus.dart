/// Bus data model — represents a live bus position received via WebSocket.
class BusData {
  final String busId;
  final String busNumber;
  final double latitude;
  final double longitude;
  final double? speed;
  final double? heading;
  final dynamic routeId;
  final String? routeName;
  final DateTime timestamp;

  BusData({
    required this.busId,
    required this.busNumber,
    required this.latitude,
    required this.longitude,
    this.speed,
    this.heading,
    this.routeId,
    this.routeName,
    required this.timestamp,
  });

  factory BusData.fromJson(Map<String, dynamic> json) {
    return BusData(
      busId: json['bus_id'] ?? '',
      busNumber: json['bus_number'] ?? json['bus_id'] ?? '',
      latitude: (json['latitude'] as num).toDouble(),
      longitude: (json['longitude'] as num).toDouble(),
      speed: json['speed'] != null ? (json['speed'] as num).toDouble() : null,
      heading: json['heading'] != null ? (json['heading'] as num).toDouble() : null,
      routeId: json['route_id'],
      routeName: json['route_name'],
      timestamp: DateTime.tryParse(json['timestamp'] ?? '') ?? DateTime.now(),
    );
  }
}
