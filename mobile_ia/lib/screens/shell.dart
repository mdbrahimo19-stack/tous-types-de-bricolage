import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../l10n.dart';
import '../privacy.dart';
import '../push.dart';
import '../state/session.dart';
import 'client.dart';
import 'notifications.dart';
import 'profile.dart';
import 'provider.dart';
import 'shared.dart';

/// Navigation principale : onglets client (BRICOOL) ou artisan (BRICOOL Pro).
class HomeShell extends StatefulWidget {
  const HomeShell({super.key});

  @override
  State<HomeShell> createState() => _HomeShellState();
}

class _HomeShellState extends State<HomeShell> {
  int _index = 0;
  bool? _lastMode;

  @override
  void initState() {
    super.initState();
    // connecté : ce téléphone recevra les notifications avec sonnerie (nouvelle demande, devis, message)
    Push.register(context.read<Session>().api);
    Push.tapped.addListener(_openTapped);
    // l'app vient d'être ouverte en touchant une notification
    WidgetsBinding.instance.addPostFrameCallback((_) => _openTapped());
  }

  @override
  void dispose() {
    Push.tapped.removeListener(_openTapped);
    super.dispose();
  }

  /// Une notification du téléphone a été touchée : on montre la liste, où se trouve le détail.
  void _openTapped() {
    if (!mounted || !Push.tapped.value) return;
    Push.tapped.value = false;
    final session = context.read<Session>();
    if (session.privacyRequired || session.proTermsRequired || session.clientTermsRequired) return;
    Navigator.push(context, MaterialPageRoute(builder: (_) => const NotificationsScreen()));
  }

  @override
  Widget build(BuildContext context) {
    final session = context.watch<Session>();
    // loi 18-07 : un compte existant doit accepter la version actuelle de la politique
    if (session.privacyRequired) return const PrivacyGateScreen();
    if (session.proTermsRequired) return const TermsGateScreen(pro: true);
    if (session.clientTermsRequired) return const TermsGateScreen(pro: false);
    final provider = session.asProvider;
    if (_lastMode != provider) {
      _index = 0; // changement de mode : retour au premier onglet
      _lastMode = provider;
    }

    final tabs = provider
        ? [
            (Icons.work_outline, 'tab_feed', const FeedScreen()),
            (Icons.request_quote_outlined, 'tab_quotes', const MyQuotesScreen()),
            (Icons.chat_bubble_outline, 'tab_messages', const ConversationsScreen()),
            (Icons.assignment_outlined, 'tab_missions', const MissionsScreen()),
            (Icons.person_outline, 'tab_profile', const ProfileScreen()),
          ]
        : [
            (Icons.home_outlined, 'tab_home', const ClientHomeScreen()),
            (Icons.list_alt, 'tab_requests', const MyRequestsScreen()),
            (Icons.chat_bubble_outline, 'tab_messages', const ConversationsScreen()),
            (Icons.assignment_outlined, 'tab_missions', const MissionsScreen()),
            (Icons.person_outline, 'tab_profile', const ProfileScreen()),
          ];

    return Scaffold(
      // KeyedSubtree : chaque onglet est reconstruit (et rechargé) quand on y revient
      body: KeyedSubtree(key: ValueKey('$provider-$_index'), child: tabs[_index].$3),
      bottomNavigationBar: NavigationBar(
        selectedIndex: _index,
        onDestinationSelected: (i) => setState(() => _index = i),
        destinations: [
          for (final (icon, label, _) in tabs) NavigationDestination(icon: Icon(icon), label: context.tr(label)),
        ],
      ),
    );
  }
}
