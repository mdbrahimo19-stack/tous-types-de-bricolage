// Génère la feuille « texte à lire » pour enregistrer les vraies voix : node texte.mjs
// -> out/Texte-a-lire-BRICOOL.html (un paragraphe = un enregistrement, dans l'ordre)
import fs from 'node:fs';
import path from 'node:path';

const client = (await import('./scenes/client.mjs')).default;
const pro = (await import('./scenes/pro.mjs')).default;
const clientAr = (await import('./scenes/client-ar.mjs')).default;
const proAr = (await import('./scenes/pro-ar.mjs')).default;
const esc = (s) => s.replace(/&/g, '&amp;').replace(/</g, '&lt;');
const text = (s) => esc(s.say.replace(/Bricool|بريكول/g, 'BRICOOL'));

const part = (title, who, color, video, rtl = false) => `
  <section${rtl ? ' dir="rtl" lang="ar" class="ar"' : ''}>
    <h2 style="background:${color}">${title}</h2>
    <p class="who">${who} · ${video.scenes.length} enregistrements</p>
    ${video.scenes.map((s, i) => `
      <div class="rec"><div class="n" style="background:${color}">${i + 1}</div>
        <div><div class="t">${esc(s.title ? s.title.replace(/<[^>]+>/g, '') : '')}</div><p>${text(s)}</p></div></div>`).join('')}
  </section>`;

const html = `<!doctype html><html lang="fr"><head><meta charset="utf-8"><title>Texte à lire · BRICOOL</title>
<style>
  body{font-family:"Segoe UI",system-ui,sans-serif;background:#FAF7F3;color:#1F1A17;margin:0}
  main{max-width:820px;margin:0 auto;padding:24px 20px 60px}
  h1{font-size:30px;margin:0 0 6px}
  .box{background:#fff;border:1px solid #EDE5DC;border-radius:14px;padding:14px 18px;margin:14px 0;font-size:17px;line-height:1.55}
  .box li{margin:4px 0}
  h2{color:#fff;border-radius:14px;padding:12px 18px;font-size:24px;margin:34px 0 4px}
  .who{font-weight:700;color:#5E554E;margin:6px 4px 14px}
  .rec{display:flex;gap:16px;background:#fff;border:1px solid #EDE5DC;border-radius:14px;padding:16px 18px;margin:12px 0;break-inside:avoid}
  .n{flex:none;width:44px;height:44px;border-radius:50%;color:#fff;font-weight:800;font-size:20px;display:flex;align-items:center;justify-content:center}
  .t{font-size:13px;color:#5E554E;font-weight:600;text-transform:uppercase;letter-spacing:.4px}
  .rec p{font-size:23px;line-height:1.5;margin:6px 0 0}
  .ar .rec p{font-size:27px;line-height:1.7}
</style></head><body><main>
  <h1>🎙️ Texte à lire · vidéos BRICOOL</h1>
  <div class="box"><b>Comment enregistrer (sur l'ordinateur) :</b>
    <ol>
      <li>Ouvrez l'application <b>« Enregistreur audio »</b> de Windows (tapez « enregistreur » dans le menu Démarrer).</li>
      <li>Mettez-vous dans une <b>pièce calme</b> (porte fermée, sans télé), à environ <b>20 cm du micro</b>.</li>
      <li>Pour chaque paragraphe : appuyez sur <b>Enregistrer</b>, lisez le paragraphe <b>calmement et avec le sourire</b>, puis appuyez sur <b>Arrêter</b>.</li>
      <li><b>Un paragraphe = un enregistrement</b>, dans l'ordre : 1, 2, 3…</li>
      <li>En cas d'erreur : <b>supprimez</b> l'enregistrement raté tout de suite, puis recommencez ce paragraphe.</li>
      <li>D'abord la vidéo <b>client</b> en entier (voix de femme), et me prévenir. Ensuite la vidéo <b>professionnel</b> (voix d'homme).</li>
    </ol>
    Pas besoin de se dépêcher : la vidéo s'adapte toute seule à votre rythme.</div>
  ${part('Vidéo 1 · Client', '👩 Voix de femme', '#C2560A', client)}
  ${part('Vidéo 2 · Professionnel', '👨 Voix d\'homme', '#1B2A41', pro)}
  <div class="box" style="margin-top:40px"><b>Vidéos en arabe :</b> même méthode, après les vidéos en français.
    Lisez en arabe standard, calmement. Le mot <b>BRICOOL</b> se prononce « بريكول ».</div>
  ${part('الفيديو 3 · الزبون', '👩 صوت امرأة', '#C2560A', clientAr, true)}
  ${part('الفيديو 4 · المهني', '👨 صوت رجل', '#1B2A41', proAr, true)}
</main></body></html>`;

const out = path.join(import.meta.dirname, 'out', 'Texte-a-lire-BRICOOL.html');
fs.mkdirSync(path.dirname(out), { recursive: true });
fs.writeFileSync(out, html, 'utf8');
console.log(out);
