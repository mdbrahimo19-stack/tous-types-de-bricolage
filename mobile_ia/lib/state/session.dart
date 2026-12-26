import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:shared_preferences/shared_preferences.dart';

import '../api/api_client.dart';
import '../flavor.dart';
import '../push.dart';

/// Session utilisateur : compte connecté et langue.
/// Le rôle (client / artisan) dépend de l'application installée : BRICOOL ou BRICOOL Pro.
class Session extends ChangeNotifier {
  Session(this.api) {
    api.onSessionExpired = _onExpired;
  }

  final ApiClient api;

  static const _kLocale = 'locale';
  static const _kUserCache = 'user_cache';

  /// Vrai si la langue a été choisie à la main avant la connexion : elle gagne alors sur celle du compte.
  static const _kLocaleChosen = 'locale_chosen';

  /// Option empreinte, enregistrée par compte : elle survit à une déconnexion,
  /// sans s'appliquer à une autre personne qui se connecte sur le même téléphone.
  String get _kAppLock => 'app_lock_${user?['id']}';

  /// L'empreinte a déjà été proposée à ce compte sur ce téléphone (après un code SMS).
  String get _kLockOffer => 'lock_offer_${user?['id']}';

  Future<bool> lockOfferDone() async =>
      (await SharedPreferences.getInstance()).getBool(_kLockOffer) ?? false;

  Future<void> markLockOfferDone() async =>
      (await SharedPreferences.getInstance()).setBool(_kLockOffer, true);

  Json? user;
  String locale = 'fr';
  bool ready = false;

  /// Option du Profil : demander l'empreinte (ou le code du téléphone) pour ouvrir l'app.
  bool lockEnabled = false;

  /// Vrai tant que l'écran verrouillé est affiché (voir app_lock.dart).
  bool locked = false;

  Future<void> setLockEnabled(bool value) async {
    if (!loggedIn) return;
    lockEnabled = value;
    final prefs = await SharedPreferences.getInstance();
    await prefs.setBool(_kAppLock, value);
    notifyListeners();
  }

  /// Verrouille l'app (retour après un moment en arrière-plan), seulement si l'option est active.
  void lockNow() {
    if (!lockEnabled || !loggedIn || locked) return;
    locked = true;
    notifyListeners();
  }

  void unlock() {
    if (!locked) return;
    locked = false;
    notifyListeners();
  }

  bool get loggedIn => user != null;
  bool get isProvider => user?['is_provider'] == true;
  int get userId => user!['id'] as int;
  String get firstName => ((user?['full_name'] as String?) ?? '').split(' ').first;
  Json? get providerProfile => (user?['provider_profile'] as Map?)?.cast<String, dynamic>();
  String get verificationStatus => (providerProfile?['verification_status'] as String?) ?? 'pending';

  /// Écrans artisan dans BRICOOL Pro, écrans client dans BRICOOL.
  bool get asProvider => AppFlavor.isPro;

  /// Vrai tant que la version actuelle de la politique de confidentialité n'est pas acceptée.
  bool get privacyRequired => user?['privacy_required'] == true;

  /// Droit à l'effacement : le serveur anonymise le compte, puis déconnexion locale.
  Future<void> deleteAccount() async {
    await api.post('/api/auth/me/delete/', {'confirm': true});
    await (await SharedPreferences.getInstance()).remove(_kAppLock);
    await api.clearTokens();
    await _clearUser();
  }

  Future<void> acceptPrivacy() async {
    user = (await api.post('/api/auth/me/privacy/') as Map).cast<String, dynamic>();
    await _cacheUser();
    notifyListeners();
  }

  /// Dans BRICOOL Pro : vrai tant que l'artisan n'a pas accepté la version actuelle des conditions pro.
  bool get proTermsRequired => asProvider && user?['pro_terms_required'] == true;

  Future<void> acceptProTerms() async {
    user = (await api.post('/api/auth/me/pro-terms/') as Map).cast<String, dynamic>();
    await _cacheUser();
    notifyListeners();
  }

