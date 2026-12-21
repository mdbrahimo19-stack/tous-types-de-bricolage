// Images pour les réseaux sociaux (profil, couverture, publications « bientôt ») : node reseaux.mjs <dossier>
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { chromium } from 'playwright-core';

const out = process.argv[2] ?? path.join(import.meta.dirname, 'out');
const font = (f, w) => `@font-face{font-family:Poppins;font-weight:${w};src:url("${pathToFileURL(path.resolve(import.meta.dirname, '../../mobile_ia/assets/fonts', f)).href}")}`;
const css = `${font('Poppins-SemiBold.ttf', 600)}${font('Poppins-ExtraBold.ttf', 800)}*{box-sizing:border-box;margin:0}
body{font-family:Poppins,"Segoe UI","Segoe UI Emoji",sans-serif;font-weight:600;color:#fff;overflow:hidden}
.ar{font-family:"Segoe UI","Segoe UI Emoji",sans-serif;direction:rtl}.l{font-weight:800;letter-spacing:-2px;font-family:Poppins;direction:ltr}.r{color:#E4002B}
.full{width:100vw;height:100vh;display:flex;flex-direction:column}`;
const post = (rtl, tag, title, items, foot) => `<div class="full ${rtl ? 'ar' : ''}" style="background:#0A0A0A;padding:70px;justify-content:space-between">
  <div style="display:flex;justify-content:space-between;align-items:center"><div class="l" style="font-size:58px">BRI<span class="r">COOL</span></div><div style="background:#E4002B;padding:10px 26px;font-size:32px;font-weight:700">${tag}</div></div>
  <div style="font-size:${rtl ? 82 : 72}px;line-height:1.2;font-weight:800">${title}</div>
  <div style="display:flex;flex-direction:column;gap:16px">${items.map(([i, t]) => `<div style="background:#fff;color:#0A0A0A;padding:18px 26px;font-size:35px;display:flex;gap:22px"><span>${i}</span><span>${t}</span></div>`).join('')}</div>
  <div style="font-size:33px;border-top:3px solid #E4002B;padding-top:24px">${foot}</div></div>`;
const images = [
  ['1-photo-de-profil', 1080, 1080, `<div class="full" style="background:#E4002B;align-items:center;justify-content:center"><div class="l" style="font-size:158px;letter-spacing:-5px">BRICOOL</div></div>`],
  // le milieu reste visible sur téléphone (Facebook coupe les côtés de la couverture)
  ['2-couverture-facebook', 1640, 720, `<div class="full" style="background:#0A0A0A;align-items:center;justify-content:center;gap:22px;text-align:center"><div class="l" style="font-size:150px;line-height:1">BRI<span class="r">COOL</span></div><div style="font-size:36px">Trouvez le bon professionnel, près de chez vous</div><div class="ar" style="font-size:42px">اعثر على المهني المناسب بالقرب منك</div><div style="background:#E4002B;padding:8px 30px;font-size:32px">Bientôt · <span class="ar">قريباً</span></div></div>`],
  ['3-publication-artisans-francais', 1080, 1350, post(false, 'Bientôt', 'Artisans : des clients près de chez vous.', [['🔔', 'Votre téléphone sonne'], ['✍️', 'Vous proposez votre prix'], ['💵', 'Le client vous paie en espèces'], ['🎁', '2 premiers clients gratuits']], 'Nous cherchons les premiers artisans.<br>Écrivez-nous en message privé.')],
  ['4-publication-artisans-arabe', 1080, 1350, post(true, 'قريباً', 'أيها الحرفي: زبائن بالقرب منك.', [['🔔', 'يرنّ هاتفك عند كل طلب قريب'], ['✍️', 'أنت تحدّد سعرك'], ['💵', 'يدفع لك الزبون نقداً'], ['🎁', 'أول زبونين مجانيان']], 'نبحث عن أول الحرفيين للانطلاق.<br>راسلنا على الخاص.')],
];
const browser = await chromium.launch({ channel: 'msedge' });
for (const [name, width, height, body] of images) {
  const page = await browser.newPage({ viewport: { width, height } });
  const file = path.join(import.meta.dirname, 'out', 'reseaux.html');
  (await import('node:fs')).writeFileSync(file, `<!doctype html><meta charset="utf-8"><style>${css}</style>${body}`);
  await page.goto(pathToFileURL(file).href);
  await page.evaluate(() => document.fonts.ready);
  await page.screenshot({ path: path.join(out, `${name}.png`) });
  await page.close();
}
await browser.close();
