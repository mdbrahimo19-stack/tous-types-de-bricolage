// Génère l'icône BRICOOL (« B en relief » + clé dorée) à toutes les tailles Android.
// Usage : node icone.mjs [dossier-pour-l-icone-512]      (depuis marketing/videos)
import { readFileSync, mkdirSync } from 'node:fs';
import { dirname, join } from 'node:path';
import { fileURLToPath } from 'node:url';
import { chromium } from 'playwright-core';

const here = dirname(fileURLToPath(import.meta.url));
const root = join(here, '..', '..');
const res = join(root, 'mobile_ia', 'android', 'app', 'src', 'main', 'res');
const font = readFileSync(join(root, 'mobile_ia', 'assets', 'fonts', 'Poppins-ExtraBold.ttf')).toString('base64');

const DEFS = `<defs>
  <linearGradient id="gSun" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FFA24A"/><stop offset=".5" stop-color="#EE5A12"/><stop offset="1" stop-color="#B8260A"/></linearGradient>
  <radialGradient id="gNight" cx=".5" cy=".2" r=".9"><stop offset="0" stop-color="#3E5A86"/><stop offset="1" stop-color="#0E1626"/></radialGradient>
  <linearGradient id="gGold" x1="0" y1="0" x2="1" y2="1"><stop offset="0" stop-color="#FFE27A"/><stop offset="1" stop-color="#F5A000"/></linearGradient>
  <filter id="sh" x="-30%" y="-30%" width="160%" height="160%"><feDropShadow dx="0" dy="12" stdDeviation="13" flood-color="#000" flood-opacity=".35"/></filter>
  <mask id="wm" maskUnits="userSpaceOnUse" x="-70" y="-30" width="140" height="60">
    <rect x="-70" y="-30" width="140" height="60" fill="white"/>
    <rect x="-64" y="-7" width="24" height="14" fill="black"/>
    <circle cx="47" cy="0" r="4.5" fill="black"/>
  </mask>
  <clipPath id="round"><rect width="512" height="512" rx="100"/></clipPath>
</defs>`;

const B = (x, y, size, fill) =>
  `<text x="${x}" y="${y}" font-family="P" font-weight="800" font-size="${size}" fill="${fill}" text-anchor="middle">B</text>`;
const WRENCH = (x, y, rot, s, fill) => `<g transform="translate(${x} ${y}) rotate(${rot}) scale(${s})" fill="${fill}">
  <g mask="url(#wm)"><circle cx="-38" cy="0" r="19"/><rect x="-40" y="-8" width="96" height="16" rx="8"/></g></g>`;
const STAR = (cx, cy, r, op = 1) =>
  `<path d="M${cx} ${cy - r} Q${cx} ${cy} ${cx + r} ${cy} Q${cx} ${cy} ${cx} ${cy + r} Q${cx} ${cy} ${cx - r} ${cy} Q${cx} ${cy} ${cx} ${cy - r} Z" fill="white" opacity="${op}"/>`;

const BG = `<rect width="512" height="512" fill="url(#gNight)"/>`;
const CONTENT = `${Array.from({ length: 12 }, (_, k) => B(252 - k, 404 - k, 340, '#7A2E05')).join('')}
  ${B(240, 392, 340, 'url(#gSun)')}
  <g filter="url(#sh)">${WRENCH(360, 376, -45, 1.35, 'url(#gGold)')}</g>`;
const STARS = `${STAR(410, 110, 26)}${STAR(452, 160, 12, 0.7)}`;

const svg = (body) => `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="100%" height="100%">${DEFS}${body}</svg>`;

// icône classique (coins arrondis) et plein format pour le Play Store
const legacy = svg(`<g clip-path="url(#round)">${BG}${CONTENT}${STARS}</g>`);
const square = svg(`${BG}${CONTENT}${STARS}`);
// icône adaptative (Android 8+) : le dessin tient dans la zone sûre centrale
const foreground = svg(`${BG}<g transform="translate(256 256) scale(.74) translate(-290 -280)">${CONTENT}</g>
  <g transform="translate(256 256) scale(.74) translate(-256 -256)">${STARS}</g>`);
// petite icône des notifications : silhouette blanche sur fond transparent
const notif = `<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 100 100" width="100%" height="100%">
  <text x="50" y="86" font-family="P" font-weight="800" font-size="112" fill="white" text-anchor="middle">B</text></svg>`;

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
await page.setContent(`<html><head><style>
  @font-face { font-family: P; font-weight: 800; src: url(data:font/ttf;base64,${font}); }
  html, body { margin: 0; background: transparent; }
</style></head><body><div id="box"></div></body></html>`);
for (const [markup, size, file] of jobs) {
  await page.$eval('#box', (el, [m, s]) => { el.style.cssText = `width:${s}px;height:${s}px`; el.innerHTML = m; }, [markup, size]);
  await page.evaluate(() => document.fonts.ready);
  mkdirSync(dirname(file), { recursive: true });
  await page.screenshot({ path: file, omitBackground: true, clip: { x: 0, y: 0, width: size, height: size } });
  console.log('ok', size, file.slice(root.length + 1));
}
await browser.close();
