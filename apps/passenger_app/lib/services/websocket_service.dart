import 'dart:convert';
import 'package:flutter/foundation.dart';
import 'package:web_socket_channel/web_socket_channel.dart';
import '../models/bus.dart';

/// WebSocket service — connects to the gateway for live bus position updates.
class WebSocketService extends ChangeNotifier {
  WebSocketChannel? _channel;
  bool _isConnected = false;
  final Map<String, BusData> _activeBuses = {};

  bool get isConnected => _isConnected;
  Map<String, BusData> get activeBuses => Map.unmodifiable(_activeBuses);

  /// Connect to the gateway WebSocket.
  void connect({String wsUrl = 'ws://10.0.2.2:8000/ws/bus/global'}) {
    try {
      _channel = WebSocketChannel.connect(Uri.parse(wsUrl));
      _isConnected = true;
      notifyListeners();

      _channel!.stream.listen(
        (message) => _handleMessage(message),
        onDone: () {
          _isConnected = false;
          notifyListeners();
          // Auto-reconnect after 3 seconds
          Future.delayed(const Duration(seconds: 3), () => connect(wsUrl: wsUrl));
        },
        onError: (error) {
          _isConnected = false;
          notifyListeners();
        },
      );

      // Keep-alive ping every 30 seconds
      _startPing();
    } catch (e) {
      debugPrint('WebSocket connection error: $e');
      _isConnected = false;
      notifyListeners();
    }
  }

  void _handleMessage(dynamic message) {
    try {
      final data = jsonDecode(message as String);

      if (data['type'] == 'position_update') {
        final busId = data['bus_id'] as String;
        _activeBuses[busId] = BusData(
          busId: busId,
          busNumber: data['bus_number'] ?? busId,
          latitude: (data['latitude'] as num).toDouble(),
          longitude: (data['longitude'] as num).toDouble(),
          speed: data['speed'] != null ? (data['speed'] as num).toDouble() : null,
          heading: data['heading'] != null ? (data['heading'] as num).toDouble() : null,
          routeId: data['route_id'],
          routeName: data['route_name'],
          timestamp: DateTime.tryParse(data['timestamp'] ?? '') ?? DateTime.now(),
        );
        notifyListeners();
      }
    } catch (e) {
      debugPrint('WS message parse error: $e');
    }
  }

  void _startPing() {
    Future.doWhile(() async {
      await Future.delayed(const Duration(seconds: 30));
      if (_isConnected && _channel != null) {
        try {
          _channel!.sink.add('ping');
        } catch (_) {}
        return true;
      }
      return false;
    });
  }

  /// Disconnect from the WebSocket.
  void disconnect() {
    _channel?.sink.close();
    _isConnected = false;
    notifyListeners();
  }

  @override
  void dispose() {
    disconnect();
    super.dispose();
  }
}
