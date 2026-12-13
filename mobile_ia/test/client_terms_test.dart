import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:ttb_mobile/api/api_client.dart';
import 'package:ttb_mobile/flavor.dart';
import 'package:ttb_mobile/privacy.dart';
import 'package:ttb_mobile/screens/auth.dart';
import 'package:ttb_mobile/state/session.dart';

/// Faux serveur : note les envois et répond avec un compte qui a accepté les conditions.
class _FakeApi extends ApiClient {
  final posts = <String>[];

  @override
  Future<dynamic> post(String path, [Object? body]) async {
    posts.add(path);
    return {'id': 1, 'client_terms_required': false};
  }
}

Future<void> _pump(WidgetTester tester, Session session, Widget home) async {
  await tester.pumpWidget(ChangeNotifierProvider.value(
    value: session,
    child: MaterialApp(
      locale: const Locale('fr'),
      supportedLocales: const [Locale('fr'), Locale('ar'), Locale('en')],
      localizationsDelegates: GlobalMaterialLocalizations.delegates,
      home: home,
    ),
  ));
  await tester.pumpAndSettle();
}

void main() {
  setUp(() {
    SharedPreferences.setMockInitialValues({});
    AppFlavor.role = 'client';
  });
  tearDown(() => AppFlavor.role = null);

  testWidgets('client existant : le bouton attend la case cochée, puis envoie l\'accord', (tester) async {
    final api = _FakeApi();
    final session = Session(api)..user = {'id': 1, 'client_terms_required': true};
    expect(session.clientTermsRequired, isTrue);
    await _pump(tester, session, const TermsGateScreen(pro: false));
    expect(find.text('Conditions d\'utilisation'), findsOneWidget);

    await tester.tap(find.text('J\'accepte et je continue'));
    await tester.pumpAndSettle();
    expect(api.posts, isEmpty); // case non cochée

    await tester.tap(find.byType(Checkbox));
    await tester.pumpAndSettle();
    await tester.tap(find.text('J\'accepte et je continue'));
    await tester.pumpAndSettle();
    expect(api.posts, ['/api/auth/me/client-terms/']);
    expect(session.clientTermsRequired, isFalse);
  });

  testWidgets('inscription : case des conditions pour le client, pas pour l\'artisan', (tester) async {
    const screen = OtpScreen(phone: '+213661000001', purpose: 'registration');
    await _pump(tester, Session(_FakeApi()), screen);
    await tester.scrollUntilVisible(find.byType(ClientTermsCheckbox), 200, scrollable: find.byType(Scrollable).first);
    expect(find.byType(ClientTermsCheckbox), findsOneWidget);

    AppFlavor.role = 'pro';
    await tester.pumpWidget(const SizedBox());
    await _pump(tester, Session(_FakeApi()), screen);
    await tester.drag(find.byType(Scrollable).first, const Offset(0, -2000));
    await tester.pumpAndSettle();
    expect(find.byType(PrivacyCheckbox), findsOneWidget);
    expect(find.byType(ClientTermsCheckbox), findsNothing);
  });

  test('espace artisan : les conditions clients ne bloquent pas', () {
    AppFlavor.role = 'pro';
    final session = Session(_FakeApi())..user = {'id': 1, 'client_terms_required': true};
    expect(session.clientTermsRequired, isFalse);
  });
}
