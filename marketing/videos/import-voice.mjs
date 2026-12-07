// Importe une VRAIE voix enregistrée (Enregistreur vocal de Windows) pour une vidéo.
//   node import-voice.mjs client [dossier]   -> prend les N derniers enregistrements (N = nombre de scènes)
//   node import-voice.mjs pro [dossier]
// Les enregistrements sont pris dans l'ordre où ils ont été faits : 1er = scène 1, 2e = scène 2, etc.
// Chaque fichier est nettoyé : silences du début et de la fin coupés, bruit grave filtré, volume égalisé.
// Les fichiers d'origine ne sont jamais modifiés. Ensuite : node render.mjs client --humain
import { spawnSync } from 'node:child_process';
import fs from 'node:fs';
import os from 'node:os';
import path from 'node:path';
import ffmpeg from 'ffmpeg-static';

const name = process.argv[2];
if (!['client', 'pro', 'client-ar', 'pro-ar'].includes(name)) {
  console.error('usage : node import-voice.mjs client|pro|client-ar|pro-ar [dossier des enregistrements]');
  process.exit(1);
}
const video = (await import(`./scenes/${name}.mjs`)).default;
const count = video.scenes.length;

const docs = path.join(os.homedir(), 'Documents');
const candidates = [process.argv[3], path.join(docs, 'Sound Recordings'), path.join(docs, 'Enregistrements audio'),
  path.join(docs, 'Enregistrements')].filter(Boolean);
const dir = candidates.find((d) => fs.existsSync(d));
if (!dir) {
  console.error(`Aucun dossier d'enregistrements trouvé (cherché : ${candidates.join(' ; ')}).`);
  process.exit(1);
}
const audio = fs.readdirSync(dir)
  .filter((f) => /\.(m4a|mp3|wav|wma|ogg|opus|aac|amr|3gp)$/i.test(f))
  .map((f) => ({ f, t: fs.statSync(path.join(dir, f)).mtimeMs }))
  .sort((a, b) => a.t - b.t)
  .map((x) => x.f);
if (audio.length < count) {
  console.error(`Il faut ${count} enregistrements pour la vidéo « ${name} », il n'y en a que ${audio.length} dans ${dir}.`);
  process.exit(1);
}
const chosen = audio.slice(-count); // les N plus récents, dans l'ordre d'enregistrement

const out = path.join(import.meta.dirname, 'out', name, 'voice-human');
fs.mkdirSync(out, { recursive: true });
// nettoyage : coupe le silence au début, puis à la fin (en retournant le son), filtre les graves, égalise le volume
const clean = [
  'highpass=f=80',
  'silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.15',
  'areverse',
  'silenceremove=start_periods=1:start_threshold=-42dB:start_silence=0.25',
  'areverse',
  'loudnorm=I=-16:TP=-1.5:LRA=11',
].join(',');

console.log(`Dossier : ${dir}`);
chosen.forEach((f, i) => {
  const dest = path.join(out, `s${String(i + 1).padStart(2, '0')}.wav`);
  const r = spawnSync(ffmpeg, ['-y', '-loglevel', 'error', '-i', path.join(dir, f), '-af', clean, '-ar', '44100', '-ac', '1', dest]);
  if (r.status !== 0) {
    console.error(`Échec sur ${f} : ${r.stderr}`);
    process.exit(1);
  }
  const secs = (fs.statSync(dest).size - 44) / (44100 * 2);
  const words = video.scenes[i].say.split(/\s+/).length;
  // ~2,5 mots par seconde en lecture normale : on signale les prises anormalement courtes ou longues
  const flag = secs < words / 4.5 ? '  ⚠ très court : phrase incomplète ?' : secs > words / 1.2 ? '  ⚠ très long : silence ou erreur ?' : '';
  console.log(`scène ${String(i + 1).padStart(2)} ← ${f}  (${secs.toFixed(1)} s)${flag}`);
  console.log(`          « ${video.scenes[i].say.slice(0, 70)}… »`);
});
console.log(`\nVoix importée (${count} scènes). Vidéo : node render.mjs ${name} --humain`);
