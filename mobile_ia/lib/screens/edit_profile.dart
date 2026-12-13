import 'package:flutter/material.dart';
import 'package:provider/provider.dart';

import '../l10n.dart';
import '../state/session.dart';
import '../widgets/common.dart';
import '../widgets/profile_photo.dart';

/// « Modifier mon profil » : photo et nom. Le numéro ne change pas (il sert à se connecter).
class EditProfileScreen extends StatefulWidget {
  const EditProfileScreen({super.key});

  @override
  State<EditProfileScreen> createState() => _EditProfileScreenState();
}

class _EditProfileScreenState extends State<EditProfileScreen> {
  late final _name = TextEditingController(text: '${context.session.user?['full_name'] ?? ''}');
  bool _saving = false;

  @override
  void dispose() {
    _name.dispose();
    super.dispose();
  }

  Future<void> _save() async {
    final name = _name.text.trim();
    if (name.length < 2) {
      showInfo(context, context.tr('name_required'));
      return;
    }
    setState(() => _saving = true);
    final session = context.session;
    final ok = await runAction(context, () async {
      await session.api.patch('/api/auth/me/', {'full_name': name});
      await session.refreshUser();
    });
    if (!mounted) return;
    setState(() => _saving = false);
    if (!ok) return;
    showInfo(context, context.tr('saved'));
    Navigator.pop(context);
  }

  @override
  Widget build(BuildContext context) {
    final session = context.watch<Session>();
    // nom vérifié par l'équipe : seul BRICOOL peut le changer (le serveur refuse aussi)
    final locked = session.isProvider && session.verificationStatus == 'approved';
    return Scaffold(
      appBar: AppBar(title: Text(context.tr('edit_profile'))),
      body: ListView(padding: const EdgeInsets.all(16), children: [
        const ProfilePhotoEditor(),
        const SizedBox(height: 20),
        TextField(
          controller: _name,
          enabled: !locked,
          maxLength: 150,
          textCapitalization: TextCapitalization.words,
          decoration: InputDecoration(
            labelText: context.tr('full_name'),
            counterText: '',
            helperText: locked ? context.tr('name_locked') : null,
            helperMaxLines: 3,
          ),
        ),
        const SizedBox(height: 14),
        ListTile(
          contentPadding: EdgeInsets.zero,
          leading: const Icon(Icons.phone_outlined),
          title: Text(context.tr('phone_label')),
          subtitle: Text('${session.user?['phone'] ?? ''}', textDirection: TextDirection.ltr),
        ),
        const SizedBox(height: 14),
        if (!locked)
          FilledButton(
            onPressed: _saving ? null : _save,
            child: _saving
                ? const SizedBox(width: 22, height: 22, child: CircularProgressIndicator(strokeWidth: 2))
                : Text(context.tr('save')),
          ),
      ]),
    );
  }
}
