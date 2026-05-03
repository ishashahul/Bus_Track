import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:http/http.dart' as http;
import 'package:shared_preferences/shared_preferences.dart';

class AuthService extends ChangeNotifier {
  static const String _baseUrl = 'http://10.0.2.2:8000/api/v1';
  static const String _accessTokenKey = 'access_token';
  static const String _refreshTokenKey = 'refresh_token';

  String? _accessToken;
  String? _refreshToken;
  bool _isInitializing = true;

  bool get isInitializing => _isInitializing;
  bool get isAuthenticated => _accessToken != null && _accessToken!.isNotEmpty;

  Future<void> init() async {
    final prefs = await SharedPreferences.getInstance();
    _accessToken = prefs.getString(_accessTokenKey);
    _refreshToken = prefs.getString(_refreshTokenKey);
    _isInitializing = false;
    notifyListeners();
  }

  Map<String, String> authHeaders() {
    if (!isAuthenticated) {
      return const {};
    }
    return {'Authorization': 'Bearer $_accessToken'};
  }

  Future<String?> login({
    required String email,
    required String password,
  }) async {
    try {
      final response = await http.post(
        Uri.parse('$_baseUrl/auth/login'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({'email': email, 'password': password}),
      );
      if (response.statusCode != 200) {
        return 'Invalid email or password';
      }
      final body = jsonDecode(response.body);
      await _saveTokens(
        accessToken: body['access_token'] as String?,
        refreshToken: body['refresh_token'] as String?,
      );
      return null;
    } catch (_) {
      return 'Could not connect to server';
    }
  }

  Future<String?> register({
    required String email,
    required String password,
    required String fullName,
  }) async {
    try {
      final response = await http.post(
        Uri.parse('$_baseUrl/auth/register'),
        headers: {'Content-Type': 'application/json'},
        body: jsonEncode({
          'email': email,
          'password': password,
          'full_name': fullName,
          'role': 'passenger',
        }),
      );
      if (response.statusCode != 201) {
        return 'Registration failed. Email may already exist.';
      }
      return await login(email: email, password: password);
    } catch (_) {
      return 'Could not connect to server';
    }
  }

  Future<void> logout() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove(_accessTokenKey);
    await prefs.remove(_refreshTokenKey);
    _accessToken = null;
    _refreshToken = null;
    notifyListeners();
  }

  Future<void> _saveTokens({
    required String? accessToken,
    required String? refreshToken,
  }) async {
    if (accessToken == null || refreshToken == null) {
      return;
    }

    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_accessTokenKey, accessToken);
    await prefs.setString(_refreshTokenKey, refreshToken);
    _accessToken = accessToken;
    _refreshToken = refreshToken;
    notifyListeners();
  }
}
