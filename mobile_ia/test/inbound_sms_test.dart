import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:ttb_mobile/api/api_client.dart';
import 'package:ttb_mobile/flavor.dart';
import 'package:ttb_mobile/screens/auth.dart';
import 'package:ttb_mobile/state/session.dart';

/// Faux serveur du SMS inversé : « pas encore reçu » (202) tant que [received] est faux.
class _FakeApi extends ApiClient {
  final calls = <Map>[];
  bool received = false;
  ApiException? error;

  @override
  Future<void> saveTokens(String access, String refresh) async {}

  @override
  Future<dynamic> patch(String path, [Object? body]) async => {};

  @override
  Future<dynamic> get(String path, {Map<String, String>? query, Duration? timeout}) async => [];

  @override
  Future<dynamic> post(String path, [Object? body]) async {
    calls.add({'path': path, ...(body as Map)});
    if (error != null) throw error!;
    if (!received) return {'status': 'waiting'};
    return {
      'created': false,
      'tokens': {'access': 'a', 'refresh': 'r'},
      'user': {'id': 1, 'language': 'fr'},
    };
  }
}

const _inbound = {
  'mode': 'inbound',
  'token': 'jeton-secret',
  'code': '482915',
  'send_to': '+213550000000',
  'sms_body': 'BRICOOL 482915',
  'expires_in': 600,
};

Future<void> _pump(WidgetTester tester, Session session, {String purpose = 'login', Map<String, dynamic> inbound = _inbound}) async {
  await tester.pumpWidget(ChangeNotifierProvider.value(
    value: session,
    child: MaterialApp(
      locale: const Locale('fr'),
      supportedLocales: const [Locale('fr'), Locale('ar'), Locale('en')],
      localizationsDelegates: GlobalMaterialLocalizations.delegates,
      home: OtpScreen(phone: '+213661234567', purpose: purpose, inbound: inbound),
    ),
  ));
  await tester.pump();
}

/// Ferme l'écran pour arrêter l'attente (minuterie).
Future<void> _close(WidgetTester tester) async {
  await tester.pumpWidget(const SizedBox());
  await tester.pump(const Duration(seconds: 5));
}

/// Heure du test : avance seulement avec [_wait].
var _now = DateTime(2026, 12, 21, 21);
final _opened = <Uri>[];
var _smsAppWorks = true;

/// Laisse passer le temps, pour la minuterie comme pour l'horloge de l'écran.
Future<void> _wait(WidgetTester tester, int seconds) async {
  for (var i = 0; i < seconds; i++) {
    _now = _now.add(const Duration(seconds: 1));
    await tester.pump(const Duration(seconds: 1));
  }
}

