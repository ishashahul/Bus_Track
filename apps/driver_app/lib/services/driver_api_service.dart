import 'dart:convert';

import 'package:http/http.dart' as http;

import 'auth_service.dart';

class DriverApiService {
  DriverApiService(this._authService);

  final AuthService _authService;
  final String _baseUrl = 'http://10.0.2.2:8000/api/v1';

  Map<String, String> _headers() => {
        'Content-Type': 'application/json',
        'Authorization': 'Bearer ${_authService.accessToken}',
      };

  Future<Map<String, dynamic>> getAssignment() async {
    final response = await http.get(
      Uri.parse('$_baseUrl/driver/assignment'),
      headers: _headers(),
    );
    if (response.statusCode != 200) {
      throw Exception('No active assignment found');
    }
    return jsonDecode(response.body) as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> startTrip({
    required int busId,
    required int routeId,
  }) async {
    final response = await http.post(
      Uri.parse('$_baseUrl/driver/trips/start'),
      headers: _headers(),
      body: jsonEncode({'bus_id': busId, 'route_id': routeId}),
    );
    if (response.statusCode != 201) {
      throw Exception('Unable to start trip');
    }
    return jsonDecode(response.body) as Map<String, dynamic>;
  }

  Future<Map<String, dynamic>> endTrip(int tripId) async {
    final response = await http.post(
      Uri.parse('$_baseUrl/driver/trips/$tripId/end'),
      headers: _headers(),
    );
    if (response.statusCode != 200) {
      throw Exception('Unable to end trip');
    }
    return jsonDecode(response.body) as Map<String, dynamic>;
  }

  Future<void> sendSos({
    required int? tripId,
    required int? busId,
    required String title,
    required String description,
  }) async {
    final response = await http.post(
      Uri.parse('$_baseUrl/driver/sos'),
      headers: _headers(),
      body: jsonEncode({
        'trip_id': tripId,
        'bus_id': busId,
        'title': title,
        'description': description,
      }),
    );
    if (response.statusCode != 201) {
      throw Exception('SOS alert failed');
    }
  }

  Future<void> reportBreakdown({
    required int? tripId,
    required int? busId,
    required String title,
    required String description,
  }) async {
    final response = await http.post(
      Uri.parse('$_baseUrl/driver/breakdown'),
      headers: _headers(),
      body: jsonEncode({
        'trip_id': tripId,
        'bus_id': busId,
        'title': title,
        'description': description,
      }),
    );
    if (response.statusCode != 201) {
      throw Exception('Breakdown report failed');
    }
  }
}
