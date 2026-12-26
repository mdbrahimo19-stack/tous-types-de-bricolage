import 'package:flutter/material.dart';
import 'package:flutter_localizations/flutter_localizations.dart';
import 'package:intl/date_symbol_data_local.dart';
import 'package:provider/provider.dart';

import 'api/api_client.dart';
import 'app_lock.dart';
import 'config.dart';
import 'flavor.dart';
import 'l10n.dart';
import 'push.dart';
import 'screens/auth.dart';
import 'screens/shell.dart';
import 'state/session.dart';
import 'theme.dart'; // AppPalette, buildAppTheme

Future<void> main() async {
  WidgetsFlutterBinding.ensureInitialized();
  await initializeDateFormatting('fr');
  await initializeDateFormatting('ar');
  await initializeDateFormatting('en');
  await ServerConfig.load();
  await Push.init(); // notifications avec sonnerie (sans effet si Firebase n'est pas configuré)
  final session = Session(ApiClient());
  // l'app s'affiche tout de suite (écran de chargement) : elle ne reste jamais figée
  // si le serveur est injoignable au démarrage
  runApp(ChangeNotifierProvider.value(value: session, child: const TtbApp()));
  await session.init();
}

/// Premier lancement : l'utilisateur choisit son espace (client ou artisan). Modifiable ensuite dans le Profil.
class _RoleChoiceScreen extends StatelessWidget {
  const _RoleChoiceScreen();

  @override
  Widget build(BuildContext context) {
    final session = context.watch<Session>(); // se redessine quand la langue change
    Widget choice(String role, Color color, IconData icon, String titleKey, String subKey) => Material(
          color: color,
          child: InkWell(
            onTap: () => session.setRole(role),
            child: Padding(
              padding: const EdgeInsets.all(22),
              child: Row(children: [
                Icon(icon, color: Colors.white, size: 40),
                const SizedBox(width: 16),
                Expanded(
                  child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                    Text(context.tr(titleKey),
                        style: const TextStyle(color: Colors.white, fontSize: 19, fontWeight: FontWeight.w800)),
                    const SizedBox(height: 4),
                    Text(context.tr(subKey), style: const TextStyle(color: Colors.white, fontSize: 13.5)),
                  ]),
                ),
                const Icon(Icons.chevron_right, color: Colors.white),
              ]),
            ),
          ),
        );
    return Scaffold(
      backgroundColor: Colors.white,
      body: SafeArea(
        child: ListView(padding: const EdgeInsets.fromLTRB(20, 16, 20, 24), children: [
          // langue choisie avant tout le reste : Français · العربية · English
          Wrap(alignment: WrapAlignment.center, spacing: 8, children: [
            for (final (code, label) in const [('fr', 'Français'), ('ar', 'العربية'), ('en', 'English')])
              ChoiceChip(
                label: Text(label),
                selected: session.locale == code,
                showCheckmark: false,
                selectedColor: AppPalette.black,
                labelStyle: TextStyle(
                  color: session.locale == code ? Colors.white : AppPalette.black,
                  fontWeight: FontWeight.w600,
                ),
                onSelected: (_) => session.setLocale(code),
              ),
          ]),
          const SizedBox(height: 32),
          // titre façon affiche suisse : gros, serré, aligné au début, filet rouge
          const Text('BRICOOL',
              style: TextStyle(fontSize: 44, fontWeight: FontWeight.w800, letterSpacing: -2, color: AppPalette.black)),
          Container(width: 56, height: 6, color: AppPalette.red),
          const SizedBox(height: 14),
          Text(context.tr('role_question'),
              style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w700, letterSpacing: -0.4)),
          const SizedBox(height: 28),
          choice('client', AppPalette.red, Icons.home_repair_service_outlined, 'role_client', 'role_client_sub'),
          const SizedBox(height: 12),
          choice('pro', AppPalette.black, Icons.handyman_outlined, 'role_pro', 'role_pro_sub'),
          const SizedBox(height: 20),
          Text(context.tr('role_hint'), style: const TextStyle(fontSize: 13, color: Color(0xFF555555))),
        ]),
      ),
    );
  }
}

/// Écran de démarrage (quelques secondes au plus) : nom de l'app sur son dégradé + chargement.
class _StartupScreen extends StatelessWidget {
  const _StartupScreen();

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      body: DecoratedBox(
        decoration: BoxDecoration(
          gradient: LinearGradient(
            begin: Alignment.topCenter,
            end: Alignment.bottomCenter,
            colors: AppFlavor.heroGradient,
          ),
        ),
        child: Center(
          child: Column(mainAxisSize: MainAxisSize.min, children: [
            Text(AppFlavor.name,
                style: const TextStyle(color: Colors.white, fontSize: 30, fontWeight: FontWeight.w800)),
            const SizedBox(height: 24),
            const SizedBox(width: 28, height: 28, child: CircularProgressIndicator(color: Colors.white, strokeWidth: 3)),
          ]),
        ),
      ),
    );
  }
}

class TtbApp extends StatelessWidget {
  const TtbApp({super.key});

  @override
  Widget build(BuildContext context) {
    final session = context.watch<Session>();
    return MaterialApp(
      title: AppFlavor.name,
      debugShowCheckedModeBanner: false,
      locale: Locale(session.locale),
      supportedLocales: const [Locale('fr'), Locale('ar'), Locale('en')],
      localizationsDelegates: const [
        GlobalMaterialLocalizations.delegate,
        GlobalWidgetsLocalizations.delegate,
        GlobalCupertinoLocalizations.delegate,
      ],
      // orange (BRICOOL) ou bleu nuit (BRICOOL Pro), police Poppins : voir theme.dart
      theme: buildAppTheme(),
      // verrouillage facultatif par empreinte, au-dessus de tous les écrans
      builder: (context, child) => AppLockGate(child: child ?? const SizedBox.shrink()),
      // la clé force un nouvel arbre de navigation à la connexion / déconnexion
      home: session.initializing
          ? const _StartupScreen()
          : session.role == null && AppFlavor.debugOverride == null
              ? const _RoleChoiceScreen()
          : session.loggedIn
              ? const HomeShell(key: ValueKey('home'))
              : const PhoneScreen(key: ValueKey('auth')),
    );
  }
}
