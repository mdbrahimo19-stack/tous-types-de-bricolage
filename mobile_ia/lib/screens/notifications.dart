import 'package:flutter/material.dart';

import '../api/api_client.dart';
import '../l10n.dart';
import '../push.dart';
import '../theme.dart';
import '../widgets/common.dart';
import 'client.dart';
import 'contact.dart';
import 'documents.dart';
import 'points.dart';
import 'provider.dart';
import 'shared.dart';

/// Cloche avec le nombre de notifications non lues ; ouvre la liste.
class NotificationBell extends StatefulWidget {
  const NotificationBell({super.key, this.color});

  final Color? color;

  @override
  State<NotificationBell> createState() => _NotificationBellState();
}

class _NotificationBellState extends State<NotificationBell> {
  int _unread = 0;

  @override
  void initState() {
    super.initState();
    Push.received.addListener(_load); // une notification arrive pendant que l'app est ouverte
    _load();
  }

  @override
  void dispose() {
    Push.received.removeListener(_load);
    super.dispose();
  }

  Future<void> _load() async {
    try {
      final data = await context.api.get('/api/notifications/unread_count/') as Map;
      if (mounted) setState(() => _unread = (toNum(data['unread']) ?? 0).toInt());
    } catch (_) {
      // hors ligne : la cloche reste affichée, sans nombre
    }
  }

  @override
  Widget build(BuildContext context) {
    return IconButton(
      key: const Key('notification_bell'),
      tooltip: context.tr('notifications'),
      color: widget.color,
      icon: Badge(
        isLabelVisible: _unread > 0,
        label: Text(_unread > 99 ? '99+' : '$_unread'),
        child: const Icon(Icons.notifications_none, size: 27),
      ),
      onPressed: () async {
        await Navigator.push(context, MaterialPageRoute(builder: (_) => const NotificationsScreen()));
        _load();
      },
    );
  }
}

IconData _iconFor(String type) => switch (type) {
      'request_nearby' || 'request_no_provider' => Icons.place_outlined,
      'quote_received' || 'quote_accepted' || 'quote_rejected' => Icons.request_quote_outlined,
      'new_message' || 'contact_reply' => Icons.chat_bubble_outline,
      'mission_scheduled' => Icons.event_outlined,
      'mission_started' => Icons.where_to_vote_outlined,
      'mission_completed' || 'attendance_question' => Icons.help_outline,
      'work_confirmed' || 'work_auto_confirmed' || 'account_approved' => Icons.check_circle_outline,
      'payment_declared' || 'payment_approved' || 'payment_rejected' => Icons.payments_outlined,
      'review_received' => Icons.star_outline_rounded,
      'document_rejected' => Icons.badge_outlined,
      'account_blocked' || 'account_suspended' || 'account_rejected' => Icons.lock_outline,
      'mission_cancelled' || 'no_show_reported' || 'work_not_done' || 'absence_contested' => Icons.error_outline,
      _ => Icons.notifications_none,
    };

/// Écran à ouvrir pour une notification ; null = rien de plus à montrer.
Future<Widget?> _screenFor(ApiClient api, Json n) async {
  final data = (n['data'] as Map?) ?? const {};
  final conversation = data['conversation_id'];
  final mission = data['mission_id'];
  final request = data['request_id'];
  switch (n['type']) {
    case 'account_blocked' || 'payment_approved' || 'payment_rejected':
      return const PointsScreen();
    case 'document_rejected' || 'account_rejected':
      return const DocumentsScreen();
    case 'contact_reply' || 'account_suspended':
      return const ContactScreen();
    case 'quote_rejected':
      return const MyQuotesScreen();
    case 'request_nearby' when request != null:
      return FeedDetailScreen(item: (await api.get('/api/feed/$request/') as Map).cast<String, dynamic>());
  }
  if (conversation != null) {
    return ChatScreen(
        conversation: (await api.get('/api/conversations/$conversation/') as Map).cast<String, dynamic>());
  }
  if (mission is int) return MissionDetailScreen(missionId: mission);
  if (request is int) return RequestDetailScreen(requestId: request);
  return null;
}

/// Toutes les notifications reçues (gardées 180 jours). Toucher une ligne ouvre l'écran concerné.
class NotificationsScreen extends StatefulWidget {
  const NotificationsScreen({super.key});

