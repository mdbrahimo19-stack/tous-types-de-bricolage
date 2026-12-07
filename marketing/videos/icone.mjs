// Génère l'icône BRICOOL (« la maison b » : un toit et la lettre b d'un seul trait) à toutes les tailles Android.
// Usage : node icone.mjs [dossier-pour-l-icone-512]      (depuis marketing/videos)
import { mkdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright-core';

const here = dirname(fileURLToPath(import.meta.url));
const root = join(here, '..', '..');
const res = join(root, 'mobile_ia', 'android', 'app', 'src', 'main', 'res');

const ORANGE = '#EA580C';
// le dessin, en traits ronds (toit + « b »)
const GLYPH = (color) => `<g fill="none" stroke="${color}" stroke-width="46" stroke-linecap="round" stroke-linejoin="round">
  <polyline points="118,240 256,118 394,240"/>
  <path d="M186 186 V402 H290 A60 60 0 0 0 290 282 H186"/>
</g>`;
// centre visuel du dessin, pour le recentrer dans la zone sûre de l'icône adaptative
const CENTER = [256, 260];

const svg = (body, viewBox = '0 0 512 512') =>
  `<svg xmlns="http://www.w3.org/2000/svg" viewBox="${viewBox}" width="100%" height="100%">${body}</svg>`;

// icône classique (coins arrondis) et plein format pour le Play Store
const legacy = svg(`<rect width="512" height="512" rx="100" fill="${ORANGE}"/>${GLYPH('white')}`);
const square = svg(`<rect width="512" height="512" fill="${ORANGE}"/>${GLYPH('white')}`);
// icône adaptative (Android 8+) : le dessin tient dans la zone sûre centrale (≈ 61 % du carré)
const foreground = svg(`<rect width="512" height="512" fill="${ORANGE}"/>
  <g transform="translate(256 256) scale(.7) translate(${-CENTER[0]} ${-CENTER[1]})">${GLYPH('white')}</g>`);
// petite icône des notifications : le même dessin en blanc sur fond transparent
const notif = svg(GLYPH('white'), '72 76 368 368');

const DENSITIES = { mdpi: 1, hdpi: 1.5, xhdpi: 2, xxhdpi: 3, xxxhdpi: 4 };
const jobs = [];
for (const [d, k] of Object.entries(DENSITIES)) {
  jobs.push([legacy, 48 * k, join(res, `mipmap-${d}`, 'ic_launcher.png')]);
  jobs.push([foreground, 108 * k, join(res, `mipmap-${d}`, 'ic_launcher_foreground.png')]);
  jobs.push([notif, 24 * k, join(res, `drawable-${d}`, 'ic_stat_bricool.png')]);
}
const out = process.argv[2];
if (out) jobs.push([square, 512, join(out, 'BRICOOL-icone-512.png')]); // icône du Play Store

const browser = await chromium.launch({ channel: 'msedge' });
// fenêtre fixe (les fenêtres minuscules bloquent la capture) : on découpe chaque taille dedans
const page = await browser.newPage({ viewport: { width: 600, height: 600 } });
await page.setContent(`<html><head><style>html, body { margin: 0; background: transparent; }</style></head>
  <body><div id="box"></div></body></html>`);
for (const [markup, size, file] of jobs) {
  await page.$eval('#box', (el, [m, s]) => { el.style.cssText = `width:${s}px;height:${s}px`; el.innerHTML = m; }, [markup, size]);
  mkdirSync(dirname(file), { recursive: true });
  await page.screenshot({ path: file, omitBackground: true, clip: { x: 0, y: 0, width: size, height: size } });
  console.log('ok', size, file.slice(root.length + 1));
}
await browser.close();
