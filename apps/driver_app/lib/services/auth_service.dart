import 'dart:convert';
import 'package:flutter/foundation.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:http/http.dart' as http;

/// Auth service — JWT login, token storage, and session management.
class AuthService extends ChangeNotifier {
  final FlutterSecureStorage _storage = const FlutterSecureStorage();
  final String _baseUrl = 'http://10.0.2.2:8000/api/v1'; // Android emulator

  String? _accessToken;
  String? _refreshToken;
  String? _userName;
  String? _userRole;

  String? get accessToken => _accessToken;
  String? get userName => _userName;
  String? get userRole => _userRole;
  bool get isAuthenticated => _accessToken != null;

  /// Login with email and password. Returns true on success.
  Future<bool> login(String email, String password) async {
    try {
      final response = await http.post(
        Uri.parse('$_baseUrl/auth/login'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({'email': email, 'password': password}),
      );

      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        _accessToken = data['access_token'];
        _refreshToken = data['refresh_token'];

        // Decode JWT payload to get user info
        final payload = _decodeJwt(_accessToken!);
        _userName = payload['email']?.split('@')[0] ?? 'Driver';
        _userRole = payload['role'] ?? 'driver';

        // Persist tokens
        await _storage.write(key: 'access_token', value: _accessToken);
        await _storage.write(key: 'refresh_token', value: _refreshToken);

        notifyListeners();
        return true;
      }
    } catch (e) {
      debugPrint('Login error: $e');
    }
    return false;
  }

  /// Logout — clear tokens.
  Future<void> logout() async {
    _accessToken = null;
    _refreshToken = null;
    _userName = null;
    await _storage.deleteAll();
    notifyListeners();
  }

  /// Decode JWT payload (no verification — just for reading claims).
  Map<String, dynamic> _decodeJwt(String token) {
    final parts = token.split('.');
    if (parts.length != 3) return {};
    final payload = parts[1];
    final normalized = base64Url.normalize(payload);
    final decoded = utf8.decode(base64Url.decode(normalized));
    return jsonDecode(decoded);
  }
}
