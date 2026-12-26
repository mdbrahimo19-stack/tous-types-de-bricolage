import 'dart:async';

import 'package:flutter/material.dart';
import 'package:provider/provider.dart';
import 'package:url_launcher/url_launcher.dart';

import '../api/api_client.dart';
import '../app_lock.dart';
import '../flavor.dart';
import '../l10n.dart';
import '../privacy.dart';
import '../state/session.dart';
import '../widgets/common.dart';
import '../widgets/commune_picker.dart';
import '../widgets/floating_services.dart';

/// Langues proposées, chacune écrite dans sa propre langue.
const _languageNames = [('fr', 'Français'), ('ar', 'العربية'), ('en', 'English')];

/// SMS inversé : lien qui ouvre l'application SMS avec le message déjà écrit pour le numéro BRICOOL.
Uri inboundSmsUri(Map<String, dynamic> inbound) => Uri.parse(
  'sms:${inbound['send_to']}?body=${Uri.encodeComponent('${inbound['sms_body']}')}',
);

/// Heure utilisée par l'attente du SMS inversé (remplacée dans les tests).
@visibleForTesting
DateTime Function() otpClock = DateTime.now;

/// Ouvre l'application SMS (remplacée dans les tests).
@visibleForTesting
Future<bool> Function(Uri) openSmsApp =
    (uri) => launchUrl(uri, mode: LaunchMode.externalApplication);

/// Étape 1 : numéro de téléphone. Connexion si le compte existe, sinon inscription.
class PhoneScreen extends StatefulWidget {
  const PhoneScreen({super.key});

  @override
  State<PhoneScreen> createState() => _PhoneScreenState();
}

class _PhoneScreenState extends State<PhoneScreen> {
  final _phone = TextEditingController();
  bool _busy = false;

  /// Clé stable de la carte de connexion : quand le clavier s'ouvre, l'écran passe en
  /// mode compact (autre parent). Sans cette clé, la carte serait recréée, le champ
  /// perdrait le focus, le clavier se refermerait… et on ne pourrait jamais écrire.
  final _cardKey = GlobalKey();

