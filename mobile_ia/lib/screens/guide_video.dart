import 'package:flutter/material.dart';
import 'package:video_player/video_player.dart';

import '../api/api_client.dart';
import '../l10n.dart';
import '../theme.dart';
import '../widgets/common.dart';

/// Carte « ▶ Comment ça marche ? » : ouvre la vidéo explicative de l'espace (client ou pro).
/// La vidéo vient du serveur (gérée dans l'administration) : on peut la changer sans mettre l'app à jour.
class GuideVideoCard extends StatelessWidget {
  const GuideVideoCard({super.key, required this.audience});

  /// 'client' ou 'pro'
  final String audience;

  @override
  Widget build(BuildContext context) {
    final color = AppPalette.current.primary;
    return Material(
      color: color.withValues(alpha: 0.08),
      borderRadius: BorderRadius.circular(18),
      child: InkWell(
        borderRadius: BorderRadius.circular(18),
        onTap: () => openGuideVideo(context, audience),
        child: Padding(
          padding: const EdgeInsets.fromLTRB(12, 10, 14, 10),
          child: Row(children: [
            Container(
              width: 44,
              height: 44,
              decoration: BoxDecoration(color: color, shape: BoxShape.circle),
              child: const Icon(Icons.play_arrow_rounded, color: Colors.white, size: 30),
            ),
            const SizedBox(width: 12),
            Expanded(
              child: Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
                Text(context.tr('guide_title'), style: const TextStyle(fontWeight: FontWeight.w700, fontSize: 15)),
                const SizedBox(height: 2),
                Text(context.tr(audience == 'pro' ? 'guide_sub_pro' : 'guide_sub_client'),
                    style: const TextStyle(fontSize: 12.5)),
              ]),
            ),
            Icon(Icons.chevron_right, color: color),
          ]),
        ),
      ),
    );
  }
}

Future<void> openGuideVideo(BuildContext context, String audience) =>
    Navigator.push(context, MaterialPageRoute(builder: (_) => GuideVideoScreen(audience: audience)));

/// Lecteur plein écran de la vidéo explicative (format vertical, comme un téléphone).
class GuideVideoScreen extends StatefulWidget {
  const GuideVideoScreen({super.key, required this.audience});

  final String audience;

  @override
  State<GuideVideoScreen> createState() => _GuideVideoScreenState();
}

class _GuideVideoScreenState extends State<GuideVideoScreen> {
  VideoPlayerController? _video;
  String? _error; // clé de traduction du message d'erreur
  bool _loading = true;
  bool _started = false;

  @override
  void didChangeDependencies() {
    super.didChangeDependencies();
    if (!_started) {
      _started = true;
      _load();
    }
  }

  Future<void> _load() async {
    setState(() {
      _loading = true;
      _error = null;
    });
    try {
      final data = await context.api.get('/api/auth/guide-videos/', query: {
        'audience': widget.audience,
        'language': context.lang,
      }) as Map;
      final video = VideoPlayerController.networkUrl(Uri.parse(data['url'] as String));
      await video.initialize();
      if (!mounted) {
        await video.dispose();
        return;
      }
      video.addListener(_onTick);
      setState(() {
        _video = video;
        _loading = false;
      });
      await video.play();
    } on ApiException catch (e) {
      if (mounted) {
        setState(() {
          _loading = false;
          _error = e.status == 404 ? 'guide_unavailable' : 'guide_error';
        });
      }
    } catch (_) {
      // lecture impossible (réseau coupé, format…)
      if (mounted) {
        setState(() {
          _loading = false;
          _error = 'guide_error';
        });
      }
    }
  }

  void _onTick() {
    if (mounted) setState(() {});
  }

  @override
  void dispose() {
    _video?.removeListener(_onTick);
    _video?.dispose();
    super.dispose();
  }

  void _toggle() {
    final v = _video;
    if (v == null) return;
    if (v.value.isPlaying) {
      v.pause();
    } else {
      if (v.value.position >= v.value.duration) v.seekTo(Duration.zero); // revoir depuis le début
      v.play();
    }
  }

  @override
  Widget build(BuildContext context) {
    final v = _video;
    return Scaffold(
      backgroundColor: Colors.black,
      appBar: AppBar(
        backgroundColor: Colors.black,
        foregroundColor: Colors.white,
        title: Text(context.tr('guide_title')),
      ),
      body: SafeArea(
        child: _loading
            ? const Center(child: CircularProgressIndicator(color: Colors.white))
            : _error != null || v == null
                ? Center(
                    child: Padding(
                      padding: const EdgeInsets.all(28),
                      child: Column(mainAxisSize: MainAxisSize.min, children: [
                        const Icon(Icons.ondemand_video, color: Colors.white54, size: 56),
                        const SizedBox(height: 14),
                        Text(context.tr(_error ?? 'guide_error'),
                            textAlign: TextAlign.center, style: const TextStyle(color: Colors.white, fontSize: 15)),
                        if (_error != 'guide_unavailable') ...[
                          const SizedBox(height: 16),
                          FilledButton(onPressed: _load, child: Text(context.tr('retry'))),
                        ],
                      ]),
                    ),
                  )
                : Column(children: [
                    Expanded(
                      child: GestureDetector(
                        onTap: _toggle,
                        child: Stack(alignment: Alignment.center, children: [
                          AspectRatio(aspectRatio: v.value.aspectRatio, child: VideoPlayer(v)),
                          if (!v.value.isPlaying)
                            Container(
                              decoration: const BoxDecoration(color: Colors.black45, shape: BoxShape.circle),
                              padding: const EdgeInsets.all(10),
                              child: const Icon(Icons.play_arrow_rounded, color: Colors.white, size: 64),
                            ),
                        ]),
                      ),
                    ),
                    // la barre de lecture va toujours de gauche à droite, même en arabe
                    Directionality(
                      textDirection: TextDirection.ltr,
                      child: Padding(
                        padding: const EdgeInsets.fromLTRB(8, 6, 16, 10),
                        child: Row(children: [
                          IconButton(
                            color: Colors.white,
                            iconSize: 32,
                            icon: Icon(v.value.isPlaying ? Icons.pause_rounded : Icons.play_arrow_rounded),
                            onPressed: _toggle,
                          ),
                          Expanded(
                            child: VideoProgressIndicator(
                              v,
                              allowScrubbing: true,
                              colors: VideoProgressColors(
                                playedColor: AppPalette.current.primary,
                                bufferedColor: Colors.white30,
                                backgroundColor: Colors.white12,
                              ),
                            ),
                          ),
                          const SizedBox(width: 10),
                          Text('${_mmss(v.value.position)} / ${_mmss(v.value.duration)}',
                              style: const TextStyle(color: Colors.white70, fontSize: 12)),
                        ]),
                      ),
                    ),
                  ]),
      ),
    );
  }

  static String _mmss(Duration d) => '${d.inMinutes}:${(d.inSeconds % 60).toString().padLeft(2, '0')}';
}
