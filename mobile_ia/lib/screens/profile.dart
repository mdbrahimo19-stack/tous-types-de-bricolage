import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../app_lock.dart';
import '../config.dart';
import '../l10n.dart';
import '../privacy.dart';
import '../state/session.dart';
import '../theme.dart';
import '../widgets/avatar.dart';
import '../widgets/common.dart';
import 'contact.dart';
import 'documents.dart';
import 'edit_profile.dart';
import 'favorites.dart';
import 'guide_video.dart';
import 'notifications.dart';
import 'points.dart';
import 'provider.dart';
import 'shared.dart';

/// Onglet « Profil » : tout est rangé par rubrique ; « À compléter » montre à l'artisan ce qui manque.
class ProfileScreen extends StatefulWidget {
  const ProfileScreen({super.key});

  @override
  State<ProfileScreen> createState() => _ProfileScreenState();
}

class _ProfileScreenState extends State<ProfileScreen> {
  bool _workIncomplete = false;
  bool _docsIncomplete = false;

  /// Le téléphone sait-il vérifier une empreinte / un code ? Sinon l'option n'est pas montrée.
  late final Future<bool> _lockAvailable = AppLock.available();

  @override
  void initState() {
    super.initState();
    _check();
  }

  /// Activer demande d'abord l'empreinte : on vérifie qu'elle marche avant de verrouiller l'app.
  Future<void> _toggleLock(bool value) async {
    final session = context.session;
    if (!value) {
      await session.setLockEnabled(false);
      return;
    }
    final result = await AppLock.confirm(context.tr('lock_reason'));
    if (!mounted) return;
    switch (result) {
      case LockResult.ok:
        await session.setLockEnabled(true);
        if (mounted) showInfo(context, context.tr('lock_on'));
      case LockResult.unavailable:
        showInfo(context, context.tr('lock_unavailable'));
      case LockResult.failed:
        break; // annulé : rien ne change
    }
  }

  /// Artisan : présentation, métiers et position de travail remplis ? pièces envoyées ?
  Future<void> _check() async {
    if (!context.session.asProvider) return;
    final api = context.api;
    try {
      final me = await api.get('/api/provider/me/') as Map;
      final trades = await api.list('/api/provider/categories/');
      final docs = await api.list('/api/auth/me/documents/');
      if (!mounted) return;
      setState(() {
        _workIncomplete = '${me['bio'] ?? ''}'.trim().isEmpty || me['latitude'] == null || trades.isEmpty;
        _docsIncomplete = documentsIncomplete(docs);
      });
    } catch (_) {
      // hors ligne : pas d'étiquette plutôt qu'une étiquette fausse
    }
  }

  Future<void> _open(Widget screen) async {
    await Navigator.push(context, MaterialPageRoute(builder: (_) => screen));
    if (mounted) _check();
  }

  Widget _tile(IconData icon, String titleKey, VoidCallback onTap, {String? sub, Widget? trailing}) => ListTile(
        contentPadding: EdgeInsets.zero,
        leading: Icon(icon),
        title: Text(context.tr(titleKey)),
        subtitle: sub == null ? null : Text(context.tr(sub)),
        trailing: trailing ?? const Icon(Icons.chevron_right, size: 20),
        onTap: onTap,
      );

