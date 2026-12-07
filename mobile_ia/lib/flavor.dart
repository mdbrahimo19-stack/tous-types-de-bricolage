import 'package:flutter/material.dart';
import 'package:flutter/services.dart' show appFlavor;

/// Deux applications à partir du même code, choisies à la compilation :
///   flutter build apk --flavor client   -> « BRICOOL »     (clients)
///   flutter build apk --flavor pro      -> « BRICOOL Pro » (artisans)
class AppFlavor {
  AppFlavor._();

  /// Pour les tests : force 'client' ou 'pro' sans recompiler.
  static String? debugOverride;

  /// Espace choisi par l'utilisateur dans l'app unique BRICOOL ('client' ou 'pro', null = pas encore choisi).
  static String? role;

  static bool get isPro => (debugOverride ?? role ?? appFlavor) == 'pro';

  static String get name => isPro ? 'BRICOOL Pro' : 'BRICOOL';

  /// Fond de l'écran de connexion (style suisse : aplat rouge pour le client, noir pour le pro).
  static List<Color> get heroGradient => isPro
      ? const [Color(0xFF1A1A1A), Color(0xFF0A0A0A), Color(0xFF000000)]
      : const [Color(0xFFE4002B), Color(0xFFE4002B), Color(0xFFC80026)];
}
