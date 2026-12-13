import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:ttb_mobile/api/api_client.dart';
import 'package:ttb_mobile/location.dart';
import 'package:ttb_mobile/screens/shared.dart';
import 'package:ttb_mobile/state/session.dart';

const _proPhone = '+213770777888';

/// Faux serveur : une mission planifiée demain, vue par le professionnel.
class _FakeApi extends ApiClient {
  _FakeApi({this.distanceRefused, this.scheduledIn = const Duration(days: 1), this.clientAbsent = false});

  /// L'artisan a déclaré « client absent ».
  final bool clientAbsent;
  bool contested = false;

  /// Si non nul, « Je suis arrivé » est refusé : trop loin de cette distance (m).
  final int? distanceRefused;

  /// Rendez-vous dans… (négatif = déjà passé).
  final Duration scheduledIn;
  final posts = <String, Object?>{};
  bool arrived = false;
  bool? clientSaysCame;
  bool? clientSaysDone;

  bool get _workOpen => scheduledIn.isNegative && !clientAbsent && clientSaysCame == null && clientSaysDone == null;

  @override
  Future<dynamic> get(String path, {Map<String, String>? query, Duration? timeout}) async => {
        'id': 7,
        'request': 3,
        'status': arrived ? 'in_progress' : (clientSaysCame == false || clientAbsent ? 'cancelled' : 'planned'),
        'scheduled_at': DateTime.now().add(scheduledIn).toUtc().toIso8601String(),
        'client_says_came': clientSaysCame,
        'client_says_done': clientSaysDone,
        'work_open': _workOpen,
        'work_deadline': _workOpen ? DateTime.now().add(const Duration(hours: 47)).toUtc().toIso8601String() : null,
        'confirmed_by_client': true,
        'confirmed_by_provider': true,
        'amount_due': '4000.00',
        'arrived_at': arrived ? DateTime.now().toUtc().toIso8601String() : null,
        'client_absent_at': clientAbsent ? DateTime.now().toUtc().toIso8601String() : null,
        'absence_contested_at': contested ? DateTime.now().toUtc().toIso8601String() : null,
        'points_status': arrived ? 'settled' : 'reserved',
        'request_detail': {'title': 'Fuite', 'description': 'd', 'category': 'Plomberie', 'photos': []},
        'client_contact': {'full_name': 'Karim', 'phone': '+213661777888'},
        'provider_contact': {'full_name': 'Presta', 'phone': _proPhone},
      };

  @override
  Future<dynamic> post(String path, [Object? body]) async {
    posts[path] = body;
    if (path.endsWith('/arrive/')) {
      if (distanceRefused != null) {
        throw ApiException('trop loin', status: 400, body: {'code': 'too_far', 'distance_m': '$distanceRefused'});
      }
      arrived = true;
    }
    if (path.endsWith('/attendance/')) clientSaysCame = (body as Map)['came'] as bool;
    if (path.endsWith('/work/')) clientSaysDone = (body as Map)['done'] as bool;
    if (path.endsWith('/contest-absence/')) contested = true;
    return {};
  }
}

Future<_FakeApi> _open(WidgetTester tester, _FakeApi api, {bool mocked = false, String phone = _proPhone}) async {
  final session = Session(api)..user = {'phone': phone};
  await tester.pumpWidget(ChangeNotifierProvider.value(
    value: session,
    child: MaterialApp(
      locale: const Locale('fr'),
      supportedLocales: const [Locale('fr'), Locale('ar'), Locale('en')],
      localizationsDelegates: GlobalMaterialLocalizations.delegates,
      home: MissionDetailScreen(
        missionId: 7,
        locate: () async => GpsFix(36.7295, 3.0835, 12, mocked: mocked),
      ),
    ),
  ));
  await tester.pumpAndSettle();
  return api;
}

Future<void> _tapArrive(WidgetTester tester) async {
  await tester.scrollUntilVisible(find.byKey(const Key('mission_arrive')), 200);
  await tester.tap(find.byKey(const Key('mission_arrive')));
  await tester.pumpAndSettle();
}

