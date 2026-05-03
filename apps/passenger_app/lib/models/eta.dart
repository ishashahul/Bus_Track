/// ETA data model — predicted arrival time at a stop.
class EtaData {
  final String busId;
  final int stopId;
  final String stopName;
  final double etaMinutes;
  final DateTime etaArrival;
  final double? confidence;
  final double? distanceKm;

  EtaData({
    required this.busId,
    required this.stopId,
    required this.stopName,
    required this.etaMinutes,
    required this.etaArrival,
    this.confidence,
    this.distanceKm,
  });

  factory EtaData.fromJson(Map<String, dynamic> json) {
    return EtaData(
      busId: json['bus_id'] ?? '',
      stopId: json['stop_id'] ?? 0,
      stopName: json['stop_name'] ?? '',
      etaMinutes: (json['eta_minutes'] as num).toDouble(),
      etaArrival: DateTime.parse(json['eta_arrival']),
      confidence: json['confidence'] != null ? (json['confidence'] as num).toDouble() : null,
      distanceKm: json['distance_km'] != null ? (json['distance_km'] as num).toDouble() : null,
    );
  }

  String get formattedEta {
    if (etaMinutes < 1) return 'Arriving';
    if (etaMinutes < 60) return '${etaMinutes.round()} min';
    final hours = (etaMinutes / 60).floor();
    final mins = (etaMinutes % 60).round();
    return '${hours}h ${mins}m';
  }
}
