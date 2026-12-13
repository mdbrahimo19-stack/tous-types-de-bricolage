import 'dart:io';

import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';
import 'package:provider/provider.dart';

import '../l10n.dart';
import '../state/session.dart';
import '../theme.dart';
import 'avatar.dart';
import 'common.dart';

/// « Prendre une photo » ou « Choisir dans la galerie » ; null si la personne ferme la feuille.
Future<ImageSource?> pickPhotoSource(BuildContext context) {
  return showModalBottomSheet<ImageSource>(
    context: context,
    showDragHandle: true,
    builder: (ctx) => SafeArea(
      child: Column(mainAxisSize: MainAxisSize.min, children: [
        ListTile(
          leading: const Icon(Icons.photo_camera_outlined),
          title: Text(ctx.tr('photo_camera')),
          onTap: () => Navigator.pop(ctx, ImageSource.camera),
        ),
        ListTile(
          leading: const Icon(Icons.photo_library_outlined),
          title: Text(ctx.tr('photo_gallery')),
          onTap: () => Navigator.pop(ctx, ImageSource.gallery),
        ),
      ]),
    ),
  );
}

/// Photo de profil (artisan ou client) + boutons pour la changer ou la retirer.
class ProfilePhotoEditor extends StatefulWidget {
  const ProfilePhotoEditor({super.key});

  @override
  State<ProfilePhotoEditor> createState() => _ProfilePhotoEditorState();
}

class _ProfilePhotoEditorState extends State<ProfilePhotoEditor> {
  bool _busy = false;

  Future<void> _change() async {
    final source = await pickPhotoSource(context);
    if (source == null || !mounted) return;
    final picked = await ImagePicker().pickImage(
      source: source,
      maxWidth: 900,
      imageQuality: 85,
      preferredCameraDevice: CameraDevice.front,
    );
    if (picked == null || !mounted) return;
    final api = context.api;
    await _run(
      () => api.upload('/api/auth/me/photo/', fileField: 'photo', file: File(picked.path)),
      'photo_saved',
    );
  }

  Future<void> _remove() async {
    final api = context.api;
    await _run(() => api.delete('/api/auth/me/photo/'), 'photo_removed');
  }

  Future<void> _run(Future<void> Function() action, String doneKey) async {
    setState(() => _busy = true);
    final session = context.read<Session>();
    final ok = await runAction(context, () async {
      await action();
      await session.refreshUser();
    });
    if (!mounted) return;
    setState(() => _busy = false);
    if (ok) showInfo(context, context.tr(doneKey));
  }

  @override
  Widget build(BuildContext context) {
    final session = context.watch<Session>();
    final user = session.user ?? const {};
    final photo = user['photo'] as String?;
    final p = AppPalette.current;
    return Column(children: [
      PersonAvatar(
        name: '${user['full_name'] ?? ''}',
        photoUrl: photo,
        size: 96,
        verified: session.asProvider && session.verificationStatus == 'approved',
      ),
      const SizedBox(height: 8),
      _busy
          ? const Padding(padding: EdgeInsets.all(12), child: CircularProgressIndicator())
          : Wrap(alignment: WrapAlignment.center, children: [
              TextButton.icon(
                onPressed: _change,
                icon: const Icon(Icons.add_a_photo_outlined),
                label: Text(context.tr(photo == null ? 'photo_add' : 'photo_change')),
              ),
              if (photo != null) TextButton(onPressed: _remove, child: Text(context.tr('photo_remove'))),
            ]),
      Text(context.tr(session.asProvider ? 'photo_hint' : 'photo_hint_client'),
          textAlign: TextAlign.center, style: TextStyle(fontSize: 12.5, color: p.muted)),
    ]);
  }
}
