import 'dart:async';
import 'package:geolocator/geolocator.dart';
import '../models/location.dart';

/// GPS tracking service — uses geolocator package for continuous location updates.
class GpsService {
  StreamSubscription<Position>? _positionStream;

  /// Request location permissions and start continuous tracking.
  void startTracking(Function(BusLocation) onLocationUpdate) async {
    // Check permissions
    bool serviceEnabled = await Geolocator.isLocationServiceEnabled();
    if (!serviceEnabled) {
      return;
    }

    LocationPermission permission = await Geolocator.checkPermission();
    if (permission == LocationPermission.denied) {
      permission = await Geolocator.requestPermission();
      if (permission == LocationPermission.denied) {
        return;
      }
    }

    if (permission == LocationPermission.deniedForever) {
      return;
    }

    // Start position stream
    const locationSettings = LocationSettings(
      accuracy: LocationAccuracy.high,
      distanceFilter: 10, // Minimum 10 meters between updates
    );

    _positionStream = Geolocator.getPositionStream(
      locationSettings: locationSettings,
    ).listen((Position position) {
      final location = BusLocation(
        latitude: position.latitude,
        longitude: position.longitude,
        speed: position.speed * 3.6, // m/s to km/h
        heading: position.heading,
        timestamp: DateTime.now(),
      );
      onLocationUpdate(location);
    });
  }

  /// Stop GPS tracking.
  void stopTracking() {
    _positionStream?.cancel();
    _positionStream = null;
  }
}
