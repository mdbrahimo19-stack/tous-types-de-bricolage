// Fabrique une vidéo explicative BRICOOL (MP4 vertical 1080x1920, voix off + sous-titres).
//   node render.mjs client          -> out/BRICOOL-client.mp4
//   node render.mjs pro             -> out/BRICOOL-professionnel.mp4
//   node render.mjs client --stills -> une image PNG par scène (vérification rapide, sans vidéo)
import { spawn, spawnSync } from 'node:child_process';
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import ffmpeg from 'ffmpeg-static';
import { chromium } from 'playwright-core';
import { buildPage } from './lib/page.mjs';

const FPS = 30;
const name = process.argv[2];
const stills = process.argv.includes('--stills');
if (!['client', 'pro', 'client-ar', 'pro-ar'].includes(name)) {
  console.error('usage : node render.mjs client|pro|client-ar|pro-ar [--stills] [--humain]');
  process.exit(1);
}
const video = (await import(`./scenes/${name}.mjs`)).default;
const here = import.meta.dirname;
const work = path.join(here, 'out', name);
fs.mkdirSync(work, { recursive: true });

// 1) voix off (une scène = un fichier WAV) : vraie voix importée (--humain) ou voix de synthèse Windows
const human = process.argv.includes('--humain');
const voiceDir = path.join(work, human ? 'voice-human' : 'voice');
if (human) {
  const missing = video.scenes.map((_, i) => `${id(i)}.wav`).filter((f) => !fs.existsSync(path.join(voiceDir, f)));
  if (missing.length) {
    console.error(`Voix humaine incomplète (${missing.join(', ')}) : lancez d'abord node import-voice.mjs ${name}`);
    process.exit(1);
  }
  video.output = video.output.replace(/\.mp4$/, '-voix-humaine.mp4');
} else {
  const voiceJson = path.join(work, 'voice.json');
  fs.writeFileSync(voiceJson, JSON.stringify(video.scenes.map((s, i) => ({ id: id(i), text: s.say }))), 'utf8');
  // pwsh (PowerShell 7) : il voit les voix récentes (Julie, Paul), pas l'ancien « powershell »
  run('pwsh', ['-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', path.join(here, 'tts.ps1'),
    '-Json', voiceJson, '-Voice', video.voice, '-OutDir', voiceDir, '-Rate', String(video.rate ?? 0)]);
}

// 2) durée de chaque scène = voix + respiration (jamais avant la fin des animations)
const plan = video.scenes.map((s, i) => {
  const voice = wavSeconds(path.join(voiceDir, `${id(i)}.wav`));
  const at = s.voiceAt ?? 0; // la voix peut commencer plus tard (ex. laisser entendre la sonnerie)
  const duration = Math.max(at + voice + (s.pause ?? 0.9), lastEvent(s.body) * (s.tempo ?? 1) + 1.0, s.min ?? 0);
  // la voix lit « Bricool » (sinon elle épelle B-R-I…), les sous-titres écrivent BRICOOL
  // (en arabe, la voix lit « بريكول » : les sous-titres écrivent aussi BRICOOL)
  const subs = subtitles((s.subs ?? s.say).replace(/Bricool|بريكول/g, 'BRICOOL'), voice)
    .map((c, k) => ({ ...c, start: k === 0 ? at : c.start + at, end: c.end + at }));
  return { voice, at, duration, subs };
});
const total = plan.reduce((t, p) => t + p.duration, 0);
console.log(`${video.scenes.length} scènes, ${total.toFixed(1)} s`);

// 3) images : le navigateur dessine chaque instant, ffmpeg les assemble
const htmlFile = path.join(work, 'page.html');
fs.writeFileSync(htmlFile, buildPage(video), 'utf8');
const browser = await chromium.launch({ channel: 'msedge' });
const page = await browser.newPage({ viewport: { width: 540, height: 960 }, deviceScaleFactor: 2 });
await page.goto(pathToFileURL(htmlFile).href);
await page.evaluate(() => document.fonts.ready);

if (process.argv.includes('--gestes')) { // contrôle : quelle phrase est dite à chaque appui du doigt ?
  for (const [i, p] of plan.entries()) {
    const taps = await page.$$eval(`#sc${i} [data-tap]`, (els) => els.map((e) => [parseFloat(e.dataset.tap), e.textContent.trim().replace(/\s+/g, ' ').slice(0, 34)]));
    console.log(`\n${i} [début ${plan.slice(0, i).reduce((t, x) => t + x.duration, 0).toFixed(2)}] (${p.voice.toFixed(1)} s)`, p.subs.map((c) => `${c.start.toFixed(1)}: ${c.text}`).join(' | '));
    for (const [t, label] of taps) console.log(`   appui ${(t * (video.scenes[i].tempo ?? 1)).toFixed(1)}  ${label}`);
  }
  await browser.close();
  process.exit(0);
}

if (stills) {
  for (const [i, p] of plan.entries()) {
    const at = video.scenes[i].still ?? Math.min(p.duration - 0.2, Math.max(1.5, p.duration * 0.7));
    await page.evaluate(([i, t, subs, tempo]) => window.seek(i, t, subs, tempo), [i, at, p.subs, video.scenes[i].tempo]);
    await page.screenshot({ path: path.join(work, `still-${id(i)}.png`) });
  }
  await browser.close();
  console.log(`images : ${work}`);
  process.exit(0);
}

