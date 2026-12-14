import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:ttb_mobile/api/api_client.dart';
import 'package:ttb_mobile/l10n.dart';
import 'package:ttb_mobile/screens/points.dart';
import 'package:ttb_mobile/state/session.dart';

const _rip = '00799999123456789006'; // numéro d'exemple, pas un vrai compte

class _FakeApi extends ApiClient {
  _FakeApi(this.points);

  final Map<String, dynamic> points;

  @override
  Future<dynamic> get(String path, {Map<String, String>? query, Duration? timeout}) async => points;
}

Future<BuildContext> _pump(WidgetTester tester,
    {int due = 0, Map<String, dynamic>? pending, String rip = _rip, String lang = 'fr'}) async {
  tester.view.physicalSize = const Size(1080, 4000);
  tester.view.devicePixelRatio = 2;
  addTearDown(tester.view.reset);
  final session = Session(_FakeApi({
    'points_due': due,
    'free_points': 50,
    'block_at': 200,
    'points_per_contact': 25,
    'point_value_da': 10,
    'amount_due_da': due * 10,
    'blocked': false,
    'pending_payment': pending,
    'baridimob': {'rip': rip, 'name': 'Titulaire Exemple'},
    'history': [],
  }))
    ..locale = lang;
  await tester.pumpWidget(ChangeNotifierProvider.value(
    value: session,
    child: MaterialApp(
      locale: Locale(lang),
      supportedLocales: const [Locale('fr'), Locale('ar'), Locale('en')],
      localizationsDelegates: GlobalMaterialLocalizations.delegates,
      home: const PointsScreen(),
    ),
  ));
  await tester.pumpAndSettle();
  return tester.element(find.byType(PointsScreen));
}

void main() {
  for (final lang in ['fr', 'ar', 'en']) {
    testWidgets('rien à payer : compte visible, sans formulaire ($lang)', (tester) async {
      final context = await _pump(tester, lang: lang);
      expect(find.text(_rip), findsOneWidget);
      expect(find.text('Titulaire Exemple'), findsOneWidget);
      expect(find.byIcon(Icons.copy), findsOneWidget);
      expect(find.text(context.tr('pay_account_nothing')), findsOneWidget);
      expect(find.text(context.tr('pay_step2')), findsNothing);
    });
  }

  testWidgets('paiement en vérification : compte visible, ne pas payer deux fois', (tester) async {
    final context = await _pump(tester, due: 100, pending: {'amount_da': 1000});
    expect(find.text(_rip), findsOneWidget);
    expect(find.text(context.tr('pay_account_pending')), findsOneWidget);
    expect(find.text(context.tr('pay_step2')), findsNothing);
  });

  testWidgets('points dus : compte affiché une seule fois, avec le formulaire', (tester) async {
    final context = await _pump(tester, due: 100);
    expect(find.text(_rip), findsOneWidget);
    expect(find.text(context.tr('pay_step2')), findsOneWidget);
    expect(find.text(context.tr('pay_account_title')), findsNothing);
  });

  testWidgets('compte non configuré : pas de carte vide', (tester) async {
    final context = await _pump(tester, rip: '');
    expect(find.text(context.tr('pay_account_title')), findsNothing);
  });
}