  /// Espace client : vrai tant que la version actuelle des conditions clients n'est pas acceptée.
  bool get clientTermsRequired => !asProvider && user?['client_terms_required'] == true;

  Future<void> acceptClientTerms() async {
    user = (await api.post('/api/auth/me/client-terms/') as Map).cast<String, dynamic>();
    await _cacheUser();
    notifyListeners();
  }

  /// Vrai pendant le démarrage (l'app affiche un écran de chargement au lieu de rester figée).
  bool initializing = false;

  /// Délai maximum pour joindre le serveur au démarrage : au-delà, on continue avec le profil en cache
  /// (ex. l'ordinateur-serveur a changé de réseau : l'app doit quand même s'ouvrir).
  static const startupTimeout = Duration(seconds: 8);

  static const _kRole = 'app_role';

  /// Espace choisi : 'client' ou 'pro' ; null = l'écran de choix s'affiche au premier lancement.
  String? get role => AppFlavor.role;

  Future<void> setRole(String value) async {
    AppFlavor.role = value;
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_kRole, value);
    notifyListeners();
  }

  /// Revenir à l'écran de choix (avant la connexion) : « je me suis trompé d'espace ».
  Future<void> clearRole() async {
    AppFlavor.role = null;
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove(_kRole);
    notifyListeners();
  }

  /// Un client connecté passe à l'espace artisan : son compte devient aussi artisan (à valider par l'équipe).
  Future<void> becomeProvider() async {
    if (!isProvider) {
      user = (await api.post('/api/auth/me/become-provider/') as Map).cast<String, dynamic>();
      await _cacheUser();
    }
    await setRole('pro');
  }

  Future<void> init() async {
    initializing = true;
    notifyListeners();
    try {
      await _restore();
    } catch (e) {
      // erreur imprévue : on affiche quand même l'écran de connexion (jamais bloqué sur le chargement)
      debugPrint('Démarrage : $e');
    } finally {
      ready = true;
      initializing = false;
      notifyListeners();
    }
  }

  /// Relit la langue, l'espace choisi et la session enregistrée.
  Future<void> _restore() async {
    final prefs = await SharedPreferences.getInstance();
    AppFlavor.role ??= prefs.getString(_kRole);
    locale = prefs.getString(_kLocale) ??
        (switch (PlatformDispatcher.instance.locale.languageCode) {
          'ar' => 'ar',
          'en' => 'en',
          _ => 'fr',
        });

    await api.loadTokens();
    if (api.hasSession) {
      try {
        user = (await api.get('/api/auth/me/', timeout: startupTimeout) as Map).cast<String, dynamic>();
        await _cacheUser();
      } on ApiException catch (e) {
        if (e.status == 401) {
          await api.clearTokens();
        } else {
          // hors ligne : on garde le dernier profil connu
          _useCachedUser(prefs);
        }
      } catch (_) {
        // réponse inattendue (mauvaise adresse de serveur, page qui n'est pas du JSON…)
        _useCachedUser(prefs);
      }
    }
    // option empreinte : l'app s'ouvre verrouillée si un compte est connecté
    lockEnabled = prefs.getBool(_kAppLock) ?? false;
    locked = lockEnabled && user != null;
  }

  void _useCachedUser(SharedPreferences prefs) {
    final cached = prefs.getString(_kUserCache);
    if (cached != null) user = (jsonDecode(cached) as Map).cast<String, dynamic>();
  }

  /// Renvoie le code OTP en mode développement (DEBUG côté Django), sinon null.
  /// En mode « SMS inversé », la réponse contient `mode: inbound`, le code à envoyer et le jeton.
  Future<Map<String, dynamic>> requestOtp(String phone, String purpose) async {
    final data = await api.post('/api/auth/otp/request/', {'phone': phone, 'purpose': purpose}) as Map;
    return data.cast<String, dynamic>();
  }

  /// Renvoie true une fois connecté. Avec [inboundToken] (SMS inversé), renvoie false tant que
  /// le serveur n'a pas reçu le SMS.
  Future<bool> verifyOtp({
    required String phone,
    required String code,
    required String purpose,
    String? inboundToken,
    String fullName = '',
    bool acceptPrivacy = false,
    bool acceptClientTerms = false,
    int? communeId,
    double? latitude,
    double? longitude,
  }) async {
    final path = inboundToken == null
        ? '/api/auth/otp/verify/'
        : '/api/auth/otp/inbound/verify/';
    final data = await api.post(path, {
      if (inboundToken == null) ...{
        'phone': phone,
        'code': code,
        'purpose': purpose,
      } else
        'token': inboundToken,
      // consentement explicite (case cochée) : obligatoire à l'inscription
      if (acceptPrivacy) 'accept_privacy': true,
      if (acceptClientTerms) 'accept_client_terms': true,
      // BRICOOL Pro : le compte devient artisan (même s'il existait déjà comme client)
      'as_provider': AppFlavor.isPro,
      if (purpose == 'registration') ...{
        'full_name': fullName,
        'language': locale,
        'commune': ?communeId,
        // position précise : seulement pour un artisan (recevoir les demandes proches)
        if (AppFlavor.isPro && latitude != null && longitude != null) ...{
          'latitude': latitude,
          'longitude': longitude,
        },
      },
    }) as Map;
    if (data['tokens'] == null) return false;
    final tokens = data['tokens'] as Map;
    await api.saveTokens(tokens['access'] as String, tokens['refresh'] as String);
    user = (data['user'] as Map).cast<String, dynamic>();
    // le code SMS vient de prouver l'identité : option retrouvée, mais pas de verrou tout de suite
    final prefs = await SharedPreferences.getInstance();
    lockEnabled = prefs.getBool(_kAppLock) ?? false;
    locked = false;
    // langue choisie sur l'écran de connexion : on la garde et on l'enregistre dans le compte ; sinon, celle du compte
    final chosen = prefs.getBool(_kLocaleChosen) ?? false;
    await prefs.remove(_kLocaleChosen);
    final serverLang = user!['language'] as String?;
    if (!chosen && (serverLang == 'fr' || serverLang == 'ar' || serverLang == 'en')) locale = serverLang!;
    await _savePrefs();
    await _cacheUser();
    notifyListeners();
    if (chosen && serverLang != locale) await setLocale(locale);
    return true;
  }

  Future<void> refreshUser() async {
    user = (await api.get('/api/auth/me/') as Map).cast<String, dynamic>();
    await _cacheUser();
    notifyListeners();
  }

  Future<void> setLocale(String value) async {
    locale = value;
    await _savePrefs();
    if (!loggedIn) await (await SharedPreferences.getInstance()).setBool(_kLocaleChosen, true);
    notifyListeners();
    if (loggedIn) {
      try {
        user = {...user!, 'language': value};
        await _cacheUser();
        await api.patch('/api/auth/me/', {'language': value});
      } on ApiException {
        // la préférence locale suffit ; le serveur sera mis à jour plus tard
      }
    }
  }

  Future<void> logout() async {
    await Push.unregister(api); // ce téléphone ne sonne plus pour ce compte
    final refresh = api.refreshToken;
    if (refresh != null) {
      try {
        await api.post('/api/auth/logout/', {'refresh': refresh});
      } on ApiException {
        // déconnexion locale quoi qu'il arrive
      }
    }
    await api.clearTokens();
    await _clearUser();
  }

  void _onExpired() => _clearUser();

  Future<void> _clearUser() async {
    user = null;
    // plus de compte, plus de verrou ; le réglage reste enregistré et revient à la reconnexion
    locked = false;
    lockEnabled = false;
    final prefs = await SharedPreferences.getInstance();
    await prefs.remove(_kUserCache);
    notifyListeners();
  }

  Future<void> _savePrefs() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_kLocale, locale);
  }

  Future<void> _cacheUser() async {
    final prefs = await SharedPreferences.getInstance();
    await prefs.setString(_kUserCache, jsonEncode(user));
  }
}