const silent = path.join(work, 'images.mp4');
const enc = spawn(ffmpeg, ['-y', '-loglevel', 'error', '-f', 'image2pipe', '-framerate', String(FPS), '-c:v', 'mjpeg', '-i', '-',
  '-c:v', 'libx264', '-preset', 'medium', '-crf', '19', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', silent],
  { stdio: ['pipe', 'inherit', 'inherit'] });
const done = new Promise((ok, ko) => enc.on('close', (c) => (c === 0 ? ok() : ko(new Error(`ffmpeg ${c}`)))));
let frames = 0;
for (const [i, p] of plan.entries()) {
  const n = Math.round(p.duration * FPS);
  for (let f = 0; f < n; f++) {
    await page.evaluate(([i, t, subs, tempo]) => window.seek(i, t, subs, tempo), [i, f / FPS, p.subs, video.scenes[i].tempo]);
    const jpg = await page.screenshot({ type: 'jpeg', quality: 92 });
    if (!enc.stdin.write(jpg)) await new Promise((r) => enc.stdin.once('drain', r));
    if (++frames % 150 === 0) process.stdout.write(`\r  images ${frames} / ${Math.round(total * FPS)}`);
  }
}
enc.stdin.end();
await done;
await browser.close();
console.log('');

// 4) son : voix de chaque scène (complétée par du silence) + bruitages (ex. sonnerie), puis montage final
const inputs = [], filters = [], labels = [];
plan.forEach((p, i) => {
  inputs.push('-i', path.join(voiceDir, `${id(i)}.wav`));
  const ms = Math.round(p.at * 1000);
  filters.push(`[${i + 1}:a]aresample=44100,aformat=channel_layouts=stereo,${ms ? `adelay=${ms}|${ms},` : ''}apad=whole_dur=${p.duration.toFixed(3)}[v${i}]`);
  labels.push(`[v${i}]`);
});
filters.push(`${labels.join('')}concat=n=${plan.length}:v=0:a=1[voice]`);
const fx = [];
let offset = 0, k = plan.length + 1;
video.scenes.forEach((s, i) => {
  for (const snd of s.sounds ?? []) {
    inputs.push('-i', path.resolve(here, snd.file));
    const ms = Math.round((offset + snd.at) * 1000);
    filters.push(`[${k}:a]aresample=44100,aformat=channel_layouts=stereo,volume=${snd.volume ?? 0.9},adelay=${ms}|${ms}[fx${k}]`);
    fx.push(`[fx${k}]`);
    k++;
  }
  offset += plan[i].duration;
});
filters.push(fx.length ? `[voice]${fx.join('')}amix=inputs=${fx.length + 1}:normalize=0:duration=first[aout]` : '[voice]anull[aout]');
const final = path.join(here, 'out', video.output);
run(ffmpeg, ['-y', '-loglevel', 'error', '-i', silent, ...inputs, '-filter_complex', filters.join(';'),
  '-map', '0:v', '-map', '[aout]', '-c:v', 'copy', '-c:a', 'aac', '-b:a', '160k', '-shortest', '-movflags', '+faststart', final]);
console.log(`vidéo : ${final} (${total.toFixed(0)} s)`);

// ---------------------------------------------------------------------------
function id(i) {
  return `s${String(i + 1).padStart(2, '0')}`;
}

function run(cmd, args) {
  const r = spawnSync(cmd, args, { stdio: 'inherit' });
  if (r.status !== 0) throw new Error(`${path.basename(cmd)} a échoué (${r.status})`);
}

/** Durée d'un WAV (lue dans son en-tête). */
function wavSeconds(file) {
  const b = fs.readFileSync(file);
  const byteRate = b.readUInt32LE(28);
  let pos = 12;
  while (pos < b.length - 8) {
    const chunk = b.toString('ascii', pos, pos + 4), size = b.readUInt32LE(pos + 4);
    if (chunk === 'data') return size / byteRate;
    pos += 8 + size + (size % 2);
  }
  throw new Error(`WAV illisible : ${file}`);
}

/** Dernier instant animé d'une scène (pour ne jamais couper une animation). */
function lastEvent(html) {
  let last = 0;
  for (const m of html.matchAll(/data-(?:in|out|pop|slide|tap)="([\d.]+)"/g)) last = Math.max(last, +m[1]);
  for (const m of html.matchAll(/data-type="([\d.]+)" data-dur="([\d.]+)"/g)) last = Math.max(last, +m[1] + +m[2]);
  for (const m of html.matchAll(/data-(?:scroll|count)="([\d.]+),([\d.]+)/g)) last = Math.max(last, +m[1] + +m[2]);
  return last;
}

/** Sous-titres : phrases courtes, chacune affichée pendant le temps où la voix la prononce (au prorata). */
function subtitles(text, voice) {
  // une phrase = un sous-titre ; une phrase trop longue est coupée en parts égales (jamais de bout isolé)
  const parts = text.replace(/\s+/g, ' ').trim().match(/[^.!?؟]+[.!?؟]*/g).map((s) => s.trim()).filter(Boolean);
  const chunks = [];
  for (const p of parts) {
    const n = Math.ceil(p.length / 92);
    if (n <= 1) { chunks.push(p); continue; }
    const target = p.length / n;
    let cur = [], len = 0, used = 0;
    for (const w of p.split(' ')) {
      const rest = p.length - used - len; // caractères qui resteront après le morceau en cours
      if (cur.length && len + 1 + w.length > target * 1.08 && rest > target * 0.5) {
        chunks.push((chunks.length && used ? '… ' : '') + cur.join(' ') + ' …');
        used += len + 1; cur = []; len = 0;
      }
      cur.push(w); len += (len ? 1 : 0) + w.length;
    }
    chunks.push((used ? '… ' : '') + cur.join(' '));
  }
  const len = chunks.reduce((n, c) => n + c.length + 6, 0);
  let t = 0.1;
  return chunks.map((c, i) => {
    const d = ((c.length + 6) / len) * (voice - 0.1);
    const out = { text: c, start: i === 0 ? 0 : t, end: i === chunks.length - 1 ? 1e9 : t + d };
    t += d;
    return out;
  });
}
