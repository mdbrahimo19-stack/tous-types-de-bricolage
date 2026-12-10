import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:ttb_mobile/api/api_client.dart';
import 'package:ttb_mobile/location.dart';
import 'package:ttb_mobile/widgets/commune_picker.dart';

const _ouledFayet = {
  'id': 517,
  'wilaya': 1,
  'name_fr': 'Ouled Fayet',
  'name_ar': 'أولاد فايت',
  'postal_code': '16094',
  'wilaya_name_fr': 'Alger',
  'wilaya_name_ar': 'الجزائر',
};

/// Faux serveur : commune la plus proche et recherche.
class _FakeApi extends ApiClient {
  _FakeApi({this.tooFar = false});

  final bool tooFar;
  final calls = <String>[];

  @override
  Future<dynamic> get(String path, {Map<String, String>? query, Duration? timeout}) async {
    calls.add('$path ${query ?? {}}');
    if (path == '/api/communes/nearest/') {
      if (tooFar) throw ApiException('loin', status: 404);
      return {..._ouledFayet, 'distance_km': 0.6};
    }
    final term = query?['search'] ?? '';
    return {
      'count': 1,
      'results': [if ('16094'.startsWith(term) || 'ouled fayet'.contains(term.toLowerCase())) _ouledFayet],
    };
  }
}

Future<void> _pump(WidgetTester tester, Widget child) => tester.pumpWidget(MaterialApp(
      locale: const Locale('fr'),
      supportedLocales: const [Locale('fr'), Locale('ar'), Locale('en')],
      localizationsDelegates: GlobalMaterialLocalizations.delegates,
      home: Scaffold(body: SingleChildScrollView(child: child)),
    ));

void main() {
  testWidgets('bouton GPS : la commune la plus proche est choisie', (tester) async {
    final api = _FakeApi();
    CommuneChoice? chosen;
    await _pump(
      tester,
      CommunePicker(
        api: api,
        forProvider: true,
        locate: () async => const GpsFix(36.7389, 2.9497, 12),
        onChanged: (c) => chosen = c,
      ),
    );
    expect(find.text('Pour recevoir les demandes des clients de votre secteur.'), findsOneWidget);
    await tester.tap(find.text('Utiliser ma position actuelle'));
    await tester.pumpAndSettle();

    expect(find.text('Ouled Fayet, Alger, 16094'), findsOneWidget);
    expect(chosen?.id, 517);
    expect(chosen?.fix?.latitude, 36.7389);
    expect(api.calls.single, contains('lat: 36.7389'));
  });

  testWidgets('recherche par code postal', (tester) async {
    CommuneChoice? chosen;
    await _pump(
      tester,
      CommunePicker(api: _FakeApi(), forProvider: false, onChanged: (c) => chosen = c),
    );
    await tester.enterText(find.byType(TextField), '1609');
    await tester.pump(const Duration(milliseconds: 400));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Ouled Fayet, Alger, 16094'));
    await tester.pumpAndSettle();

    expect(chosen?.id, 517);
    expect(chosen?.fix, isNull); // pas de position GPS quand on cherche à la main
    expect(find.byKey(const Key('commune_selected')), findsOneWidget);
  });

  testWidgets('position hors des wilayas couvertes : message clair', (tester) async {
    await _pump(
      tester,
      CommunePicker(
        api: _FakeApi(tooFar: true),
        forProvider: false,
        locate: () async => const GpsFix(22.78, 5.52, 20),
        onChanged: (_) {},
      ),
    );
    await tester.tap(find.text('Utiliser ma position actuelle'));
    await tester.pumpAndSettle();
    expect(find.textContaining('hors des wilayas couvertes'), findsOneWidget);
  });
}
