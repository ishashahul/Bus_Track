import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import '../services/gps_service.dart';
import '../services/mqtt_service.dart';
import '../services/auth_service.dart';
import '../services/driver_api_service.dart';
import '../models/location.dart';

class TripScreen extends StatefulWidget {
  const TripScreen({super.key});

  @override
  State<TripScreen> createState() => _TripScreenState();
}

class _TripScreenState extends State<TripScreen> {
  final GpsService _gpsService = GpsService();
  MqttService _mqttService = MqttService();
  bool _isTracking = false;
  bool _loading = true;
  BusLocation? _lastLocation;
  int _updateCount = 0;
  Map<String, dynamic>? _assignment;
  int? _activeTripId;
  String? _error;

  @override
  void initState() {
    super.initState();
    _initAssignment();
  }

  @override
  void dispose() {
    _stopTracking();
    _mqttService.disconnect();
    super.dispose();
  }

  Future<void> _initAssignment() async {
    final auth = context.read<AuthService>();
    final api = DriverApiService(auth);
    try {
      final assignment = await api.getAssignment();
      _mqttService = MqttService(busId: assignment['bus_number'] as String? ?? 'BT-001');
      await _mqttService.connect();
      if (!mounted) return;
      setState(() {
        _assignment = assignment;
        _loading = false;
      });
    } catch (_) {
      if (!mounted) return;
      setState(() {
        _error = 'No active assignment found. Contact admin.';
        _loading = false;
      });
    }
  }

  Future<void> _startTracking() async {
    final assignment = _assignment;
    if (assignment == null) return;
    final api = DriverApiService(context.read<AuthService>());
    try {
      final trip = await api.startTrip(
        busId: assignment['bus_id'] as int,
        routeId: assignment['route_id'] as int,
      );
      setState(() {
        _isTracking = true;
        _activeTripId = trip['id'] as int;
      });
    } catch (_) {
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Failed to start trip')),
      );
      return;
    }

    _gpsService.startTracking((location) {
      setState(() {
        _lastLocation = location;
        _updateCount++;
      });
      _mqttService.publishLocation(
        location,
        routeId: assignment['route_id'] as int,
        busNumber: assignment['bus_number'] as String,
        tripId: _activeTripId,
      );
    });
  }

  Future<void> _stopTracking() async {
    _gpsService.stopTracking();
    final tripId = _activeTripId;
    if (tripId != null) {
      try {
        await DriverApiService(context.read<AuthService>()).endTrip(tripId);
      } catch (_) {}
    }
    if (!mounted) return;
    setState(() {
      _isTracking = false;
      _activeTripId = null;
    });
  }

  Future<void> _reportSos() async {
    try {
      await DriverApiService(context.read<AuthService>()).sendSos(
        tripId: _activeTripId,
        busId: _assignment?['bus_id'] as int?,
        title: 'Driver SOS',
        description: 'Emergency help requested from driver app.',
      );
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('SOS alert sent')),
      );
    } catch (_) {}
  }

  Future<void> _reportBreakdown() async {
    try {
      await DriverApiService(context.read<AuthService>()).reportBreakdown(
        tripId: _activeTripId,
        busId: _assignment?['bus_id'] as int?,
        title: 'Bus breakdown',
        description: 'Vehicle issue reported by driver.',
      );
      if (!mounted) return;
      ScaffoldMessenger.of(context).showSnackBar(
        const SnackBar(content: Text('Breakdown report sent')),
      );
    } catch (_) {}
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: const Text('Active Trip')),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : _error != null
              ? Center(child: Text(_error!))
              : Padding(
        padding: const EdgeInsets.all(24),
        child: Column(
          children: [
            if (_assignment != null)
              Container(
                width: double.infinity,
                margin: const EdgeInsets.only(bottom: 16),
                padding: const EdgeInsets.all(14),
                decoration: BoxDecoration(
                  color: const Color(0xFF1E1E48),
                  borderRadius: BorderRadius.circular(12),
                ),
                child: Text(
                  'Bus ${_assignment!['bus_number']} • Route ${_assignment!['route_name']}',
                  style: const TextStyle(fontWeight: FontWeight.w600),
                ),
              ),
            // Status card
            Container(
              width: double.infinity,
              padding: const EdgeInsets.all(24),
              decoration: BoxDecoration(
                color: _isTracking ? const Color(0xFF34D399).withValues(alpha: 0.1) : const Color(0xFF1E1E48),
                borderRadius: BorderRadius.circular(16),
                border: Border.all(
                  color: _isTracking ? const Color(0xFF34D399) : Colors.white.withValues(alpha: 0.06),
                ),
              ),
              child: Column(
                children: [
                  Icon(
                    _isTracking ? Icons.gps_fixed : Icons.gps_off,
                    size: 48,
                    color: _isTracking ? const Color(0xFF34D399) : Colors.grey,
                  ),
                  const SizedBox(height: 12),
                  Text(
                    _isTracking ? 'Tracking Active' : 'GPS Idle',
                    style: TextStyle(
                      fontSize: 20,
                      fontWeight: FontWeight.bold,
                      color: _isTracking ? const Color(0xFF34D399) : Colors.grey,
                    ),
                  ),
                  if (_lastLocation != null) ...[
                    const SizedBox(height: 16),
                    Text('Lat: ${_lastLocation!.latitude.toStringAsFixed(6)}'),
                    Text('Lng: ${_lastLocation!.longitude.toStringAsFixed(6)}'),
                    Text('Speed: ${_lastLocation!.speed?.toStringAsFixed(1) ?? "—"} km/h'),
                    Text('Updates sent: $_updateCount'),
                  ],
                ],
              ),
            ),
            const Spacer(),
            Row(
              children: [
                Expanded(
                  child: OutlinedButton.icon(
                    onPressed: _reportSos,
                    icon: const Icon(Icons.sos, color: Colors.redAccent),
                    label: const Text('SOS'),
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: OutlinedButton.icon(
                    onPressed: _reportBreakdown,
                    icon: const Icon(Icons.build_circle_outlined),
                    label: const Text('Breakdown'),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 12),

            // Start/Stop button
            SizedBox(
              width: double.infinity,
              height: 56,
              child: ElevatedButton.icon(
                onPressed: _isTracking ? _stopTracking : _startTracking,
                icon: Icon(_isTracking ? Icons.stop : Icons.play_arrow),
                label: Text(_isTracking ? 'Stop Tracking' : 'Start Tracking'),
                style: ElevatedButton.styleFrom(
                  backgroundColor: _isTracking ? const Color(0xFFF87171) : const Color(0xFF34D399),
                  shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                ),
              ),
            ),
          ],
        ),
      )),
    );
  }
}
