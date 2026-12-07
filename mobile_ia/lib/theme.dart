import 'package:flutter/material.dart';

import 'flavor.dart';

/// Style « suisse » : fond blanc, texte noir, rouge vif (client) ou noir (pro), angles droits.
/// Les couleurs de texte et de boutons sont assez foncées pour rester lisibles (contraste ≥ 4,5:1).
class AppPalette {
  const AppPalette({
    required this.primary,
    required this.background,
    required this.ink,
    required this.muted,
    required this.border,
  });

  final Color primary; // boutons, onglet actif, liens
  final Color background; // fond des écrans
  final Color ink; // texte principal
  final Color muted; // texte secondaire
  final Color border; // contours des cartes et des champs

  static const success = Color(0xFF0E7A55); // badge « Vérifié »
  static const successSoft = Color(0xFFE4F3EC);
  static const star = Color(0xFFE0A100);

  static const red = Color(0xFFE4002B); // rouge suisse (accent)
  static const black = Color(0xFF0A0A0A);
  static const tile = Color(0xFFF2F2F2); // fond des tuiles et des zones grises

  static const client = AppPalette(
    primary: red,
    background: Colors.white,
    ink: black,
    muted: Color(0xFF555555),
    border: Color(0xFFD9D9D9),
  );

  static const pro = AppPalette(
    primary: black,
    background: Colors.white,
    ink: black,
    muted: Color(0xFF555555),
    border: Color(0xFFD9D9D9),
  );

  static AppPalette get current => AppFlavor.isPro ? pro : client;
}

/// Thème commun (style suisse) : police Poppins, titres gras serrés, angles droits, traits noirs.
ThemeData buildAppTheme() {
  final p = AppPalette.current;
  final scheme = ColorScheme.fromSeed(seedColor: p.primary).copyWith(
    primary: p.primary,
    onPrimary: Colors.white,
    secondary: AppPalette.black,
    onSecondary: Colors.white,
    surface: Colors.white,
    onSurface: p.ink,
    onSurfaceVariant: p.muted,
    outline: p.border,
    outlineVariant: p.border,
  );
  const square = RoundedRectangleBorder(borderRadius: BorderRadius.zero);
  const buttonText = TextStyle(fontSize: 15, fontWeight: FontWeight.w700, letterSpacing: 0.2);
  final rule = BorderSide(color: p.ink, width: 1.5); // trait noir des cartes et des champs

  return ThemeData(
    useMaterial3: true,
    colorScheme: scheme,
    fontFamily: 'Poppins',
    scaffoldBackgroundColor: p.background,
    textTheme: const TextTheme(
      headlineSmall: TextStyle(fontWeight: FontWeight.w800, letterSpacing: -0.8),
      titleLarge: TextStyle(fontWeight: FontWeight.w800, letterSpacing: -0.6),
      titleMedium: TextStyle(fontWeight: FontWeight.w700, letterSpacing: -0.2),
    ),
    appBarTheme: AppBarTheme(
      backgroundColor: p.background,
      foregroundColor: p.ink,
      surfaceTintColor: Colors.transparent,
      elevation: 0,
      scrolledUnderElevation: 0,
      shape: Border(bottom: BorderSide(color: p.ink, width: 1.5)),
      titleTextStyle: TextStyle(
          fontFamily: 'Poppins', fontSize: 20, fontWeight: FontWeight.w800, letterSpacing: -0.6, color: p.ink),
    ),
    cardTheme: CardThemeData(
      margin: EdgeInsets.zero,
      color: Colors.white,
      surfaceTintColor: Colors.transparent,
      elevation: 0,
      shape: RoundedRectangleBorder(borderRadius: BorderRadius.zero, side: rule),
    ),
    filledButtonTheme: FilledButtonThemeData(
      style: FilledButton.styleFrom(minimumSize: const Size(64, 50), shape: square, textStyle: buttonText),
    ),
    outlinedButtonTheme: OutlinedButtonThemeData(
      style: OutlinedButton.styleFrom(
        minimumSize: const Size(64, 50),
        shape: square,
        textStyle: buttonText,
        foregroundColor: p.ink,
        side: rule,
      ),
    ),
    textButtonTheme: TextButtonThemeData(
      style: TextButton.styleFrom(shape: square, textStyle: const TextStyle(fontWeight: FontWeight.w700)),
    ),
    floatingActionButtonTheme: FloatingActionButtonThemeData(
      backgroundColor: p.primary,
      foregroundColor: Colors.white,
      shape: square,
      elevation: 0,
    ),
    inputDecorationTheme: InputDecorationTheme(
      filled: true,
      fillColor: Colors.white,
      border: OutlineInputBorder(borderRadius: BorderRadius.zero, borderSide: rule),
      enabledBorder: OutlineInputBorder(borderRadius: BorderRadius.zero, borderSide: rule),
      focusedBorder:
          OutlineInputBorder(borderRadius: BorderRadius.zero, borderSide: BorderSide(color: p.primary, width: 2.5)),
    ),
    chipTheme: ChipThemeData(
      shape: square,
      side: BorderSide(color: p.ink),
      backgroundColor: Colors.white,
      labelStyle: TextStyle(fontFamily: 'Poppins', fontWeight: FontWeight.w600, color: p.ink),
    ),
    dialogTheme: const DialogThemeData(shape: square),
    bottomSheetTheme: const BottomSheetThemeData(shape: square),
    navigationBarTheme: NavigationBarThemeData(
      backgroundColor: Colors.white,
      surfaceTintColor: Colors.transparent,
      indicatorShape: square,
      indicatorColor: AppPalette.tile,
      iconTheme: WidgetStateProperty.resolveWith(
        (s) => IconThemeData(color: s.contains(WidgetState.selected) ? p.primary : p.muted),
      ),
      labelTextStyle: WidgetStateProperty.resolveWith(
        (s) => TextStyle(
          fontFamily: 'Poppins',
          fontSize: 11.5,
          fontWeight: s.contains(WidgetState.selected) ? FontWeight.w700 : FontWeight.w500,
          color: s.contains(WidgetState.selected) ? p.primary : p.muted,
        ),
      ),
    ),
    dividerTheme: DividerThemeData(color: p.border, space: 24),
    listTileTheme: ListTileThemeData(iconColor: p.muted),
    snackBarTheme: const SnackBarThemeData(
        behavior: SnackBarBehavior.floating, backgroundColor: AppPalette.black, shape: square),
  );
}