  Future<void> _continue() async {
    final phone = _phone.text.replaceAll(' ', '').trim();
    if (phone.length < 9) return;
    final session = context.read<Session>();
    setState(() => _busy = true);
    try {
      String purpose = 'login';
      Map<String, dynamic> otp;
      try {
        otp = await session.requestOtp(phone, 'login');
      } on ApiException catch (e) {
        if (!e.isNotFound) rethrow;
        purpose = 'registration'; // aucun compte : on inscrit
        otp = await session.requestOtp(phone, 'registration');
      }
      if (!mounted) return;
      Navigator.push(
        context,
        MaterialPageRoute(
          builder: (_) => OtpScreen(
            phone: phone,
            purpose: purpose,
            debugCode: otp['debug_code'] as String?,
            inbound: otp['mode'] == 'inbound' ? otp : null,
          ),
        ),
      );
    } catch (e) {
      if (mounted) showError(context, e);
    } finally {
      if (mounted) setState(() => _busy = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final session = context.watch<Session>();
    final theme = Theme.of(context);
    final scheme = theme.colorScheme;
    final media = MediaQuery.of(context);
    final keyboardOpen = media.viewInsets.bottom > 0;
    // hauteur réellement disponible (sans barre d'état ni clavier)
    final availH =
        media.size.height - media.padding.top - media.viewInsets.bottom;
    // peu de place (clavier ouvert, petit écran) : titre + carte seulement, défilable
    final compact = keyboardOpen || availH < 520;
    final showMarquee = !compact && availH > 640;
    const onHero = Colors.white;

    // bouton « retour » du téléphone : revenir au choix de l'espace au lieu de quitter l'app
    return PopScope(
      canPop: false,
      onPopInvokedWithResult: (didPop, _) {
        if (!didPop) session.clearRole();
      },
      child: Scaffold(
      body: DecoratedBox(
        // dégradé : orange « chantier » (BRICOOL) ou bleu nuit (BRICOOL Pro)
        decoration: BoxDecoration(
          gradient: LinearGradient(
            begin: Alignment.topCenter,
            end: Alignment.bottomCenter,
            colors: AppFlavor.heroGradient,
          ),
        ),
        child: SafeArea(
          bottom: false,
          // Structure FIXE (même colonne, même ordre) quel que soit le mode : si la carte
          // changeait de parent ou de place, le champ serait recréé et perdrait le focus.
          child: Column(
            children: [
              // --- barre du haut : serveur + langue
              Padding(
                padding: const EdgeInsets.symmetric(horizontal: 8),
                child: Row(
                  children: [
                    // retour au choix de l'espace (client / artisan)
                    IconButton(
                      tooltip: context.tr('change_space'),
                      color: onHero,
                      icon: const BackButtonIcon(),
                      onPressed: session.clearRole,
                    ),
                    IconButton(
                      tooltip: context.tr('server'),
                      color: onHero,
                      icon: const Icon(Icons.dns_outlined),
                      onPressed: () => showServerDialog(context),
                    ),
                    const Spacer(),
                    // langue : français, arabe ou anglais
                    PopupMenuButton<String>(
                      tooltip: context.tr('language'),
                      onSelected: session.setLocale,
                      itemBuilder: (_) => [
                        for (final (code, label) in _languageNames)
                          CheckedPopupMenuItem(value: code, checked: session.locale == code, child: Text(label)),
                      ],
                      child: Container(
                        padding: const EdgeInsets.symmetric(horizontal: 14, vertical: 8),
                        decoration: ShapeDecoration(
                          color: Colors.white.withValues(alpha: 0.16),
                          shape: const StadiumBorder(),
                        ),
                        child: Row(mainAxisSize: MainAxisSize.min, children: [
                          Icon(Icons.translate, size: 18, color: onHero),
                          const SizedBox(width: 8),
                          Text(
                            _languageNames.firstWhere((l) => l.$1 == session.locale, orElse: () => _languageNames.first).$2,
                            style: TextStyle(color: onHero, fontWeight: FontWeight.w600),
                          ),
                        ]),
                      ),
                    ),
                  ],
                ),
              ),

              // --- zone héros : services qui flottent autour du titre
              // (mode compact : seulement le nom de l'app, réduit si besoin)
              Expanded(
                child: compact
                    ? Center(
                        child: Padding(
                          padding: const EdgeInsets.symmetric(horizontal: 24),
                          child: FittedBox(
                            fit: BoxFit.scaleDown,
                            child: Text(
                              AppFlavor.name,
                              textAlign: TextAlign.center,
                              style: theme.textTheme.titleLarge?.copyWith(
                                color: onHero,
                                fontWeight: FontWeight.w800,
                              ),
                            ),
                          ),
                        ),
                      )
                    // titre en haut (toujours lisible), bulles dans l'espace en dessous
                    : Column(
                        children: [
                          Padding(
                            padding: const EdgeInsets.fromLTRB(24, 4, 24, 0),
                            child: Column(
                              children: [
                                Text(
                                  AppFlavor.name,
                                  textAlign: TextAlign.center,
                                  style: theme.textTheme.headlineMedium
                                      ?.copyWith(
                                        color: onHero,
                                        fontWeight: FontWeight.w800,
                                        height: 1.1,
                                        shadows: const [
                                          Shadow(
                                            color: Colors.black26,
                                            blurRadius: 12,
                                            offset: Offset(0, 3),
                                          ),
                                        ],
                                      ),
                                ),
                                const SizedBox(height: 8),
                                Text(
                                  context.tr(AppFlavor.isPro ? 'welcome_title_pro' : 'welcome_title'),
                                  textAlign: TextAlign.center,
                                  style: theme.textTheme.titleMedium?.copyWith(
                                    color: onHero.withValues(alpha: 0.95),
                                    fontWeight: FontWeight.w600,
                                  ),
                                ),
                              ],
                            ),
                          ),
                          const Expanded(
                            child: Padding(
                              padding: EdgeInsets.fromLTRB(16, 12, 16, 8),
                              child: FloatingServices(),
                            ),
                          ),
                        ],
                      ),
              ),

              // --- tous les services, en deux bandeaux qui défilent en sens inverse
              if (showMarquee) ...[
                const ServicesMarquee(),
                const SizedBox(height: 8),
                ServicesMarquee(
                  reverse: true,
                  offset: kServices.length ~/ 2,
                  speed: 22,
                ),
                const SizedBox(height: 18),
              ],

              // --- carte de connexion
              Container(
                key: _cardKey,
                width: double.infinity,
                decoration: BoxDecoration(
                  color: scheme.surface,
                  borderRadius: const BorderRadius.vertical(
                    top: Radius.circular(28),
                  ),
                  boxShadow: const [
                    BoxShadow(
                      color: Colors.black26,
                      blurRadius: 24,
                      offset: Offset(0, -4),
                    ),
                  ],
                ),
                padding: EdgeInsets.fromLTRB(
                  24,
                  24,
                  24,
                  16 + MediaQuery.paddingOf(context).bottom,
                ),
                child: Column(
                  mainAxisSize: MainAxisSize.min,
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    if (!compact) ...[
                      Text(
                        context.tr(AppFlavor.isPro ? 'welcome_sub_pro' : 'welcome_sub'),
                        textAlign: TextAlign.center,
                        style: theme.textTheme.bodyMedium?.copyWith(
                          color: scheme.onSurfaceVariant,
                        ),
                      ),
                      const SizedBox(height: 18),
                    ],
                    // clé fixe : le champ reste le même widget même si le texte
                    // au-dessus disparaît (mode compact) -> il garde le focus
                    TextField(
                      key: const ValueKey('phone-field'),
                      controller: _phone,
                      keyboardType: TextInputType.phone,
                      textDirection: TextDirection.ltr,
                      decoration: InputDecoration(
                        labelText: context.tr('phone_label'),
                        hintText: context.tr('phone_hint'),
                        prefixIcon: const Icon(Icons.phone_iphone),
                        filled: true,
                        fillColor: scheme.surfaceContainerHighest.withValues(
                          alpha: 0.5,
                        ),
                        border: OutlineInputBorder(
                          borderRadius: BorderRadius.circular(16),
                        ),
                      ),
                      onSubmitted: (_) => _continue(),
                    ),
                    const SizedBox(height: 14),
                    FilledButton(
                      key: const ValueKey('continue-button'),
                      style: FilledButton.styleFrom(
                        minimumSize: const Size.fromHeight(54),
                        shape: RoundedRectangleBorder(
                          borderRadius: BorderRadius.circular(16),
                        ),
                        textStyle: const TextStyle(
                          fontSize: 17,
                          fontWeight: FontWeight.w700,
                        ),
                      ),
                      onPressed: _busy ? null : _continue,
                      child: _busy
                          ? const SizedBox(
                              width: 22,
                              height: 22,
                              child: CircularProgressIndicator(strokeWidth: 2),
                            )
                          : Text(context.tr('continue')),
                    ),
                    if (!compact) ...[
                      const SizedBox(height: 16),
                      Wrap(
                        alignment: WrapAlignment.spaceEvenly,
                        spacing: 12,
                        runSpacing: 6,
                        children: [
                          _Trust(
                            Icons.verified_user,
                            context.tr('trust_verified'),
                          ),
                          _Trust(
                            Icons.request_quote,
                            context.tr('trust_quotes'),
                          ),
                          _Trust(Icons.reviews, context.tr('trust_reviews')),
                        ],
                      ),
                    ],
                  ],
                ),
              ),
            ],
          ),
        ),
      ),
    ),
    );
  }
}

/// Petit argument de confiance sous le bouton (icône + texte).
class _Trust extends StatelessWidget {
  const _Trust(this.icon, this.text);

