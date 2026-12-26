import 'package:flutter/material.dart';
import 'package:local_auth/local_auth.dart';
import 'package:provider/provider.dart';

import 'flavor.dart';
import 'l10n.dart';
import 'state/session.dart';
import 'theme.dart';
import 'widgets/common.dart';

/// Résultat d'une demande d'empreinte.
enum LockResult { ok, failed, unavailable }

/// Verrouillage facultatif de l'app par empreinte (ou visage, schéma, code du téléphone).
/// L'empreinte ne quitte jamais le téléphone : BRICOOL reçoit seulement « oui » ou « non ».
class AppLock {
  static final _auth = LocalAuthentication();

  /// Tests seulement : faux lecteur d'empreinte.
  @visibleForTesting
  static Future<LockResult> Function(String reason)? debugConfirm;

  /// Tests seulement : téléphone avec ou sans verrouillage.
  @visibleForTesting
  static bool? debugAvailable;

  /// Vrai si le téléphone sait vérifier l'identité (empreinte, visage ou code de verrouillage).
  static Future<bool> available() async {
    final fake = debugAvailable;
    if (fake != null) return fake;
    try {
      return await _auth.isDeviceSupported();
    } catch (_) {
      return false; // pas de module empreinte (ordinateur, tests…)
    }
  }

  /// Demande l'empreinte ; le code du téléphone est accepté si le doigt n'est pas reconnu.
  static Future<LockResult> confirm(String reason) async {
    final fake = debugConfirm;
    if (fake != null) return fake(reason);
    try {
      final ok = await _auth.authenticate(localizedReason: reason, persistAcrossBackgrounding: true);
      return ok ? LockResult.ok : LockResult.failed;
    } on LocalAuthException catch (e) {
      return switch (e.code) {
        // aucun verrouillage réglé dans le téléphone : on ne bloque jamais l'utilisateur dehors
        LocalAuthExceptionCode.noCredentialsSet || LocalAuthExceptionCode.noBiometricHardware => LockResult.unavailable,
        _ => LockResult.failed,
      };
    } catch (e) {
      debugPrint('Empreinte : $e');
      return LockResult.failed;
    }
  }
}

/// Avant tout paiement : empreinte (ou code du téléphone), même si le verrouillage de l'app est désactivé.
/// Un téléphone sans aucun verrouillage peut quand même payer. Renvoie false si rien ne doit être envoyé.
Future<bool> confirmPayment(BuildContext context, {String? amount}) async {
  final reason = amount == null
      ? context.tr('lock_pay_reason')
      : context.tr('lock_pay_amount', {'amount': amount});
  final result = await AppLock.confirm(reason);
  if (!context.mounted) return false;
  if (result == LockResult.failed) showInfo(context, context.tr('lock_pay_failed'));
  return result != LockResult.failed;
}

/// Juste après un code SMS : propose l'empreinte, une seule fois par compte sur ce téléphone.
/// Ensuite, l'empreinte suffit pour ouvrir BRICOOL ; le SMS ne sert plus qu'à l'installation.
Future<void> offerAppLock(BuildContext context) async {
  final session = context.read<Session>();
  if (!session.loggedIn || session.lockEnabled || await session.lockOfferDone()) return;
  if (!await AppLock.available() || !context.mounted) return; // téléphone sans verrouillage : rien à proposer
  final yes = await showDialog<bool>(
    context: context,
    barrierDismissible: false,
    builder: (c) => AlertDialog(
      icon: const Icon(Icons.fingerprint, size: 40),
      title: Text(c.tr('lock_offer_title')),
      content: Text(c.tr('lock_offer_body')),
      actions: [
        TextButton(onPressed: () => Navigator.pop(c, false), child: Text(c.tr('lock_offer_later'))),
        FilledButton(onPressed: () => Navigator.pop(c, true), child: Text(c.tr('lock_offer_yes'))),
      ],
    ),
  );
  await session.markLockOfferDone();
  if (yes != true || !context.mounted) return;
  final result = await AppLock.confirm(context.tr('lock_reason'));
  if (!context.mounted) return;
  switch (result) {
    case LockResult.ok:
      await session.setLockEnabled(true);
      if (context.mounted) showInfo(context, context.tr('lock_on'));
    case LockResult.unavailable:
      showInfo(context, context.tr('lock_unavailable'));
    case LockResult.failed:
      break; // annulé : l'option reste disponible dans le Profil
  }
}

/// Bas du Profil : « Verrouiller » (l'empreinte suffit pour revenir) si l'option est active,
/// puis la vraie déconnexion, qui demandera un nouveau code SMS.
class LockAndLogoutTiles extends StatelessWidget {
  const LockAndLogoutTiles({super.key});

