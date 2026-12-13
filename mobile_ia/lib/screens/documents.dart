import 'dart:io';

import 'package:flutter/material.dart';
import 'package:image_picker/image_picker.dart';

import '../api/api_client.dart';
import '../l10n.dart';
import '../theme.dart';
import '../widgets/common.dart';
import '../widgets/profile_photo.dart';

const _maxDiplomas = 3;

/// Vrai s'il manque une pièce demandée (identité recto ou verso) ou si une pièce a été refusée.
bool documentsIncomplete(List<Json> docs) {
  bool has(String kind) => docs.any((d) => d['kind'] == kind);
  return !has('id_front') || !has('id_back') || docs.any((d) => d['status'] == 'rejected');
}

/// Pièces de l'artisan à faire vérifier par l'équipe : identité, métier, diplômes.
/// L'application n'affiche jamais les images déjà envoyées : seule l'équipe peut les ouvrir.
class DocumentsScreen extends StatefulWidget {
  const DocumentsScreen({super.key});

  @override
  State<DocumentsScreen> createState() => _DocumentsScreenState();
}

class _DocumentsScreenState extends State<DocumentsScreen> {
  final _view = GlobalKey<LoadViewState<List<Json>>>();
  String? _sending; // type de la pièce en cours d'envoi

  Future<void> _send(String kind) async {
    final source = await pickPhotoSource(context);
    if (source == null || !mounted) return;
    final picked = await ImagePicker().pickImage(source: source, maxWidth: 2000, maxHeight: 2000, imageQuality: 88);
    if (picked == null || !mounted) return;
    setState(() => _sending = kind);
    final ok = await runAction(
      context,
      () => context.api
          .upload('/api/auth/me/documents/', fileField: 'file', file: File(picked.path), fields: {'kind': kind}),
    );
    if (!mounted) return;
    setState(() => _sending = null);
    if (ok) {
      showInfo(context, context.tr('doc_sent'));
      _view.currentState?.reload();
    }
  }

  Future<void> _delete(Json doc) async {
    if (!await confirmDialog(context, context.tr('doc_delete_confirm')) || !mounted) return;
    final ok = await runAction(context, () => context.api.delete('/api/auth/me/documents/${doc['id']}/'));
    if (ok) _view.currentState?.reload();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(context.tr('docs_title'))),
      body: LoadView<List<Json>>(
        key: _view,
        load: () => context.api.list('/api/auth/me/documents/'),
        builder: (context, docs, _) {
          List<Json> of(String kind) => docs.where((d) => d['kind'] == kind).toList();
          final diplomas = of('diploma');
          return ListView(padding: const EdgeInsets.all(16), children: [
            Text(context.tr('docs_intro'), style: const TextStyle(height: 1.5)),
            const SizedBox(height: 12),
            Container(
              padding: const EdgeInsets.all(12),
              color: AppPalette.tile,
              child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                const Icon(Icons.lock_outline, size: 20),
                const SizedBox(width: 10),
                Expanded(child: Text(context.tr('docs_privacy'), style: const TextStyle(fontSize: 13, height: 1.45))),
              ]),
            ),
            const SizedBox(height: 16),
            _card('id_front', of('id_front').firstOrNull, required: true),
            _card('id_back', of('id_back').firstOrNull, required: true),
            _card('trade', of('trade').firstOrNull),
            for (final d in diplomas) _card('diploma', d),
            if (diplomas.length < _maxDiplomas) _card('diploma', null),
          ]);
        },
      ),
    );
  }

  Widget _card(String kind, Json? doc, {bool required = false}) {
    final p = AppPalette.current;
    final status = doc?['status'] as String?;
    final reason = '${doc?['reject_reason'] ?? ''}';
    final accepted = status == 'approved';
    // un diplôme s'ajoute ou se supprime ; les autres pièces se remplacent
    final canSend = !accepted && (kind != 'diploma' || doc == null);
    return Card(
      margin: const EdgeInsets.only(bottom: 12),
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Row(children: [
            Expanded(child: Text(context.tr('doc_$kind'), style: const TextStyle(fontWeight: FontWeight.w700))),
            const SizedBox(width: 8),
            if (status != null)
              StatusChip(status: status, prefix: 'ds')
            else
              Text(context.tr(required ? 'to_complete' : 'optional'),
                  style: TextStyle(
                      fontSize: 12, fontWeight: FontWeight.w600, color: required ? AppPalette.red : p.muted)),
          ]),
          if (status == 'rejected')
            Padding(
              padding: const EdgeInsets.only(top: 6),
              child: Text(reason.isEmpty ? context.tr('doc_resend') : reason,
                  style: const TextStyle(color: AppPalette.red)),
            ),
          if (doc != null)
            Padding(
              padding: const EdgeInsets.only(top: 4),
              child: Text(formatDate(context, doc['created_at']), style: TextStyle(fontSize: 12, color: p.muted)),
            ),
          if (!accepted)
            OverflowBar(alignment: MainAxisAlignment.end, children: [
              if (doc != null) TextButton(onPressed: () => _delete(doc), child: Text(context.tr('doc_delete'))),
              if (canSend)
                _sending == kind
                    ? const Padding(
                        padding: EdgeInsets.all(12),
                        child: SizedBox(width: 22, height: 22, child: CircularProgressIndicator(strokeWidth: 2)),
                      )
                    : TextButton.icon(
                        key: Key('send_$kind'),
                        icon: const Icon(Icons.photo_camera_outlined),
                        label: Text(context.tr(doc == null ? 'doc_add' : 'doc_replace')),
                        onPressed: _sending != null ? null : () => _send(kind),
                      ),
            ]),
        ]),
      ),
    );
  }
}
