import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:provider/provider.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:ttb_mobile/api/api_client.dart';
import 'package:ttb_mobile/flavor.dart';
import 'package:ttb_mobile/screens/contact.dart';
import 'package:ttb_mobile/screens/documents.dart';
import 'package:ttb_mobile/screens/edit_profile.dart';
import 'package:ttb_mobile/screens/favorites.dart';
import 'package:ttb_mobile/screens/notifications.dart';
import 'package:ttb_mobile/screens/profile.dart';
import 'package:ttb_mobile/screens/shared.dart';
import 'package:ttb_mobile/state/session.dart';
import 'package:ttb_mobile/widgets/common.dart';

const _now = '2026-12-13T10:00:00Z';

/// Faux serveur : réponses par adresse, et note de tous les envois.
class _FakeApi extends ApiClient {
  _FakeApi(this.answers);

  final Map<String, dynamic> answers;
  final calls = <String>[];

  @override
  Future<dynamic> get(String path, {Map<String, String>? query, Duration? timeout}) async {
    final answer = answers[path];
    if (answer == null) throw ApiException('Introuvable', status: 404);
    return answer;
  }

  @override
  Future<dynamic> post(String path, [Object? body]) async {
    calls.add('POST $path ${body ?? ''}');
    return {};
  }

  @override
  Future<dynamic> patch(String path, Object body) async {
    calls.add('PATCH $path $body');
    return {};
  }

  @override
  Future<dynamic> delete(String path, [Object? body]) async {
    calls.add('DELETE $path');
    return {};
  }
}

Future<_FakeApi> _pump(WidgetTester tester, Widget home, Map<String, dynamic> answers,
    {String lang = 'fr', Json? user}) async {
  final api = _FakeApi(answers);
  final session = Session(api)
    ..locale = lang
    ..user = user ?? {'id': 1, 'full_name': 'Amine B', 'phone': '+213661000001'};
  await tester.pumpWidget(ChangeNotifierProvider.value(
    value: session,
    child: MaterialApp(
      locale: Locale(lang),
      supportedLocales: const [Locale('fr'), Locale('ar'), Locale('en')],
      localizationsDelegates: GlobalMaterialLocalizations.delegates,
      home: home,
    ),
  ));
  await tester.pumpAndSettle();
  return api;
}

Json _notif(int id, String type, {bool read = false, Map data = const {}}) =>
    {'id': id, 'type': type, 'title': 'Titre $id', 'body': 'Corps $id', 'data': data, 'is_read': read, 'created_at': _now};

Json _conv(int id, String name, String title, int unread) => {
      'id': id,
      'request': id,
      'request_title': title,
      'other_party': {'id': id, 'full_name': name},
      'last_message': {'type': 'text', 'body': 'Bonjour'},
      'unread_count': unread,
    };

