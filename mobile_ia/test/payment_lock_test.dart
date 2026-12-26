import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:ttb_mobile/api/api_client.dart';
import 'package:ttb_mobile/app_lock.dart';
import 'package:ttb_mobile/screens/points.dart';
import 'package:ttb_mobile/screens/shared.dart';
import 'package:ttb_mobile/state/session.dart';

const _proPhone = '+213770777888';
const _clientPhone = '+213661777888';

/// Faux serveur : note ce qui est envoyé.
class _FakeApi extends ApiClient {
  _FakeApi(this.data);

  final Map<String, dynamic> data;
  final posts = <String>[];

  @override
  Future<dynamic> get(String path, {Map<String, String>? query, Duration? timeout}) async => data;

  @override
  Future<dynamic> post(String path, [Object? body]) async {
    posts.add(path);
    throw ApiException('arrêt du test'); // on vérifie seulement si la demande est partie
  }
}

final _points = <String, dynamic>{
  'points_due': 100,
  'block_at': 200,
  'amount_due_da': 1000,
  'card_enabled': true,
  'baridimob': <String, dynamic>{},
  'history': <dynamic>[],
};

final _mission = <String, dynamic>{
  'id': 7,
  'request': 3,
  'status': 'completed',
  'confirmed_by_client': true,
  'confirmed_by_provider': true,
  'amount_due': '4000.00',
  'request_detail': {'title': 'Fuite', 'description': 'd', 'category': 'Plomberie', 'photos': <dynamic>[]},
  'client_contact': {'full_name': 'Karim', 'phone': _clientPhone},
  'provider_contact': {'full_name': 'Presta', 'phone': _proPhone},
};

/// Ouvre l'écran, appuie sur le bouton, et renvoie ce qui est parti au serveur.
Future<List<String>> _tap(WidgetTester tester, Map<String, dynamic> data, Widget screen, String button,
    LockResult result, {String phone = _proPhone}) async {
  tester.view.physicalSize = const Size(1080, 4000);
  tester.view.devicePixelRatio = 2;
  addTearDown(tester.view.reset);
  var asked = 0;
  AppLock.debugConfirm = (_) async {
    asked++;
    return result;
  };
  final api = _FakeApi(data);
  await tester.pumpWidget(ChangeNotifierProvider.value(
    value: Session(api)..user = {'id': 1, 'phone': phone},
    child: MaterialApp(
      locale: const Locale('fr'),
      supportedLocales: const [Locale('fr'), Locale('ar'), Locale('en')],
      localizationsDelegates: GlobalMaterialLocalizations.delegates,
      home: screen,
    ),
  ));
  await tester.pumpAndSettle();
  await tester.tap(find.textContaining(button));
  await tester.pumpAndSettle();
  expect(asked, 1, reason: 'empreinte demandée une fois');
  expect(find.textContaining('rien n\'a été envoyé'), result == LockResult.failed ? findsOneWidget : findsNothing);
  return api.posts;
}

void main() {
  tearDown(() => AppLock.debugConfirm = null);

  for (final (name, data, screen, button, phone, path) in [
    ('carte', _points, const PointsScreen(), 'Payer 1', _proPhone, '/payments/card/'),
    ('client : j\'ai payé', _mission, const MissionDetailScreen(missionId: 7), 'J\'ai payé', _clientPhone, '/pay/'),
    ('artisan : paiement reçu', _mission, const MissionDetailScreen(missionId: 7), 'Confirmer avoir reçu', _proPhone,
        '/confirm-payment/'),
  ]) {
    testWidgets('$name : empreinte refusée, rien n\'est envoyé', (tester) async {
      expect(await _tap(tester, data, screen, button, LockResult.failed, phone: phone), isEmpty);
    });
    testWidgets('$name : empreinte acceptée, le paiement part', (tester) async {
      final posts = await _tap(tester, data, screen, button, LockResult.ok, phone: phone);
      expect(posts.single, endsWith(path));
    });
    testWidgets('$name : téléphone sans verrouillage, on peut payer', (tester) async {
      final posts = await _tap(tester, data, screen, button, LockResult.unavailable, phone: phone);
      expect(posts.single, endsWith(path));
    });
  }
}