  final IconData icon;
  final String text;

  @override
  Widget build(BuildContext context) {
    final color = Theme.of(context).colorScheme.primary;
    return Row(
      mainAxisSize: MainAxisSize.min,
      children: [
        Icon(icon, size: 16, color: color),
        const SizedBox(width: 4),
        Text(text, style: Theme.of(context).textTheme.labelMedium),
      ],
    );
  }
}

/// Étape 2 : code OTP (+ nom et rôle pour une inscription).
class OtpScreen extends StatefulWidget {
  const OtpScreen({
    super.key,
    required this.phone,
    required this.purpose,
    this.debugCode,
    this.inbound,
  });

  final String phone;
  final String purpose;
  final String? debugCode;

  /// « SMS inversé » : token, code, send_to, sms_body, expires_in. L'utilisateur envoie alors
  /// lui-même le code au numéro BRICOOL. Null = le code est envoyé par BRICOOL.
  final Map<String, dynamic>? inbound;

  @override
  State<OtpScreen> createState() => _OtpScreenState();
}

class _OtpScreenState extends State<OtpScreen> {
  final _form = GlobalKey<FormState>();
  late final _code = TextEditingController(text: widget.debugCode ?? '');
  final _name = TextEditingController();
  bool _busy = false;
  bool _privacyAccepted = false;
  bool _termsAccepted = false;
  CommuneChoice? _commune;

