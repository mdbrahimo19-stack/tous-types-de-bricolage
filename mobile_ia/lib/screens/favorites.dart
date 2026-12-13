import 'package:flutter/material.dart';

import '../api/api_client.dart';
import '../l10n.dart';
import '../theme.dart';
import '../widgets/avatar.dart';
import '../widgets/common.dart';
import 'provider_profile.dart';

/// Cœur pour ajouter ou retirer un artisan des favoris (espace client).
class FavoriteButton extends StatefulWidget {
  const FavoriteButton({super.key, required this.providerId, required this.initial, this.color, this.onChanged});

  final int providerId;
  final bool initial;
  final Color? color;
  final VoidCallback? onChanged;

  @override
  State<FavoriteButton> createState() => _FavoriteButtonState();
}

class _FavoriteButtonState extends State<FavoriteButton> {
  late bool _on = widget.initial;
  bool _busy = false;

  Future<void> _toggle() async {
    if (_busy) return;
    _busy = true;
    final value = !_on;
    setState(() => _on = value);
    final api = context.api;
    final ok = await runAction(
      context,
      () => value
          ? api.post('/api/favorites/', {'provider': widget.providerId})
          : api.delete('/api/favorites/${widget.providerId}/'),
    );
    _busy = false;
    if (!mounted) return;
    if (!ok) {
      setState(() => _on = !value);
      return;
    }
    showInfo(context, context.tr(value ? 'favorite_added' : 'favorite_removed'));
    widget.onChanged?.call();
  }

  @override
  Widget build(BuildContext context) {
    return IconButton(
      tooltip: context.tr(_on ? 'favorite_remove' : 'favorite_add'),
      color: widget.color ?? AppPalette.red,
      icon: Icon(_on ? Icons.favorite : Icons.favorite_border),
      onPressed: _toggle,
    );
  }
}

/// « Mes artisans favoris » : la liste gardée par le client.
class FavoritesScreen extends StatelessWidget {
  const FavoritesScreen({super.key});

  @override
  Widget build(BuildContext context) {
    final p = AppPalette.current;
    return Scaffold(
      appBar: AppBar(title: Text(context.tr('favorites_title'))),
      body: LoadView<List<Json>>(
        load: () => context.api.list('/api/favorites/'),
        builder: (context, items, reload) {
          if (items.isEmpty) return EmptyState(icon: Icons.favorite_border, text: context.tr('favorites_empty'));
          return ListView.separated(
            itemCount: items.length,
            separatorBuilder: (_, _) => const Divider(height: 1),
            itemBuilder: (context, i) {
              final pro = items[i];
              final business = '${pro['business_name'] ?? ''}';
              final name = business.isNotEmpty ? business : '${pro['full_name'] ?? ''}';
              final trades = (pro['categories'] as List? ?? const []).cast<Map>().map(context.nameOf).join(', ');
              final rating = toNum(pro['rating_avg']) ?? 0;
              return ListTile(
                key: ValueKey(pro['id']),
                leading: PersonAvatar(
                    name: name, photoUrl: pro['photo'] as String?, size: 48, verified: pro['is_verified'] == true),
                title: Text(name, style: const TextStyle(fontWeight: FontWeight.w600)),
                subtitle: Text(
                  '★ ${rating.toStringAsFixed(1)} · ${context.tr('reviews_count', {'n': pro['reviews_count'] ?? 0})}'
                  '${trades.isEmpty ? '' : '\n$trades'}',
                  maxLines: 2,
                  overflow: TextOverflow.ellipsis,
                  style: TextStyle(color: p.muted, fontSize: 13),
                ),
                trailing: FavoriteButton(providerId: pro['id'] as int, initial: true, onChanged: reload),
                // un artisan suspendu reste dans la liste, mais sa fiche n'est plus publique
                onTap: pro['is_verified'] != true
                    ? () => showInfo(context, context.tr('favorite_unavailable'))
                    : () async {
                        await Navigator.push(context,
                            MaterialPageRoute(builder: (_) => ProviderProfileScreen(providerId: pro['id'] as int)));
                        reload();
                      },
              );
            },
          );
        },
      ),
    );
  }
}