  @override
  Widget build(BuildContext context) {
    final session = context.watch<Session>();
    return Column(
      children: [
        if (session.lockEnabled)
          ListTile(
            key: const Key('lock_now'),
            contentPadding: EdgeInsets.zero,
            leading: const Icon(Icons.lock_outline),
            title: Text(context.tr('lock_now')),
            subtitle: Text(context.tr('lock_now_sub')),
            onTap: session.lockNow,
          ),
        ListTile(
          key: const Key('logout'),
          contentPadding: EdgeInsets.zero,
          leading: const Icon(Icons.logout, color: Colors.red),
          title: Text(context.tr('logout'), style: const TextStyle(color: Colors.red)),
          subtitle: session.lockEnabled ? Text(context.tr('logout_sub')) : null,
          onTap: () async {
            if (await confirmDialog(context, context.tr('logout_confirm'))) await session.logout();
          },
        ),
      ],
    );
  }
}

/// Posé au-dessus de toute l'app : écran verrouillé au démarrage et après 1 minute en arrière-plan.
/// L'app reste dessous (rien n'est perdu), seulement cachée.
class AppLockGate extends StatefulWidget {
  const AppLockGate({super.key, required this.child});

  final Widget child;

  /// Durée hors de l'app au-delà de laquelle l'empreinte est redemandée.
  static const relockAfter = Duration(minutes: 1);

  @override
  State<AppLockGate> createState() => _AppLockGateState();
}

class _AppLockGateState extends State<AppLockGate> with WidgetsBindingObserver {
  DateTime? _leftAt;
  bool _asking = false;
  bool _autoAsked = false;
  bool _failed = false;

  @override
  void initState() {
    super.initState();
    WidgetsBinding.instance.addObserver(this);
  }

  @override
  void dispose() {
    WidgetsBinding.instance.removeObserver(this);
    super.dispose();
  }

  @override
  void didChangeAppLifecycleState(AppLifecycleState state) {
    if (state == AppLifecycleState.hidden || state == AppLifecycleState.paused) {
      // la fenêtre d'empreinte elle-même ne compte pas comme une sortie de l'app
      if (!_asking) _leftAt ??= DateTime.now();
    } else if (state == AppLifecycleState.resumed) {
      final left = _leftAt;
      _leftAt = null;
      if (left != null && DateTime.now().difference(left) >= AppLockGate.relockAfter) {
        context.read<Session>().lockNow();
      }
    }
  }

  Future<void> _unlock() async {
    if (_asking) return;
    final session = context.read<Session>();
    setState(() {
      _asking = true;
      _failed = false;
    });
    final result = await AppLock.confirm(context.tr('lock_reason'));
    if (!mounted) return;
    setState(() => _asking = false);
    switch (result) {
      case LockResult.ok:
        session.unlock();
      case LockResult.unavailable:
        // le verrouillage du téléphone a été retiré : on ouvre et on désactive l'option
        await session.setLockEnabled(false);
        session.unlock();
      case LockResult.failed:
        setState(() => _failed = true);
    }
  }

  @override
  Widget build(BuildContext context) {
    final session = context.watch<Session>();
    if (!session.locked) {
      _autoAsked = false;
      _failed = false;
    } else if (!_autoAsked) {
      _autoAsked = true;
      WidgetsBinding.instance.addPostFrameCallback((_) {
        if (mounted) _unlock();
      });
    }
    // toujours la même forme d'arbre : l'app dessous garde son état pendant le verrouillage
    return Stack(children: [
      // verrouillée : ni clavier ni lecteur d'écran n'atteignent le contenu caché
      ExcludeFocus(
        excluding: session.locked,
        child: ExcludeSemantics(excluding: session.locked, child: widget.child),
      ),
      if (session.locked) _LockView(asking: _asking, failed: _failed, onUnlock: _unlock),
    ]);
  }
}

class _LockView extends StatelessWidget {
  const _LockView({required this.asking, required this.failed, required this.onUnlock});

  final bool asking;
  final bool failed;
  final VoidCallback onUnlock;

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      key: const Key('app_lock'),
      backgroundColor: Colors.white,
      body: SafeArea(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(children: [
            const Spacer(),
            Text(AppFlavor.name,
                style: const TextStyle(fontSize: 30, fontWeight: FontWeight.w800, letterSpacing: -1)),
            const SizedBox(height: 28),
            Icon(Icons.fingerprint, size: 88, color: AppPalette.current.primary),
            const SizedBox(height: 16),
            Text(context.tr('lock_locked'),
                textAlign: TextAlign.center, style: const TextStyle(fontSize: 18, fontWeight: FontWeight.w700)),
            if (failed) ...[
              const SizedBox(height: 12),
              Text(context.tr('lock_failed'),
                  textAlign: TextAlign.center, style: const TextStyle(color: Color(0xFF555555))),
            ],
            const SizedBox(height: 24),
            FilledButton.icon(
              key: const Key('app_unlock'),
              onPressed: asking ? null : onUnlock,
              icon: const Icon(Icons.lock_open),
              label: Text(context.tr('lock_unlock')),
            ),
            const Spacer(),
            // dernier recours : se déconnecter, puis revenir avec un code SMS
            TextButton(
              onPressed: asking ? null : () => context.read<Session>().logout(),
              child: Text(context.tr('logout')),
            ),
          ]),
        ),
      ),
    );
  }
}
