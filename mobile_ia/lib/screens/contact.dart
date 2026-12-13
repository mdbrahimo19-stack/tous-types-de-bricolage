import 'package:flutter/material.dart';

import '../api/api_client.dart';
import '../l10n.dart';
import '../theme.dart';
import '../widgets/common.dart';

const _topics = ['account', 'mission', 'payment', 'bug', 'other'];

/// « Nous contacter » : écrire à l'équipe BRICOOL et lire ses réponses.
class ContactScreen extends StatefulWidget {
  const ContactScreen({super.key});

  @override
  State<ContactScreen> createState() => _ContactScreenState();
}

class _ContactScreenState extends State<ContactScreen> {
  final _body = TextEditingController();
  String _topic = 'account';
  bool _sending = false;
  List<Json> _messages = const [];

  @override
  void initState() {
    super.initState();
    _load();
  }

  @override
  void dispose() {
    _body.dispose();
    super.dispose();
  }

  Future<void> _load() async {
    try {
      final rows = await context.api.list('/api/auth/contact/');
      if (mounted) setState(() => _messages = rows);
    } catch (e) {
      if (mounted) showError(context, e);
    }
  }

  Future<void> _send() async {
    final text = _body.text.trim();
    if (text.length < 5) {
      showInfo(context, context.tr('contact_too_short'));
      return;
    }
    setState(() => _sending = true);
    final ok = await runAction(
        context, () => context.api.post('/api/auth/contact/', {'topic': _topic, 'body': text}));
    if (!mounted) return;
    setState(() => _sending = false);
    if (!ok) return;
    _body.clear();
    FocusScope.of(context).unfocus();
    showInfo(context, context.tr('contact_sent'));
    _load();
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(title: Text(context.tr('contact_title'))),
      body: RefreshIndicator(
        onRefresh: _load,
        child: ListView(padding: const EdgeInsets.all(16), children: [
          Text(context.tr('contact_intro'), style: const TextStyle(height: 1.5)),
          const SizedBox(height: 14),
          DropdownButtonFormField<String>(
            initialValue: _topic,
            isExpanded: true,
            decoration: InputDecoration(labelText: context.tr('contact_topic')),
            items: [for (final t in _topics) DropdownMenuItem(value: t, child: Text(context.tr('topic_$t')))],
            onChanged: (v) => setState(() => _topic = v ?? _topic),
          ),
          const SizedBox(height: 10),
          TextField(
            controller: _body,
            minLines: 4,
            maxLines: 8,
            maxLength: 1000,
            decoration: InputDecoration(labelText: context.tr('contact_message'), alignLabelWithHint: true),
          ),
          const SizedBox(height: 6),
          FilledButton(
            onPressed: _sending ? null : _send,
            child: _sending
                ? const SizedBox(width: 22, height: 22, child: CircularProgressIndicator(strokeWidth: 2))
                : Text(context.tr('send')),
          ),
          if (_messages.isNotEmpty) SectionTitle(context.tr('contact_history')),
          for (final m in _messages) _MessageCard(m),
        ]),
      ),
    );
  }
}

class _MessageCard extends StatelessWidget {
  const _MessageCard(this.message);

  final Json message;

  @override
  Widget build(BuildContext context) {
    final p = AppPalette.current;
    final reply = '${message['reply'] ?? ''}';
    return Card(
      margin: const EdgeInsets.only(bottom: 12),
      child: Padding(
        padding: const EdgeInsets.all(14),
        child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
          Text('${context.tr('topic_${message['topic']}')} · ${formatDate(context, message['created_at'])}',
              style: TextStyle(fontSize: 12, color: p.muted)),
          const SizedBox(height: 4),
          Text('${message['body']}'),
          const SizedBox(height: 10),
          if (reply.isEmpty)
            Text(context.tr('contact_waiting'), style: TextStyle(fontSize: 13, color: p.muted))
          else
            Container(
              width: double.infinity,
              padding: const EdgeInsets.all(12),
              color: AppPalette.successSoft,
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text(context.tr('contact_reply'),
                    style: const TextStyle(fontSize: 12, fontWeight: FontWeight.w700, color: AppPalette.success)),
                const SizedBox(height: 4),
                Text(reply),
              ]),
            ),
        ]),
      ),
    );
  }
}
