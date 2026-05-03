import 'dart:convert';
import 'package:flutter/foundation.dart';
import 'package:web_socket_channel/web_socket_channel.dart';

/// In-app notification service — receives alerts via WebSocket.
/// No Firebase dependency — all notifications come through the gateway.
class NotificationService extends ChangeNotifier {
  WebSocketChannel? _channel;
  final List<AppNotification> _notifications = [];

  List<AppNotification> get notifications => List.unmodifiable(_notifications);
  int get unreadCount => _notifications.where((n) => !n.isRead).length;

  /// Connect to the notification WebSocket channel.
  void connect({String wsUrl = 'ws://10.0.2.2:8000/ws/notifications'}) {
    _channel = WebSocketChannel.connect(Uri.parse(wsUrl));

    _channel!.stream.listen(
      (message) {
        try {
          final data = jsonDecode(message as String);
          if (data['type'] == 'arrival_alert' || data['type'] == 'delay_alert') {
            _notifications.insert(0, AppNotification(
              type: data['type'],
              message: data['message'] ?? '',
              busId: data['bus_id'],
              routeId: data['route_id'],
              timestamp: DateTime.tryParse(data['timestamp'] ?? '') ?? DateTime.now(),
              priority: data['priority'] ?? 'normal',
            ));

            // Keep last 50 notifications
            if (_notifications.length > 50) _notifications.removeLast();

            notifyListeners();
          }
        } catch (e) {
          debugPrint('Notification parse error: $e');
        }
      },
      onDone: () {
        Future.delayed(const Duration(seconds: 5), () => connect(wsUrl: wsUrl));
      },
    );
  }

  void markAllRead() {
    for (var n in _notifications) {
      n.isRead = true;
    }
    notifyListeners();
  }

  void disconnect() {
    _channel?.sink.close();
  }
}

class AppNotification {
  final String type;
  final String message;
  final String? busId;
  final dynamic routeId;
  final DateTime timestamp;
  final String priority;
  bool isRead;

  AppNotification({
    required this.type,
    required this.message,
    this.busId,
    this.routeId,
    required this.timestamp,
    this.priority = 'normal',
    this.isRead = false,
  });
}
