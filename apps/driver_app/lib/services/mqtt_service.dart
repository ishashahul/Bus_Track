import 'dart:convert';
import 'package:mqtt_client/mqtt_client.dart';
import 'package:mqtt_client/mqtt_server_client.dart';
import '../models/location.dart';

/// MQTT service — publishes GPS coordinates to the Mosquitto broker.
class MqttService {
  MqttServerClient? _client;
  final String _brokerHost;
  final int _brokerPort;
  final String _busId;
  bool _isConnected = false;

  MqttService({
    String brokerHost = '10.0.2.2', // Android emulator localhost
    int brokerPort = 1883,
    String busId = 'BT-001',
  })  : _brokerHost = brokerHost,
        _brokerPort = brokerPort,
        _busId = busId;

  /// Connect to the MQTT broker.
  Future<void> connect() async {
    _client = MqttServerClient(_brokerHost, 'pytransit_driver_$_busId');
    _client!.port = _brokerPort;
    _client!.keepAlivePeriod = 60;
    _client!.autoReconnect = true;
    _client!.logging(on: false);

    _client!.onConnected = () {
      _isConnected = true;
      print('✅ MQTT connected to $_brokerHost:$_brokerPort');
    };

    _client!.onDisconnected = () {
      _isConnected = false;
      print('⚠️ MQTT disconnected');
    };

    try {
      await _client!.connect();
    } catch (e) {
      print('❌ MQTT connection failed: $e');
      _client!.disconnect();
    }
  }

  /// Publish a GPS location to the MQTT broker.
  void publishLocation(
    BusLocation location, {
    int? routeId,
    String? busNumber,
    int? tripId,
  }) {
    if (!_isConnected || _client == null) return;

    final topic = 'pytransit/gps/$_busId';
    final payload = jsonEncode({
      'bus_id': _busId,
      'bus_number': busNumber ?? _busId,
      'lat': location.latitude,
      'lng': location.longitude,
      'speed': location.speed,
      'heading': location.heading,
      'timestamp': location.timestamp.toIso8601String(),
      'route_id': routeId,
      'trip_id': tripId,
    });

    final builder = MqttClientPayloadBuilder();
    builder.addString(payload);

    _client!.publishMessage(topic, MqttQos.atLeastOnce, builder.payload!);
  }

  /// Disconnect from the MQTT broker.
  void disconnect() {
    _client?.disconnect();
    _isConnected = false;
  }
}