  // --- SMS inversé
  static const _hintAfter = Duration(seconds: 30);
  Timer? _timer;
  DateTime? _deadline;
  DateTime? _waitingSince;
  bool _checking = false;
  bool _expired = false;

  bool get _isInbound => widget.inbound != null;
  bool get _waiting => _waitingSince != null;
  bool get _showHint =>
      _waiting && otpClock().difference(_waitingSince!) >= _hintAfter;

  @override
  void initState() {
    super.initState();
    if (_isInbound) {
      final seconds = widget.inbound!['expires_in'] as int? ?? 600;
      _deadline = otpClock().add(Duration(seconds: seconds));
    }
  }

  @override
  void dispose() {
    _timer?.cancel();
    _code.dispose();
    _name.dispose();
    super.dispose();
  }

  Future<bool> _submit() => context.read<Session>().verifyOtp(
    phone: widget.phone,
    code: _code.text.trim(),
    purpose: widget.purpose,
    inboundToken: widget.inbound?['token'] as String?,
    fullName: _name.text.trim(),
    acceptPrivacy: _privacyAccepted,
    acceptClientTerms: _termsAccepted,
    communeId: _commune?.id,
    latitude: _commune?.fix?.latitude,
    longitude: _commune?.fix?.longitude,
  );

  /// Ouvre l'application SMS avec le message déjà écrit, puis attend sa réception.
  Future<void> _sendInbound() async {
    setState(() => _waitingSince ??= otpClock());
    _timer ??= Timer.periodic(const Duration(seconds: 3), (_) => _check());
    var opened = false;
    try {
      opened = await openSmsApp(inboundSmsUri(widget.inbound!));
    } catch (_) {
      // pas d'application SMS : l'utilisateur envoie le code affiché lui-même
    }
    if (!opened && mounted) showInfo(context, context.tr('inbound_failed'));
  }

  Future<void> _check() async {
    if (_checking || !mounted) return;
    if (otpClock().isAfter(_deadline!)) {
      _stopWaiting();
      return;
    }
    setState(() {}); // fait apparaître le conseil après 30 secondes
    _checking = true;
    try {
      final done = await _submit();
      if (done && mounted) {
        _timer?.cancel();
        await offerAppLock(context);
        if (mounted) Navigator.of(context).popUntil((r) => r.isFirst);
      }
    } on ApiException catch (e) {
      // un refus (4xx) est définitif ; réseau coupé ou serveur occupé : on réessaie
      final status = e.status ?? 0;
      if (mounted && status >= 400 && status < 500 && status != 429) {
        _stopWaiting();
        showError(context, e);
      }
    } catch (_) {
      // erreur passagère : nouvelle tentative dans 3 secondes
    } finally {
      _checking = false;
    }
  }

  void _stopWaiting() {
    _timer?.cancel();
    setState(() {
      _waitingSince = null;
      _expired = true;
    });
  }

  List<Widget> _inboundHeader(BuildContext context) => [
    Text(context.tr('inbound_help', {'phone': widget.phone})),
    const SizedBox(height: 16),
    Center(
      child: SelectableText(
        '${widget.inbound!['sms_body']}',
        textDirection: TextDirection.ltr,
        style: Theme.of(context).textTheme.headlineMedium,
      ),
    ),
    const SizedBox(height: 8),
    Center(
      child: Text(
        context.tr('inbound_to', {'number': widget.inbound!['send_to']}),
      ),
    ),
    const SizedBox(height: 20),
  ];

