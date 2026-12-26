import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:ttb_mobile/api/api_client.dart';
import 'package:ttb_mobile/app_lock.dart';
import 'package:ttb_mobile/flavor.dart';
import 'package:ttb_mobile/screens/auth.dart';
import 'package:ttb_mobile/state/session.dart';

/// Faux serveur : le code SMS est accepté.
class _FakeApi extends ApiClient {
  @override
  Future<void> loadTokens() async {}

  @override
  Future<void> saveTokens(String access, String refresh) async {}

  @override
  Future<void> clearTokens() async {}

  @override
  Future<dynamic> patch(String path, [Object? body]) async => {};

  @override
  Future<dynamic> post(String path, [Object? body]) async => {
        'created': false,
        'tokens': {'access': 'a', 'refresh': 'r'},
        'user': {'id': 7, 'language': 'fr'},
      };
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
  await tester.pump();
}

/// Écran d'essai : un bouton qui fait comme si le code SMS venait d'être validé.
Widget _offerButton() => Scaffold(
      body: Builder(
        builder: (context) => TextButton(onPressed: () => offerAppLock(context), child: const Text('code validé')),
      ),
    );

const _title = 'Protéger BRICOOL avec votre empreinte ?';

void main() {
  setUp(() {
    SharedPreferences.setMockInitialValues({});
    AppLock.debugAvailable = true;
    AppLock.debugConfirm = (_) async => LockResult.ok;
    AppFlavor.role = 'client';
  });
  tearDown(() {
    AppLock.debugAvailable = null;
    AppLock.debugConfirm = null;
    AppFlavor.role = null;
  });

  testWidgets('après le code SMS : « Oui » active l\'empreinte', (tester) async {
    final session = Session(_FakeApi())..user = {'id': 7};
    await _pump(tester, session, _offerButton());
    await tester.tap(find.text('code validé'));
    await tester.pumpAndSettle();
    expect(find.text(_title), findsOneWidget);
    await tester.tap(find.text('Oui, activer'));
    await tester.pumpAndSettle();
    expect(session.lockEnabled, isTrue);
    expect(session.locked, isFalse); // le code SMS vient de prouver l'identité
  });

  testWidgets('« Plus tard » : rien n\'est activé, et la question n\'est pas reposée', (tester) async {
    final session = Session(_FakeApi())..user = {'id': 7};
    await _pump(tester, session, _offerButton());
    await tester.tap(find.text('code validé'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Plus tard'));
    await tester.pumpAndSettle();
    expect(session.lockEnabled, isFalse);
    await tester.tap(find.text('code validé'));
    await tester.pumpAndSettle();
    expect(find.text(_title), findsNothing);
  });

  testWidgets('doigt non reconnu : l\'option reste éteinte', (tester) async {
    AppLock.debugConfirm = (_) async => LockResult.failed;
    final session = Session(_FakeApi())..user = {'id': 7};
    await _pump(tester, session, _offerButton());
    await tester.tap(find.text('code validé'));
    await tester.pumpAndSettle();
    await tester.tap(find.text('Oui, activer'));
    await tester.pumpAndSettle();
    expect(session.lockEnabled, isFalse);
  });

  testWidgets('téléphone sans verrouillage, ou empreinte déjà active : pas de question', (tester) async {
    AppLock.debugAvailable = false;
    final session = Session(_FakeApi())..user = {'id': 7};
    await _pump(tester, session, _offerButton());
    await tester.tap(find.text('code validé'));
    await tester.pumpAndSettle();
    expect(find.text(_title), findsNothing);

    AppLock.debugAvailable = true;
    await session.setLockEnabled(true);
    await tester.tap(find.text('code validé'));
    await tester.pumpAndSettle();
    expect(find.text(_title), findsNothing);
  });

  testWidgets('connexion par code SMS : la question arrive, puis l\'écran du code se ferme', (tester) async {
    final session = Session(_FakeApi());
    await _pump(tester, session, const Scaffold(body: Text('accueil')));
    final nav = tester.state<NavigatorState>(find.byType(Navigator));
    nav.push(MaterialPageRoute(builder: (_) => const OtpScreen(phone: '+213661234567', purpose: 'login')));
    await tester.pumpAndSettle();
    await tester.enterText(find.byType(TextFormField), '123456');
    await tester.tap(find.text('Valider'));
    await tester.pumpAndSettle();
    expect(session.loggedIn, isTrue);
    expect(find.text(_title), findsOneWidget);
    await tester.tap(find.text('Oui, activer'));
    await tester.pumpAndSettle();
    expect(session.lockEnabled, isTrue);
    expect(find.text('accueil'), findsOneWidget);
    expect(find.byType(OtpScreen), findsNothing);
  });

  testWidgets('Profil : « Verrouiller » sans SMS si l\'empreinte est active', (tester) async {
    final session = Session(_FakeApi())..user = {'id': 7};
    await _pump(tester, session, const Scaffold(body: LockAndLogoutTiles()));
    expect(find.byKey(const Key('lock_now')), findsNothing);
    expect(find.text('Un nouveau code SMS sera demandé pour revenir.'), findsNothing);

    await session.setLockEnabled(true);
    await tester.pump();
    expect(find.text('Un nouveau code SMS sera demandé pour revenir.'), findsOneWidget);
    await tester.tap(find.byKey(const Key('lock_now')));
    await tester.pump();
    expect(session.locked, isTrue);
    expect(session.loggedIn, isTrue); // toujours connecté : le doigt suffit pour revenir
  });
}
