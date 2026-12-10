import 'dart:async';

import 'package:flutter/material.dart';

import '../api/api_client.dart';
import '../l10n.dart';
import '../location.dart';

/// Commune choisie à l'inscription. [fix] n'est rempli que si elle vient du GPS.
class CommuneChoice {
  const CommuneChoice(this.data, {this.fix});

  final Map<String, dynamic> data;
  final GpsFix? fix;

  int get id => data['id'] as int;

  /// « Ouled Fayet, Alger, 16094 » (en arabe si l'app est en arabe et que le nom existe).
  String label(String lang) {
    String pick(String fr, String ar) {
      final a = (data[ar] as String?) ?? '';
      return lang == 'ar' && a.isNotEmpty ? a : (data[fr] as String?) ?? '';
    }

    final postal = (data['postal_code'] as String?) ?? '';
    return [pick('name_fr', 'name_ar'), pick('wilaya_name_fr', 'wilaya_name_ar'), if (postal.isNotEmpty) postal]
        .where((s) => s.isNotEmpty)
        .join(', ');
  }
}

/// Champ « Commune » : bouton « Utiliser ma position actuelle » (la commune la plus proche est
/// calculée par le serveur BRICOOL) ou recherche par nom / code postal.
class CommunePicker extends StatefulWidget {
  const CommunePicker({
    super.key,
    required this.api,
    required this.onChanged,
    required this.forProvider,
    this.locate = currentPosition,
  });

  final ApiClient api;
  final ValueChanged<CommuneChoice?> onChanged;
  final bool forProvider;

  /// Remplaçable dans les tests.
  final Future<GpsFix> Function() locate;

  @override
  State<CommunePicker> createState() => _CommunePickerState();
}

class _CommunePickerState extends State<CommunePicker> {
  final _search = TextEditingController();
  Timer? _debounce;
  CommuneChoice? _choice;
  List<Map<String, dynamic>> _results = const [];
  bool _locating = false;
  bool _searching = false;
  String? _errorKey;
  int _query = 0; // ignore les réponses d'une recherche dépassée

  @override
  void dispose() {
    _debounce?.cancel();
    _search.dispose();
    super.dispose();
  }

  void _select(CommuneChoice? choice) {
    setState(() {
      _choice = choice;
      _results = const [];
      if (choice != null) _search.clear();
    });
    widget.onChanged(choice);
  }

  Future<void> _useGps() async {
    setState(() {
      _locating = true;
      _errorKey = null;
    });
    String? error;
    CommuneChoice? found;
    try {
      final fix = await widget.locate();
      final data = await widget.api.get('/api/communes/nearest/', query: {
        'lat': round6(fix.latitude).toString(),
        'lng': round6(fix.longitude).toString(),
      });
      found = CommuneChoice((data as Map).cast<String, dynamic>(), fix: fix);
    } on GpsException catch (e) {
      error = e.l10nKey;
    } on ApiException catch (e) {
      error = e.status == 404 ? 'commune_too_far' : 'gps_failed';
    } catch (_) {
      error = 'gps_failed';
    }
    if (!mounted) return;
    setState(() {
      _locating = false;
      _errorKey = error;
    });
    if (found != null) _select(found);
  }

  void _onSearch(String text) {
    _debounce?.cancel();
    final term = text.trim();
    if (term.length < 2) {
      setState(() {
        _results = const [];
        _searching = false;
      });
      return;
    }
    _debounce = Timer(const Duration(milliseconds: 350), () => _runSearch(term));
  }

  Future<void> _runSearch(String term) async {
    final id = ++_query;
    setState(() => _searching = true);
    List<Map<String, dynamic>> found = const [];
    try {
      final data = await widget.api.get('/api/communes/', query: {'search': term});
      final list = data is Map ? (data['results'] as List? ?? const []) : (data as List);
      found = list.take(8).map((e) => (e as Map).cast<String, dynamic>()).toList();
    } catch (_) {
      found = const [];
    }
    if (!mounted || id != _query) return;
    setState(() {
      _results = found;
      _searching = false;
    });
  }

  @override
  Widget build(BuildContext context) {
    final scheme = Theme.of(context).colorScheme;
    final choice = _choice;
    return Column(crossAxisAlignment: CrossAxisAlignment.stretch, children: [
      Text(context.tr('commune_label'), style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 16)),
      const SizedBox(height: 2),
      Text(context.tr(widget.forProvider ? 'commune_why_pro' : 'commune_why_client'),
          style: Theme.of(context).textTheme.bodySmall),
      const SizedBox(height: 8),
      OutlinedButton.icon(
        onPressed: _locating ? null : _useGps,
        icon: _locating
            ? const SizedBox(width: 18, height: 18, child: CircularProgressIndicator(strokeWidth: 2))
            : const Icon(Icons.my_location),
        label: Text(context.tr(_locating ? 'commune_locating' : 'commune_use_gps')),
      ),
      if (_errorKey != null) ...[
        const SizedBox(height: 6),
        Text(context.tr(_errorKey!), style: TextStyle(color: scheme.error, fontSize: 13)),
      ],
      if (choice != null) ...[
        const SizedBox(height: 8),
        Row(children: [
          Icon(Icons.check_circle, color: Colors.green.shade700, size: 20),
          const SizedBox(width: 8),
          Expanded(
            child: Text(choice.label(context.lang),
                key: const Key('commune_selected'),
                style: TextStyle(color: Colors.green.shade800, fontWeight: FontWeight.w700)),
          ),
          IconButton(
            tooltip: context.tr('commune_change'),
            icon: const Icon(Icons.close, size: 20),
            onPressed: () => _select(null),
          ),
        ]),
      ] else ...[
        const SizedBox(height: 8),
        TextField(
          controller: _search,
          onChanged: _onSearch,
          textInputAction: TextInputAction.search,
          decoration: InputDecoration(
            hintText: context.tr('commune_search_hint'),
            prefixIcon: const Icon(Icons.search),
            suffixIcon: _searching
                ? const Padding(
                    padding: EdgeInsets.all(14),
                    child: SizedBox(width: 16, height: 16, child: CircularProgressIndicator(strokeWidth: 2)),
                  )
                : null,
          ),
        ),
        for (final c in _results)
          ListTile(
            dense: true,
            leading: const Icon(Icons.place_outlined),
            title: Text(CommuneChoice(c).label(context.lang)),
            onTap: () => _select(CommuneChoice(c)),
          ),
        if (!_searching && _results.isEmpty && _search.text.trim().length >= 2 && _debounce?.isActive != true)
          Padding(
            padding: const EdgeInsets.only(top: 6),
            child: Text(context.tr('commune_none'), style: Theme.of(context).textTheme.bodySmall),
          ),
      ],
    ]);
  }
}