void main() {
  testWidgets('« Je suis arrivé » envoie la position une fois et affiche l\'arrivée', (tester) async {
    final api = await _open(tester, _FakeApi());
    expect(find.byKey(const Key('mission_points_reserved')), findsOneWidget);
    // rendez-vous demain : pas encore de bouton « client absent »
    expect(find.byKey(const Key('mission_client_absent')), findsNothing);

    await _tapArrive(tester);

    final body = api.posts['/api/missions/7/arrive/'] as Map;
    expect(body['latitude'], 36.7295);
    expect(body['accuracy'], 12);
    expect(body['mocked'], false);
    expect(find.byKey(const Key('mission_arrived')), findsOneWidget);
    expect(find.byKey(const Key('mission_points_reserved')), findsNothing);
  });

  testWidgets('trop loin : la distance est affichée', (tester) async {
    await _open(tester, _FakeApi(distanceRefused: 850));
    await _tapArrive(tester);
    expect(find.textContaining('Vous êtes à 850 m'), findsOneWidget);
    expect(find.byKey(const Key('mission_arrived')), findsNothing);
  });

  testWidgets('client : rendez-vous demain, pas encore de question', (tester) async {
    await _open(tester, _FakeApi(), phone: '+213661777888');
    expect(find.byKey(const Key('work_question')), findsNothing);
    expect(find.byKey(const Key('mission_arrive')), findsNothing);
  });

  testWidgets('client : « Travail effectué »', (tester) async {
    final api = await _open(tester, _FakeApi(scheduledIn: const Duration(hours: -2)), phone: '+213661777888');
    expect(find.byKey(const Key('work_question')), findsOneWidget);
    expect(find.byKey(const Key('work_deadline')), findsOneWidget);

    await tester.ensureVisible(find.byKey(const Key('work_yes')));
    await tester.tap(find.byKey(const Key('work_yes')));
    await tester.pumpAndSettle();

    expect(api.posts['/api/missions/7/work/'], {'done': true});
    expect(find.byKey(const Key('work_yes_done')), findsOneWidget);
    expect(find.byKey(const Key('work_question')), findsNothing);
  });

  testWidgets('client : « Travail non effectué », après confirmation', (tester) async {
    final api = await _open(tester, _FakeApi(scheduledIn: const Duration(hours: -2)), phone: '+213661777888');
    await tester.ensureVisible(find.byKey(const Key('work_no')));
    await tester.tap(find.byKey(const Key('work_no')));
    await tester.pumpAndSettle();
    expect(api.posts, isEmpty); // rien n'est envoyé avant la confirmation
    await tester.tap(find.descendant(of: find.byType(AlertDialog), matching: find.byType(FilledButton)));
    await tester.pumpAndSettle();

    expect(api.posts['/api/missions/7/work/'], {'done': false});
    expect(find.byKey(const Key('work_no_done')), findsOneWidget);
  });

  testWidgets('artisan : pas de question « travail effectué »', (tester) async {
    await _open(tester, _FakeApi(scheduledIn: const Duration(hours: -2)));
    expect(find.byKey(const Key('work_question')), findsNothing);
  });

  testWidgets('client : « L\'artisan n\'est pas venu », après confirmation', (tester) async {
    final api = await _open(tester, _FakeApi(scheduledIn: const Duration(hours: -2)), phone: '+213661777888');
    expect(find.byKey(const Key('work_question')), findsOneWidget);

    await tester.scrollUntilVisible(find.byKey(const Key('attendance_no')), 200);
    await tester.tap(find.byKey(const Key('attendance_no')));
    await tester.pumpAndSettle();
    // bouton « confirmer » de la boîte de dialogue
    await tester.tap(find.descendant(of: find.byType(AlertDialog), matching: find.byType(FilledButton)));
    await tester.pumpAndSettle();

    expect(api.posts['/api/missions/7/attendance/'], {'came': false});
    expect(find.byKey(const Key('attendance_no_done')), findsOneWidget);
    expect(find.byKey(const Key('work_question')), findsNothing);
  });

  testWidgets('client : contester un faux « client absent »', (tester) async {
    final api = await _open(
      tester,
      _FakeApi(scheduledIn: const Duration(minutes: -20), clientAbsent: true),
      phone: '+213661777888',
    );
    await tester.scrollUntilVisible(find.byKey(const Key('contest_absence')), 200);
    await tester.tap(find.byKey(const Key('contest_absence')));
    await tester.pumpAndSettle();
    await tester.tap(find.descendant(of: find.byType(AlertDialog), matching: find.byType(FilledButton)));
    await tester.pumpAndSettle();

    expect(api.posts.containsKey('/api/missions/7/contest-absence/'), isTrue);
    expect(find.byKey(const Key('contest_done')), findsOneWidget);
    expect(find.byKey(const Key('contest_absence')), findsNothing);
  });

  testWidgets('fausse position : le signal est transmis au serveur', (tester) async {
    final api = await _open(tester, _FakeApi(), mocked: true);
    await _tapArrive(tester);
    expect((api.posts['/api/missions/7/arrive/'] as Map)['mocked'], true);
  });
}