void main() {
  setUp(() {
    SharedPreferences.setMockInitialValues({});
    AppFlavor.role = 'client';
  });
  tearDown(() => AppFlavor.role = null);

  group('notifications', () {
    Map<String, dynamic> answers() => {
          '/api/notifications/unread_count/': {'unread': 3},
          '/api/notifications/': {
            'results': [
              _notif(1, 'contact_reply'),
              _notif(2, 'request_nearby', data: {'request_id': 99}),
              _notif(3, 'type_inconnu', read: true),
            ],
            'next': null,
          },
          '/api/auth/contact/': [],
        };

    testWidgets('la cloche montre le nombre et ouvre la liste', (tester) async {
      await _pump(tester, const Scaffold(body: NotificationBell()), answers());
      expect(find.text('3'), findsOneWidget);
      await tester.tap(find.byKey(const Key('notification_bell')));
      await tester.pumpAndSettle();
      expect(find.text('Titre 1'), findsOneWidget);
      expect(find.byIcon(Icons.circle), findsNWidgets(2)); // deux non lues
    });

    testWidgets('toucher une ligne la marque lue et ouvre le bon écran', (tester) async {
      final api = await _pump(tester, const NotificationsScreen(), answers());
      await tester.tap(find.text('Titre 1'));
      await tester.pumpAndSettle();
      expect(api.calls.single, startsWith('POST /api/notifications/1/read/'));
      expect(find.byType(ContactScreen), findsOneWidget);
    });

    testWidgets('demande déjà prise : message simple, pas d\'erreur', (tester) async {
      await _pump(tester, const NotificationsScreen(), answers());
      await tester.tap(find.text('Titre 2'));
      await tester.pumpAndSettle();
      expect(find.textContaining('déjà prise ou fermée'), findsOneWidget);
    });

    testWidgets('tout marquer comme lu, puis liste vide en arabe', (tester) async {
      final api = await _pump(tester, const NotificationsScreen(), answers());
      await tester.tap(find.byKey(const Key('notifications_read_all')));
      await tester.pumpAndSettle();
      expect(api.calls.single, startsWith('POST /api/notifications/read_all/'));
      expect(find.byKey(const Key('notifications_read_all')), findsNothing);

      await tester.pumpWidget(const SizedBox());
      await _pump(tester, const NotificationsScreen(), {
        '/api/notifications/': {'results': [], 'next': null},
      }, lang: 'ar');
      expect(find.text('لا توجد إشعارات حالياً.'), findsOneWidget);
    });
  });

  testWidgets('pièces : état de chaque pièce et raison du refus', (tester) async {
    AppFlavor.role = 'pro';
    tester.view.physicalSize = const Size(1080, 4000);
    addTearDown(tester.view.reset);
    await _pump(tester, const DocumentsScreen(), {
      '/api/auth/me/documents/': [
        {'id': 1, 'kind': 'id_front', 'status': 'approved', 'created_at': _now},
        {'id': 2, 'kind': 'id_back', 'status': 'rejected', 'reject_reason': 'Photo floue', 'created_at': _now},
      ],
    });
    expect(find.text('Acceptée'), findsOneWidget);
    expect(find.text('Photo floue'), findsOneWidget);
    expect(find.byKey(const Key('send_id_front')), findsNothing); // déjà acceptée : on n'y touche plus
    expect(find.byKey(const Key('send_id_back')), findsOneWidget);
    expect(find.byKey(const Key('send_diploma')), findsOneWidget);
  });

  test('pièces manquantes ou refusées', () {
    Json d(String kind, [String status = 'pending']) => {'kind': kind, 'status': status};
    expect(documentsIncomplete([]), isTrue);
    expect(documentsIncomplete([d('id_front')]), isTrue);
    expect(documentsIncomplete([d('id_front'), d('id_back')]), isFalse);
    expect(documentsIncomplete([d('id_front'), d('id_back', 'rejected')]), isTrue);
  });

  testWidgets('profil artisan : « À compléter » sur ce qui manque', (tester) async {
    AppFlavor.role = 'pro';
    await _pump(tester, const ProfileScreen(), {
      '/api/provider/me/': {'bio': '', 'latitude': null},
      '/api/provider/categories/': [],
      '/api/auth/me/documents/': [],
    });
    expect(find.text('À compléter'), findsNWidgets(3)); // photo, profil prestataire, pièces
  });

  testWidgets('profil client : favoris visibles, pas de points ni de pièces', (tester) async {
    await _pump(tester, const ProfileScreen(), {});
    expect(find.text('Mes artisans favoris'), findsOneWidget);
    expect(find.text('Mes pièces'), findsNothing);
    expect(find.text('À compléter'), findsNothing);
  });

  testWidgets('petit écran, arabe : le profil artisan ne déborde pas', (tester) async {
    AppFlavor.role = 'pro';
    tester.view.physicalSize = const Size(320, 640);
    tester.view.devicePixelRatio = 1;
    addTearDown(tester.view.reset);
    await _pump(tester, const ProfileScreen(), {
      '/api/provider/me/': {'bio': '', 'latitude': null},
      '/api/provider/categories/': [],
      '/api/auth/me/documents/': [],
    }, lang: 'ar');
    await tester.drag(find.byType(ListView), const Offset(0, -400));
    await tester.pumpAndSettle();
    expect(tester.takeException(), isNull);
  });

  testWidgets('modifier mon profil : nom vide refusé, nouveau nom envoyé', (tester) async {
    final api = await _pump(tester, const EditProfileScreen(), {
      '/api/auth/me/': {'id': 1, 'full_name': 'Amine Benali'},
    });
    await tester.enterText(find.byType(TextField), ' ');
    await tester.tap(find.text('Enregistrer'));
    await tester.pumpAndSettle();
    expect(api.calls, isEmpty);
    await tester.enterText(find.byType(TextField), 'Amine Benali');
    await tester.tap(find.text('Enregistrer'));
    await tester.pumpAndSettle();
    expect(api.calls.single, 'PATCH /api/auth/me/ {full_name: Amine Benali}');
  });

  testWidgets('artisan vérifié : le nom est verrouillé', (tester) async {
    await _pump(tester, const EditProfileScreen(), {}, user: {
      'id': 1,
      'full_name': 'Karim',
      'is_provider': true,
      'provider_profile': {'verification_status': 'approved'},
    });
    expect(tester.widget<TextField>(find.byType(TextField)).enabled, isFalse);
    expect(find.text('Enregistrer'), findsNothing);
  });

  testWidgets('nous contacter : envoi et réponse de l\'équipe', (tester) async {
    final api = await _pump(tester, const ContactScreen(), {
      '/api/auth/contact/': [
        {'id': 1, 'topic': 'bug', 'body': 'Ma question', 'reply': 'C\'est réparé.', 'created_at': _now},
      ],
    });
    await tester.enterText(find.byType(TextField), 'Je ne reçois rien');
    await tester.tap(find.text('Envoyer'));
    await tester.pumpAndSettle();
    expect(api.calls.single, 'POST /api/auth/contact/ {topic: account, body: Je ne reçois rien}');
    await tester.drag(find.byType(ListView), const Offset(0, -600));
    await tester.pumpAndSettle();
    expect(find.text('C\'est réparé.'), findsOneWidget);
  });

  testWidgets('trop de demandes : message traduit, en minutes', (tester) async {
    late BuildContext ctx;
    final home = Builder(builder: (c) {
      ctx = c;
      return const SizedBox();
    });
    await _pump(tester, home, {});
    expect(errorText(ctx, ApiException('Requête ralentie.', status: 429, retryAfter: 2282)),
        'Trop de demandes. Réessayez dans 39 min.');
    expect(errorText(ctx, ApiException('x', status: 429)), 'Trop de demandes. Réessayez un peu plus tard.');
    expect(errorText(ctx, ApiException('Nom vide', status: 400)), 'Nom vide');
  });

  testWidgets('favoris : liste et retrait',(tester) async {
    final api = await _pump(tester, const FavoritesScreen(), {
      '/api/favorites/': [
        {'id': 7, 'full_name': 'Karim', 'business_name': '', 'is_verified': true, 'rating_avg': '4.5', 'reviews_count': 2},
      ],
    });
    expect(find.text('Karim'), findsOneWidget);
    await tester.tap(find.byIcon(Icons.favorite));
    await tester.pumpAndSettle();
    expect(api.calls.single, 'DELETE /api/favorites/7/');
  });

  testWidgets('messages : recherche et filtre « Non lus »', (tester) async {
    await _pump(tester, const ConversationsScreen(), {
      '/api/conversations/': [_conv(1, 'Karim', 'Fuite cuisine', 2), _conv(2, 'Samir', 'Peinture salon', 0)],
    });
    expect(find.text('Samir'), findsOneWidget);
    await tester.tap(find.textContaining('Non lus'));
    await tester.pumpAndSettle();
    expect(find.text('Karim'), findsOneWidget);
    expect(find.text('Samir'), findsNothing);
    await tester.tap(find.text('Tous'));
    await tester.enterText(find.byType(TextField), 'PEINTURE');
    await tester.pumpAndSettle();
    expect(find.text('Samir'), findsOneWidget);
    expect(find.text('Karim'), findsNothing);
    await tester.enterText(find.byType(TextField), 'zzz');
    await tester.pumpAndSettle();
    expect(find.text('Aucun résultat.'), findsOneWidget);
  });
}
