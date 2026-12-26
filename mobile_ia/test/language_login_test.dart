import 'package:flutter_test/flutter_test.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'package:ttb_mobile/api/api_client.dart';
import 'package:ttb_mobile/state/session.dart';

/// Faux serveur : un compte dont la langue enregistrée est l'arabe.
class _FakeApi extends ApiClient {
  String language = 'ar';
  bool offline = false;

  @override
  Future<void> loadTokens() async {}

  @override
  bool get hasSession => false;

  @override
  Future<void> saveTokens(String access, String refresh) async {}

  @override
  Future<void> clearTokens() async {}

  @override
  Future<dynamic> patch(String path, [Object? body]) async {
    if (offline) throw ApiException('hors ligne');
    language = (body as Map)['language'] as String;
    return {};
  }

  @override
  Future<dynamic> post(String path, [Object? body]) async => {
        'tokens': {'access': 'a', 'refresh': 'r'},
        'user': {'id': 1, 'language': language},
      };
}

Future<void> _login(Session s) => s.verifyOtp(phone: '+213500000000', code: '000000', purpose: 'login');

void main() {
  setUp(() => SharedPreferences.setMockInitialValues({}));

  test("anglais choisi avant la connexion : il reste, et le compte est mis à jour", () async {
    final api = _FakeApi();
    final session = Session(api);
    await session.setLocale('en');
    await _login(session);
    expect(session.locale, 'en');
    expect(api.language, 'en');
    expect((await SharedPreferences.getInstance()).getString('locale'), 'en');
  });

  test('le choix survit à une fermeture de l\'app avant la connexion', () async {
    final api = _FakeApi();
    await Session(api).setLocale('en');
    final session = Session(api);
    await session.init();
    await _login(session);
    expect(session.locale, 'en');
  });

  test('aucun choix à la main : la langue du compte est reprise', () async {
    final session = Session(_FakeApi());
    await _login(session);
    expect(session.locale, 'ar');
  });

  test('serveur injoignable pour la langue : la connexion réussit et le choix reste', () async {
    final session = Session(_FakeApi()..offline = true);
    await session.setLocale('en');
    await _login(session);
    expect(session.loggedIn, isTrue);
    expect(session.locale, 'en');
  });
}