  @override
  State<NotificationsScreen> createState() => _NotificationsScreenState();
}

class _NotificationsScreenState extends State<NotificationsScreen> {
  final _items = <Json>[];
  bool _loading = true;
  bool _hasMore = false;
  bool _opening = false;
  int _page = 1;
  Object? _error;

  bool get _anyUnread => _items.any((n) => n['is_read'] != true);

  @override
  void initState() {
    super.initState();
    _load(1);
  }

  Future<void> _load(int page) async {
    try {
      final data = await context.api.get('/api/notifications/', query: {'page': '$page'}) as Map;
      final rows = (data['results'] as List).cast<Map>().map((e) => e.cast<String, dynamic>());
      if (!mounted) return;
      setState(() {
        if (page == 1) _items.clear();
        _items.addAll(rows);
        _page = page;
        _hasMore = data['next'] != null;
        _error = null;
        _loading = false;
      });
    } catch (e) {
      if (!mounted) return;
      if (_items.isNotEmpty) showError(context, e);
      setState(() {
        _error = e;
        _loading = false;
      });
    }
  }

  Future<void> _readAll() async {
    final ok = await runAction(context, () => context.api.post('/api/notifications/read_all/'));
    if (!ok || !mounted) return;
    setState(() {
      for (final n in _items) {
        n['is_read'] = true;
      }
    });
  }

  Future<void> _open(Json n) async {
    if (_opening) return; // double appui : un seul écran
    _opening = true;
    try {
      final api = context.api;
      if (n['is_read'] != true) {
        await api.post('/api/notifications/${n['id']}/read/');
        if (mounted) setState(() => n['is_read'] = true);
      }
      final screen = await _screenFor(api, n);
      if (screen != null && mounted) {
        await Navigator.push(context, MaterialPageRoute(builder: (_) => screen));
      }
    } on ApiException catch (e) {
      if (!mounted) return;
      if (e.status == 404) {
        showInfo(context, context.tr('notif_gone')); // demande déjà prise ou fermée depuis
      } else {
        showError(context, e);
      }
    } finally {
      _opening = false;
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        title: Text(context.tr('notifications')),
        actions: [
          if (_anyUnread)
            IconButton(
              key: const Key('notifications_read_all'),
              tooltip: context.tr('notif_read_all'),
              icon: const Icon(Icons.done_all),
              onPressed: _readAll,
            ),
        ],
      ),
      body: _loading
          ? const Center(child: CircularProgressIndicator())
          : RefreshIndicator(onRefresh: () => _load(1), child: _list()),
    );
  }

  Widget _list() {
    final error = _error;
    if (error != null && _items.isEmpty) {
      return EmptyState(
        icon: Icons.cloud_off,
        text: error is ApiException ? error.message : context.tr('error_generic'),
        action: FilledButton.tonal(onPressed: () => _load(1), child: Text(context.tr('retry'))),
      );
    }
    if (_items.isEmpty) return EmptyState(icon: Icons.notifications_none, text: context.tr('notif_empty'));
    return ListView.separated(
      physics: const AlwaysScrollableScrollPhysics(),
      itemCount: _items.length + (_hasMore ? 1 : 0),
      separatorBuilder: (_, _) => const Divider(height: 1),
      itemBuilder: (context, i) {
        if (i == _items.length) {
          return TextButton(onPressed: () => _load(_page + 1), child: Text(context.tr('see_more')));
        }
        return _tile(_items[i]);
      },
    );
  }

  Widget _tile(Json n) {
    final p = AppPalette.current;
    final unread = n['is_read'] != true;
    final body = '${n['body'] ?? ''}';
    return ListTile(
      tileColor: unread ? AppPalette.tile : null,
      leading: Icon(_iconFor('${n['type']}'), color: unread ? p.primary : p.muted),
      title: Text('${n['title']}', style: TextStyle(fontWeight: unread ? FontWeight.w700 : FontWeight.w500)),
      subtitle: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
        if (body.isNotEmpty) Text(body),
        Text(formatDate(context, n['created_at']), style: TextStyle(fontSize: 12, color: p.muted)),
      ]),
      // pas seulement la couleur : un point indique aussi « non lu »
      trailing: unread ? Icon(Icons.circle, size: 10, color: p.primary, semanticLabel: context.tr('unread')) : null,
      onTap: () => _open(n),
    );
  }
}