  List<Widget> _inboundActions(BuildContext context) => [
    if (_expired)
      Text(
        context.tr('inbound_expired'),
        style: TextStyle(color: Theme.of(context).colorScheme.error),
      )
    else
      FilledButton.icon(
        onPressed: _verify,
        icon: const Icon(Icons.sms),
        label: Text(
          context.tr(_waiting ? 'inbound_send_again' : 'inbound_send'),
        ),
      ),
    if (_waiting) ...[
      const SizedBox(height: 20),
      const LinearProgressIndicator(),
      const SizedBox(height: 8),
      Text(context.tr('inbound_waiting'), textAlign: TextAlign.center),
    ],
    if (_showHint) ...[
      const SizedBox(height: 12),
      Text(
        context.tr('inbound_check_number', {'phone': widget.phone}),
        textAlign: TextAlign.center,
      ),
    ],
    if (_showHint || _expired)
      TextButton(
        onPressed: () => Navigator.of(context).pop(),
        child: Text(context.tr('inbound_fix_number')),
      ),
  ];

  bool get _isRegistration => widget.purpose == 'registration';

  Future<void> _verify() async {
    if (!_form.currentState!.validate()) return;
    if (_isRegistration && _commune == null) {
      showInfo(context, context.tr('commune_required'));
      return;
    }
    if (_isRegistration && !_privacyAccepted) {
      showInfo(context, context.tr('privacy_required_msg'));
      return;
    }
    if (_isRegistration && !AppFlavor.isPro && !_termsAccepted) {
      showInfo(context, context.tr('client_terms_required_msg'));
      return;
    }
    if (_isInbound) return _sendInbound();
    setState(() => _busy = true);
    final ok = await runAction(context, () async {
      await _submit();
    });
    if (!mounted) return;
    setState(() => _busy = false);
    if (!ok) return;
    await offerAppLock(context);
    if (mounted) Navigator.of(context).popUntil((r) => r.isFirst);
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Text(
          _isRegistration ? context.tr('new_account') : context.tr('otp_title'),
        ),
      ),
      body: Form(
        key: _form,
        child: ListView(
          padding: const EdgeInsets.all(24),
          children: [
            if (_isInbound)
              ..._inboundHeader(context)
            else ...[
              Text(context.tr('otp_sent_to', {'phone': widget.phone})),
              if (widget.debugCode != null) ...[
                const SizedBox(height: 8),
                Text(
                  context.tr('dev_code', {'code': widget.debugCode}),
                  style: const TextStyle(color: Colors.deepOrange),
                ),
              ],
              const SizedBox(height: 20),
              TextFormField(
                controller: _code,
                keyboardType: TextInputType.number,
                textDirection: TextDirection.ltr,
                maxLength: 6,
                decoration: InputDecoration(
                  labelText: context.tr('otp_code'),
                  prefixIcon: const Icon(Icons.sms),
                ),
                validator: (v) =>
                    (v ?? '').trim().length < 4 ? context.tr('required') : null,
              ),
            ],
            if (_isRegistration) ...[
              TextFormField(
                controller: _name,
                textCapitalization: TextCapitalization.words,
                decoration: InputDecoration(
                  labelText: context.tr('full_name'),
                  prefixIcon: const Icon(Icons.person),
                ),
                validator: (v) =>
                    (v ?? '').trim().isEmpty ? context.tr('required') : null,
              ),
              const SizedBox(height: 16),
              CommunePicker(
                api: context.read<Session>().api,
                forProvider: AppFlavor.isPro,
                onChanged: (c) => setState(() => _commune = c),
              ),
              const SizedBox(height: 12),
              PrivacyCheckbox(
                value: _privacyAccepted,
                onChanged: (v) => setState(() => _privacyAccepted = v),
              ),
              // l'artisan accepte ses propres conditions sur l'écran suivant
              if (!AppFlavor.isPro)
                ClientTermsCheckbox(
                  value: _termsAccepted,
                  onChanged: (v) => setState(() => _termsAccepted = v),
                ),
            ],
            const SizedBox(height: 20),
            if (_isInbound)
              ..._inboundActions(context)
            else
              FilledButton(
                onPressed: _busy ? null : _verify,
                child: _busy
                    ? const SizedBox(
                        width: 22,
                        height: 22,
                        child: CircularProgressIndicator(strokeWidth: 2),
                      )
                    : Text(context.tr('verify')),
              ),
          ],
        ),
      ),
    );
  }
}