void main() {
  setUp(() {
    SharedPreferences.setMockInitialValues({});
    AppFlavor.role = 'client';
    _opened.clear();
    _smsAppWorks = true;
    otpClock = () => _now;
    openSmsApp = (uri) async {
      _opened.add(uri);
      return _smsAppWorks;
    };
  });
  tearDown(() => AppFlavor.role = null);

  test('le lien ouvre l\'application SMS avec le numéro BRICOOL et le code', () {
    expect(inboundSmsUri(_inbound).toString(), 'sms:+213550000000?body=BRICOOL%20482915');
  });

  testWidgets('affiche le code et le numéro, sans champ à remplir', (tester) async {
    await _pump(tester, Session(_FakeApi()));
    expect(find.text('BRICOOL 482915'), findsOneWidget);
    expect(find.text('Au numéro : +213550000000'), findsOneWidget);
    expect(find.text('Envoyer le SMS'), findsOneWidget);
    expect(find.byType(TextFormField), findsNothing);
    expect(find.text('Valider'), findsNothing);
  });

  testWidgets('attend le SMS, puis se connecte tout seul', (tester) async {
    final api = _FakeApi();
    final session = Session(api);
    await _pump(tester, session);
    await tester.tap(find.text('Envoyer le SMS'));
    await tester.pump();
    expect(_opened.single.toString(), 'sms:+213550000000?body=BRICOOL%20482915');
    expect(find.text('En attente de votre SMS…'), findsOneWidget);
    expect(find.text('Ouvrir le SMS à nouveau'), findsOneWidget);

    await _wait(tester, 3);
    expect(api.calls.last['path'], '/api/auth/otp/inbound/verify/');
    expect(api.calls.last['token'], 'jeton-secret');
    expect(api.calls.last.containsKey('phone'), isFalse); // le numéro vient du serveur, pas de l'app
    expect(session.loggedIn, isFalse);

    api.received = true;
    await _wait(tester, 3);
    await tester.pump();
    expect(session.loggedIn, isTrue);
    final count = api.calls.length;
    await _wait(tester, 9);
    expect(api.calls.length, count); // connecté : on n'interroge plus le serveur
    await _close(tester);
  });

  testWidgets('pas d\'application SMS : l\'utilisateur est prévenu et l\'attente continue', (tester) async {
    _smsAppWorks = false;
    await _pump(tester, Session(_FakeApi()));
    await tester.tap(find.text('Envoyer le SMS'));
    await tester.pump();
    expect(find.text('Impossible d\'ouvrir les SMS. Envoyez le code vous-même au numéro affiché.'), findsOneWidget);
    expect(find.text('En attente de votre SMS…'), findsOneWidget);
    await _close(tester);
  });

  testWidgets('après 30 secondes : conseil et bouton pour corriger le numéro', (tester) async {
    await _pump(tester, Session(_FakeApi()));
    await tester.tap(find.text('Envoyer le SMS'));
    await _wait(tester, 3);
    expect(find.text('Corriger le numéro'), findsNothing);
    await _wait(tester, 30);
    expect(find.text('Toujours rien. Vérifiez que le SMS est bien parti du numéro +213661234567.'), findsOneWidget);
    expect(find.text('Corriger le numéro'), findsOneWidget);
    await _close(tester);
  });

  testWidgets('réseau coupé : on continue d\'attendre ; refus du serveur : on s\'arrête', (tester) async {
    final api = _FakeApi()..error = ApiException('hors ligne');
    await _pump(tester, Session(api));
    await tester.tap(find.text('Envoyer le SMS'));
    await _wait(tester, 6);
    expect(find.text('En attente de votre SMS…'), findsOneWidget);

    api.error = ApiException('Code expiré. Recommencez.', status: 400);
    await _wait(tester, 3);
    await tester.pump();
    expect(find.text('En attente de votre SMS…'), findsNothing);
    expect(find.text('Code expiré. Revenez en arrière et recommencez.'), findsOneWidget);
    final count = api.calls.length;
    await _wait(tester, 9);
    expect(api.calls.length, count);
    await _close(tester);
  });

  testWidgets('code périmé dans l\'app : plus d\'appel au serveur', (tester) async {
    final api = _FakeApi();
    await _pump(tester, Session(api), inbound: {..._inbound, 'expires_in': 60});
    await tester.tap(find.text('Envoyer le SMS'));
    await _wait(tester, 3);
    expect(api.calls, hasLength(1));
    _now = _now.add(const Duration(minutes: 2)); // téléphone en veille pendant 2 minutes
    api.calls.clear();
    await _wait(tester, 3);
    expect(find.text('Code expiré. Revenez en arrière et recommencez.'), findsOneWidget);
    expect(api.calls, isEmpty);
    await _close(tester);
  });

  testWidgets('inscription : rien ne part sans le nom et l\'accord', (tester) async {
    final api = _FakeApi();
    await _pump(tester, Session(api), purpose: 'registration');
    expect(find.text('BRICOOL 482915'), findsOneWidget);
    await tester.scrollUntilVisible(find.text('Envoyer le SMS'), 200, scrollable: find.byType(Scrollable).first);
    await tester.tap(find.text('Envoyer le SMS'));
    await _wait(tester, 6);
    expect(find.text('En attente de votre SMS…'), findsNothing);
    expect(_opened, isEmpty);
    expect(api.calls, isEmpty);
    await _close(tester);
  });
}