  @override
  Widget build(BuildContext context) {
    final session = context.watch<Session>();
    final user = session.user ?? const {};
    final pro = session.asProvider;
    final name = '${user['full_name'] ?? ''}'.trim();
    final photo = user['photo'] as String?;
    const external = Icon(Icons.open_in_new, size: 18);
    return Scaffold(
      appBar: AppBar(title: Text(context.tr('profile')), actions: const [NotificationBell()]),
      body: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          ListTile(
            key: const Key('edit_profile'),
            contentPadding: EdgeInsets.zero,
            leading: PersonAvatar(
                name: name, photoUrl: photo, size: 56, verified: pro && session.verificationStatus == 'approved'),
            title: Text(name.isEmpty ? context.tr('full_name') : name, style: Theme.of(context).textTheme.titleMedium),
            subtitle: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
              Text('${user['phone'] ?? ''}', textDirection: TextDirection.ltr),
              Text(context.tr('edit_profile'),
                  style: TextStyle(color: AppPalette.current.primary, fontWeight: FontWeight.w600)),
            ]),
            // la photo est facultative pour un client, mais attendue pour un artisan
            trailing: name.isEmpty || (pro && photo == null) ? const _ToComplete() : const Icon(Icons.edit_outlined),
            onTap: () => _open(const EditProfileScreen()),
          ),
          SectionTitle(context.tr('sec_activity')),
          if (pro) ...[
            _tile(Icons.handyman_outlined, 'provider_profile', () => _open(const ProviderSetupScreen()),
                trailing: _workIncomplete
                    ? const _ToComplete()
                    : StatusChip(status: session.verificationStatus, prefix: 'vs')),
            _tile(Icons.badge_outlined, 'docs_title', () => _open(const DocumentsScreen()),
                sub: 'docs_menu_sub', trailing: _docsIncomplete ? const _ToComplete() : null),
            _tile(Icons.toll_outlined, 'points_title', () => _open(const PointsScreen()), sub: 'points_menu_sub'),
          ] else
            _tile(Icons.favorite_border, 'favorites_title', () => _open(const FavoritesScreen())),
          SectionTitle(context.tr('sec_settings')),
          ListTile(
            contentPadding: EdgeInsets.zero,
            leading: const Icon(Icons.language),
            title: Text(context.tr('language')),
            trailing: SegmentedButton<String>(
              segments: const [
                ButtonSegment(value: 'fr', label: Text('FR')),
                ButtonSegment(value: 'ar', label: Text('ع')),
                ButtonSegment(value: 'en', label: Text('EN')),
              ],
              showSelectedIcon: false,
              selected: {session.locale},
              onSelectionChanged: (s) => session.setLocale(s.first),
            ),
          ),
          FutureBuilder<bool>(
            future: _lockAvailable,
            builder: (context, snap) => snap.data != true && !session.lockEnabled
                ? const SizedBox.shrink()
                : SwitchListTile(
                    key: const Key('app_lock_switch'),
                    contentPadding: EdgeInsets.zero,
                    secondary: const Icon(Icons.fingerprint),
                    title: Text(context.tr('lock_title')),
                    subtitle: Text(context.tr('lock_sub')),
                    value: session.lockEnabled,
                    onChanged: _toggleLock,
                  ),
          ),
          _tile(
            Icons.swap_horiz,
            pro ? 'switch_to_client' : 'switch_to_pro',
            () => runAction(context, () => pro ? session.setRole('client') : session.becomeProvider()),
            sub: pro ? 'switch_to_client_sub' : 'switch_to_pro_sub',
          ),
          ListTile(
            contentPadding: EdgeInsets.zero,
            leading: const Icon(Icons.dns_outlined),
            title: Text(context.tr('server')),
            subtitle: Text(ServerConfig.baseUrl, textDirection: TextDirection.ltr),
            onTap: () => showServerDialog(context),
          ),
          SectionTitle(context.tr('sec_help')),
          _tile(Icons.ondemand_video_outlined, 'guide_title', () => openGuideVideo(context, pro ? 'pro' : 'client'),
              sub: pro ? 'guide_sub_pro' : 'guide_sub_client'),
          _tile(Icons.support_agent, 'support_title', () => _open(const SupportChatScreen())),
          _tile(Icons.mail_outline, 'contact_title', () => _open(const ContactScreen()), sub: 'contact_menu_sub'),
          SectionTitle(context.tr('sec_privacy')),
          _tile(Icons.privacy_tip_outlined, 'privacy_title', () => openPrivacyPolicy(context),
              sub: 'privacy_menu_sub', trailing: external),
          _tile(Icons.gavel_outlined, pro ? 'pro_terms_title' : 'client_terms_title',
              () => openTerms(context, pro: pro),
              trailing: external),
          _tile(Icons.folder_shared_outlined, 'data_title', () => _open(const MyDataScreen()), sub: 'data_menu_sub'),
          const Divider(height: 32),
          ListTile(
            contentPadding: EdgeInsets.zero,
            leading: const Icon(Icons.logout, color: Colors.red),
            title: Text(context.tr('logout'), style: const TextStyle(color: Colors.red)),
            onTap: () async {
              if (await confirmDialog(context, context.tr('logout_confirm'))) await session.logout();
            },
          ),
          ListTile(
            contentPadding: EdgeInsets.zero,
            leading: Icon(Icons.delete_forever_outlined, color: Colors.red.shade700),
            title: Text(context.tr('delete_title'), style: TextStyle(color: Colors.red.shade700)),
            onTap: () => confirmDeleteAccount(context),
          ),
        ],
      ),
    );
  }
}

/// Étiquette « À compléter ».
class _ToComplete extends StatelessWidget {
  const _ToComplete();

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.symmetric(horizontal: 10, vertical: 4),
      color: AppPalette.red.withValues(alpha: 0.1),
      child: Text(context.tr('to_complete'),
          style: const TextStyle(color: AppPalette.red, fontSize: 12, fontWeight: FontWeight.w700)),
    );
  }
}
