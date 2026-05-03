import 'dart:convert';
import 'package:flutter/material.dart';
import 'package:http/http.dart' as http;
import 'package:provider/provider.dart';
import '../models/eta.dart';
import '../services/auth_service.dart';

class ArrivalScreen extends StatefulWidget {
  final int routeId;
  final String routeName;
  final Color routeColor;

  const ArrivalScreen({
    super.key,
    required this.routeId,
    required this.routeName,
    required this.routeColor,
  });

  @override
  State<ArrivalScreen> createState() => _ArrivalScreenState();
}

class _ArrivalScreenState extends State<ArrivalScreen> {
  final String _baseUrl = 'http://10.0.2.2:8000/api/v1';
  List<dynamic> _stops = [];
  List<EtaData> _etas = [];
  bool _isLoading = true;

  @override
  void initState() {
    super.initState();
    _fetchStops();
  }

  Future<void> _fetchStops() async {
    try {
      final headers = context.read<AuthService>().authHeaders();
      final response = await http.get(
        Uri.parse('$_baseUrl/routes/${widget.routeId}/stops'),
        headers: headers,
      );
      if (response.statusCode == 200) {
        final data = jsonDecode(response.body);
        setState(() {
          _stops = data['stops'] ?? [];
          _isLoading = false;
        });
      } else if (response.statusCode == 401 && mounted) {
        await context.read<AuthService>().logout();
      }
    } catch (e) {
      setState(() => _isLoading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Text(widget.routeName),
      ),
      body: _isLoading
          ? const Center(child: CircularProgressIndicator())
          : _stops.isEmpty
              ? const Center(child: Text('No stops on this route'))
              : ListView.builder(
                  padding: const EdgeInsets.all(16),
                  itemCount: _stops.length,
                  itemBuilder: (context, index) {
                    final stop = _stops[index];
                    final isFirst = index == 0;
                    final isLast = index == _stops.length - 1;

                    return Row(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        // Route line visualization
                        SizedBox(
                          width: 40,
                          child: Column(
                            children: [
                              if (!isFirst)
                                Container(
                                  width: 2,
                                  height: 20,
                                  color: widget.routeColor.withValues(alpha: 0.4),
                                ),
                              Container(
                                width: 16,
                                height: 16,
                                decoration: BoxDecoration(
                                  shape: BoxShape.circle,
                                  color: widget.routeColor,
                                  border: Border.all(color: Colors.white, width: 2),
                                ),
                              ),
                              if (!isLast)
                                Container(
                                  width: 2,
                                  height: 50,
                                  color: widget.routeColor.withValues(alpha: 0.4),
                                ),
                            ],
                          ),
                        ),
                        const SizedBox(width: 12),

                        // Stop info
                        Expanded(
                          child: Container(
                            margin: const EdgeInsets.only(bottom: 8),
                            padding: const EdgeInsets.all(16),
                            decoration: BoxDecoration(
                              color: const Color(0xFF1E1E48),
                              borderRadius: BorderRadius.circular(12),
                              border: Border.all(
                                color: Colors.white.withValues(alpha: 0.06),
                              ),
                            ),
                            child: Column(
                              crossAxisAlignment: CrossAxisAlignment.start,
                              children: [
                                Text(
                                  stop['name'] ?? '',
                                  style: const TextStyle(
                                    fontWeight: FontWeight.w600,
                                    fontSize: 15,
                                  ),
                                ),
                                const SizedBox(height: 4),
                                Text(
                                  'Stop #${stop['sequence_order']}',
                                  style: const TextStyle(
                                    color: Colors.grey,
                                    fontSize: 12,
                                  ),
                                ),
                              ],
                            ),
                          ),
                        ),
                      ],
                    );
                  },
                ),
    );
  }
}
