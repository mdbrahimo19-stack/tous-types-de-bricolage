import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:ttb_mobile/api/api_client.dart';
import 'package:ttb_mobile/app_lock.dart';
import 'package:ttb_mobile/state/session.dart';

/// Faux serveur : connexion et déconnexion, sans réseau ni coffre sécurisé.
class _FakeApi extends ApiClient {
  int userId = 1;

  @override
  Future<void> loadTokens() async {}

  @override
  bool get hasSession => true;

  @override
  Future<void> saveTokens(String access, String refresh) async {}

  @override
  Future<void> clearTokens() async {}

  @override
  Future<dynamic> get(String path, {Map<String, String>? query, Duration? timeout}) async => {'id': userId};

  @override
  Future<dynamic> post(String path, [Object? body]) async => {
        'tokens': {'access': 'a', 'refresh': 'r'},
        'user': {'id': userId},
      };
}

Future<void> _login(Session session) =>
    session.verifyOtp(phone: '+213500000000', code: '000000', purpose: 'login');

/// Petite app : un champ de saisie (pour vérifier que rien n'est perdu) sous le verrou.
Future<void> _pump(WidgetTester tester, Session session) async {
  await tester.pumpWidget(ChangeNotifierProvider.value(
    value: session,
    child: MaterialApp(
      locale: const Locale('fr'),
      supportedLocales: const [Locale('fr'), Locale('ar'), Locale('en')],
      localizationsDelegates: const [
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      builder: (context, child) => AppLockGate(child: child!),
      home: const Scaffold(body: TextField(key: Key('saisie'))),
    ),
  ));
  await tester.pump();
}

void main() {
  setUp(() => SharedPreferences.setMockInitialValues({}));
  tearDown(() => AppLock.debugConfirm = null);

  testWidgets('option désactivée : jamais d\'écran verrouillé', (tester) async {
    final session = Session(ApiClient())..user = {'id': 1};
    await _pump(tester, session);
    session.lockNow();
    await tester.pump();
    expect(find.byKey(const Key('app_lock')), findsNothing);
  });

  testWidgets('verrouillée : écran d\'empreinte, puis l\'app revient intacte', (tester) async {
    final session = Session(ApiClient())..user = {'id': 1};
    await session.setLockEnabled(true);
    await _pump(tester, session);
    await tester.enterText(find.byKey(const Key('saisie')), 'texte en cours');

    // 1re demande automatique : doigt non reconnu
    var asked = 0;
    AppLock.debugConfirm = (_) async {
      asked++;
      return LockResult.failed;
    };
    session.lockNow();
    await tester.pump();
    await tester.pump();
    expect(asked, 1);
    expect(find.byKey(const Key('app_lock')), findsOneWidget);
    expect(find.text('L\'application est verrouillée'), findsOneWidget);
    expect(find.textContaining('Non reconnu'), findsOneWidget);

    // 2e essai avec le bouton : reconnu
    AppLock.debugConfirm = (_) async => LockResult.ok;
    await tester.tap(find.text('Déverrouiller'));
    await tester.pump();
    await tester.pump();
    expect(session.locked, isFalse);
    expect(find.byKey(const Key('app_lock')), findsNothing);
    expect(find.text('texte en cours'), findsOneWidget); // rien n'est perdu
  });

  testWidgets('verrou du téléphone retiré : l\'app s\'ouvre et l\'option se désactive', (tester) async {
    final session = Session(ApiClient())..user = {'id': 1};
    await session.setLockEnabled(true);
    AppLock.debugConfirm = (_) async => LockResult.unavailable;
    await _pump(tester, session);
    session.lockNow();
    await tester.pump();
    await tester.pump();
    await tester.pump();
    expect(session.locked, isFalse);
    expect(session.lockEnabled, isFalse);
  });

  testWidgets('sans compte connecté : pas de verrou', (tester) async {
    final session = Session(ApiClient())..lockEnabled = true;
    await _pump(tester, session);
    session.lockNow();
    await tester.pump();
    expect(session.locked, isFalse);
  });

  test('l\'option est enregistrée dans le téléphone', () async {
    final session = Session(ApiClient())..user = {'id': 1};
    await session.setLockEnabled(true);
    final prefs = await SharedPreferences.getInstance();
    expect(prefs.getBool('app_lock_1'), isTrue);
    await session.setLockEnabled(false);
    expect(prefs.getBool('app_lock_1'), isFalse);
  });

  testWidgets('déconnexion puis reconnexion : l\'option reste activée', (tester) async {
    final session = Session(_FakeApi());
    await _login(session);
    await session.setLockEnabled(true);
    await session.logout();
    expect(session.lockEnabled, isFalse); // personne n'est connecté
    await _login(session);
    expect(session.lockEnabled, isTrue);
    expect(session.locked, isFalse); // le code SMS vient d'être vérifié
  });

  testWidgets('app fermée puis rouverte : l\'option reste activée et l\'app est verrouillée', (tester) async {
    final before = Session(_FakeApi());
    await _login(before);
    await before.setLockEnabled(true);
    final after = Session(_FakeApi());
    await after.init();
    expect(after.lockEnabled, isTrue);
    expect(after.locked, isTrue);
  });

  testWidgets('un autre compte sur le même téléphone n\'hérite pas du verrou', (tester) async {
    final api = _FakeApi();
    final session = Session(api);
    await _login(session);
    await session.setLockEnabled(true);
    await session.logout();
    api.userId = 2;
    await _login(session);
    expect(session.lockEnabled, isFalse);
  });
}
