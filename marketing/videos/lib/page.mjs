// Page HTML d'une vidéo : toutes les scènes + le moteur qui calcule l'image à l'instant t.
import { pathToFileURL } from 'node:url';
import path from 'node:path';

const FONTS = path.resolve(import.meta.dirname, '../../../mobile_ia/assets/fonts');
const font = (file, weight) =>
  `@font-face{font-family:Poppins;font-weight:${weight};src:url("${pathToFileURL(path.join(FONTS, file)).href}")}`;

/** Espace insécable avant ? ! : » et après « : jamais de signe seul au début d'une ligne. */
const tidy = (html) => html.replace(/ (?=[?!:»])/g, '\u00a0').replace(/« /g, '«\u00a0');

export function buildPage({ theme, scenes }) {
  const css = `
${font('Poppins-Regular.ttf', 400)}${font('Poppins-Medium.ttf', 500)}${font('Poppins-SemiBold.ttf', 600)}
${font('Poppins-Bold.ttf', 700)}${font('Poppins-ExtraBold.ttf', 800)}
:root{--brand:${theme.brand};--brand2:${theme.brand2};--ink:#0A0A0A;--muted:#555555;--line:#D9D9D9;--bg:#FFFFFF;
  --ok:#0E7A55;--star:#F2A516}
*{box-sizing:border-box;margin:0;padding:0}
html,body{width:540px;height:960px;overflow:hidden;background:#000;font-family:Poppins,"Segoe UI Emoji","Segoe UI Symbol",sans-serif;color:var(--ink)}
.scene{position:absolute;inset:0;display:none;flex-direction:column;align-items:center;
  background:var(--brand)}
.scene.on{display:flex}
.top{width:100%;padding:26px 28px 0;color:#fff}
.brandrow{display:flex;align-items:center;justify-content:space-between}
.logo{font-weight:800;font-size:20px;letter-spacing:.5px}.logo span{color:${theme.logoAccent}}
.chip{background:rgba(255,255,255,.18);border:1px solid rgba(255,255,255,.35);border-radius:99px;padding:3px 12px;font-size:12px;font-weight:600}
h1{font-size:25px;line-height:1.2;font-weight:800;margin-top:12px;min-height:60px}
.center{flex:1;display:flex;align-items:center;justify-content:center;width:100%;position:relative}
.subs{width:100%;padding:0 22px 26px;min-height:118px;display:flex;align-items:flex-end}
.sub{background:rgba(0,0,0,.55);color:#fff;border-radius:16px;padding:12px 16px;font-size:16.5px;line-height:1.4;font-weight:500;width:100%;text-align:center}

/* téléphone */
.phone{width:300px;height:612px;border-radius:44px;background:#111;padding:10px;position:relative;
  box-shadow:0 30px 60px rgba(0,0,0,.35),0 0 0 2px rgba(255,255,255,.08) inset}
.notch{position:absolute;top:16px;left:50%;width:70px;height:18px;margin-left:-35px;background:#111;border-radius:12px;z-index:30}
.display{position:relative;width:100%;height:100%;border-radius:34px;overflow:hidden;background:var(--bg)}
.screen{position:absolute;inset:0;background:var(--bg);display:flex;flex-direction:column;overflow:hidden;isolation:isolate}
.nowrap{white-space:nowrap}
.screen.dark{background:#0c0f14;color:#fff}
.status{height:34px;padding:10px 22px 0;display:flex;justify-content:space-between;font-size:11px;font-weight:600;flex:none}
.status.dark{color:#fff}.sicons{font-size:9px;letter-spacing:1px}
.appbar{height:46px;flex:none;display:flex;align-items:center;gap:10px;padding:0 16px;font-weight:700;font-size:15px;background:#fff;border-bottom:1px solid var(--line)}
.back{font-size:17px}
.body{flex:1;padding:14px;display:flex;flex-direction:column;gap:10px;overflow:hidden;position:relative}
.scroller{display:flex;flex-direction:column;gap:10px}
.btn{border-radius:14px;padding:11px 14px;text-align:center;font-weight:700;font-size:13px;position:relative}
.btn.primary{background:var(--app);color:#fff}
.btn.ghost{background:#fff;color:var(--app);border:1.5px solid var(--app)}
.btn.ok{background:var(--ok);color:#fff}
.field{background:#fff;border:1px solid var(--line);border-radius:12px;padding:7px 12px}
.flabel{font-size:9.5px;color:var(--muted);font-weight:500}
.fvalue{font-size:13px;font-weight:600;min-height:19px;white-space:pre-wrap}
.card{background:#fff;border:1px solid var(--line);border-radius:16px;padding:12px;box-shadow:0 2px 6px rgba(0,0,0,.04)}
.row{display:flex;align-items:center;gap:10px}.col{display:flex;flex-direction:column;gap:4px}
.between{justify-content:space-between}.grow{flex:1}
.small{font-size:10.5px;color:var(--muted)}.tiny{font-size:9.5px;color:var(--muted)}
.b{font-weight:700}.h{font-size:15px;font-weight:800}.big{font-size:20px;font-weight:800}
.avatar{border-radius:50%;color:#fff;font-weight:700;display:flex;align-items:center;justify-content:center;flex:none}
.verified{background:#E3F4EC;color:var(--ok);font-size:9.5px;font-weight:700;border-radius:99px;padding:2px 7px}
.tag{display:inline-block;white-space:nowrap;background:#F3EDE6;color:var(--muted);font-size:9.5px;font-weight:600;border-radius:99px;padding:2px 8px}
.tag.hot{background:#FDE7DA;color:#B23C0A}
.stars{color:var(--star);letter-spacing:1px}.stars .off{color:#DDD}
.price{font-size:17px;font-weight:800;color:var(--app)}
.bnav{height:58px;flex:none;display:flex;background:#fff;border-top:1px solid var(--line)}
.bitem{flex:1;display:flex;flex-direction:column;align-items:center;justify-content:center;font-size:15px;opacity:.55}
.bitem small{font-size:8.5px;font-weight:600}.bitem.on{opacity:1;color:var(--app)}
.grid{display:grid;grid-template-columns:repeat(3,1fr);gap:8px}
.tile{background:#fff;border:1px solid var(--line);border-radius:14px;padding:9px 4px;text-align:center;font-size:9.5px;font-weight:600;position:relative}
.tile .ico{font-size:20px;display:block;margin-bottom:3px}
.hero{background:linear-gradient(135deg,var(--app),var(--app2));color:#fff;border-radius:18px;padding:14px;position:relative}
.bubble{max-width:78%;border-radius:14px;padding:8px 11px;font-size:11.5px;line-height:1.35}
.bubble.me{align-self:flex-end;background:var(--app);color:#fff;border-bottom-right-radius:4px}
.bubble.them{align-self:flex-start;background:#fff;border:1px solid var(--line);border-bottom-left-radius:4px}
.sys{align-self:center;font-size:9.5px;color:var(--muted);background:#F3EDE6;border-radius:99px;padding:3px 10px}
.check{width:16px;height:16px;border-radius:4px;border:2px solid var(--app);display:inline-flex;align-items:center;justify-content:center;font-size:11px;color:#fff;flex:none}
.photo{border-radius:10px;background:linear-gradient(135deg,#cfd8dc,#90a4ae);display:flex;align-items:center;justify-content:center;font-size:22px}
.caret{display:inline-block;width:2px;height:14px;background:var(--app);vertical-align:-2px;margin-left:1px}
.dialog{position:absolute;inset:0;background:rgba(0,0,0,.45);display:flex;align-items:center;justify-content:center;padding:18px;z-index:20}
.dialog .card{width:100%;padding:16px}
.toast{position:absolute;left:12px;right:12px;bottom:70px;background:#0A0A0A;color:#fff;border-radius:12px;padding:10px 12px;font-size:11px;z-index:25}
.notif{position:absolute;left:10px;right:10px;top:40px;background:rgba(255,255,255,.96);color:var(--ink);border-radius:18px;padding:11px 12px;
  box-shadow:0 10px 30px rgba(0,0,0,.35);z-index:26}
.ripple{position:absolute;border-radius:50%;background:rgba(255,255,255,.55);border:3px solid rgba(255,255,255,.95);
  box-shadow:0 0 0 3px rgba(0,0,0,.25);pointer-events:none;z-index:50;display:none}
.mega{font-size:64px;font-weight:800;color:#fff;letter-spacing:1px;text-align:center}
.mega span{color:${theme.logoAccent}}
.pill{background:#fff;color:var(--ink);border-radius:99px;padding:9px 16px;font-weight:700;font-size:15px;display:inline-flex;gap:8px;align-items:center}
.list{display:flex;flex-direction:column;gap:12px;width:440px}
.li{background:rgba(255,255,255,.95);border-radius:18px;padding:14px 16px;display:flex;gap:14px;align-items:center;font-size:15px;font-weight:600}
.li .ico{font-size:28px}.li small{display:block;font-weight:500;color:var(--muted);font-size:12.5px}

/* style suisse de l'app (mobile_ia/lib/theme.dart) : blanc, noir, rouge vif, angles droits, traits noirs */
.btn,.field,.card,.hero,.tile,.photo,.toast,.bubble.me,.bubble.them,.pill,.sub,.li,.tag,.verified,.chip,.sys,.check{border-radius:0}
h1{font-weight:800;letter-spacing:-.6px}
.card,.field{border:1.5px solid var(--ink);box-shadow:none}
.btn{letter-spacing:.2px}.btn.ghost{color:var(--ink);border:1.5px solid var(--ink)}
.appbar{border-bottom:1.5px solid var(--ink);font-weight:800;letter-spacing:-.3px}
.hero{background:var(--app)}
.tile{background:#F2F2F2;border:none}
.tag{background:#F2F2F2;color:#0A0A0A}.tag.hot{background:#E4002B;color:#fff}.sys{background:#F2F2F2}
.bitem.on{background:#F2F2F2}
.photo{background:#E6E6E6}
.sheet{position:absolute;left:0;right:0;bottom:0;background:#fff;border-radius:22px 22px 0 0;padding:20px 18px 26px;display:flex;flex-direction:column;align-items:center;gap:8px;text-align:center}
${theme.brand === '#0A0A0A' ? `
/* fond noir (pro) : un filet gris détache le téléphone et les sous-titres du fond */
.phone{box-shadow:0 0 0 2px #6B6B6B}
.sub{background:#1C1C1C;border:1px solid #6B6B6B}
` : ''}
${theme.rtl ? `
/* arabe : police avec lettres arabes, lecture de droite à gauche ; le logo reste en Poppins */
html,body{font-family:"Segoe UI",Tahoma,"Segoe UI Emoji",sans-serif}
.logo,.mega,.chip{font-family:Poppins,"Segoe UI",sans-serif}
.logo,.mega{direction:ltr}
h1{line-height:1.35;font-size:26px}
.sub{font-size:18px;line-height:1.5}
.back{display:inline-block;transform:scaleX(-1)}
` : ''}
`;

  const body = scenes
    .map(
      (s, i) => `
<section class="scene" id="sc${i}" style="--app:${s.app || theme.app};--app2:${s.app2 || theme.app2}">
  <div class="top">
    <div class="brandrow"><div class="logo">BRI<span>COOL</span>${theme.suffix ? ` <small style="font-weight:600;font-size:13px">${theme.suffix}</small>` : ''}</div>
      ${s.step ? `<div class="chip">${s.step}</div>` : '<div></div>'}</div>
    <h1>${tidy(s.title || '')}</h1>
  </div>
  <div class="center">${tidy(s.body)}</div>
  <div class="subs"><div class="sub" data-sub></div></div>
  <div class="ripple"></div>
</section>`,
    )
    .join('\n');

  return `<!doctype html><html ${theme.rtl ? 'lang="ar" dir="rtl"' : 'lang="fr"'}><head><meta charset="utf-8"><style>${css}</style></head><body>${body}
<script>${ENGINE}</script></body></html>`;
}

// Moteur exécuté dans le navigateur : seek(i, t, sousTitres, tempo) dessine la scène i à l'instant t (tempo > 1 : gestes ralentis).
const ENGINE = `
const clamp = (x) => Math.max(0, Math.min(1, x));
const ease = (x) => 1 - Math.pow(1 - clamp(x), 3);
let current = -1;
window.seek = (i, clock, subs, tempo = 1) => {
  const t = clock / tempo; // gestes au rythme de la voix ; les sous-titres suivent l'horloge réelle
  if (i !== current) {
    document.querySelectorAll('.scene').forEach((s, k) => s.classList.toggle('on', k === i));
    current = i;
  }
  const sc = document.getElementById('sc' + i);
  const num = (el, name) => parseFloat(el.dataset[name]);
  sc.querySelectorAll('[data-in],[data-out],[data-pop],[data-slide]').forEach((el) => {
    let op = 1, ty = 0, sc2 = 1;
    if (el.dataset.in !== undefined) { const p = ease((t - num(el, 'in')) / 0.45); op *= p; ty += (1 - p) * 14; }
    if (el.dataset.pop !== undefined) { const p = ease((t - num(el, 'pop')) / 0.4); op *= clamp(p * 1.5); sc2 = 0.6 + 0.4 * p + Math.sin(p * Math.PI) * 0.08; }
    if (el.dataset.slide !== undefined) { const p = ease((t - num(el, 'slide')) / 0.5); op *= clamp(p * 2); ty += (1 - p) * -120; }
    if (el.dataset.out !== undefined) { const p = ease((t - num(el, 'out')) / 0.35); op *= 1 - p; }
    el.style.opacity = op;
    el.style.transform = 'translateY(' + ty.toFixed(2) + 'px) scale(' + sc2.toFixed(3) + ')';
    el.style.visibility = op < 0.01 ? 'hidden' : 'visible';
  });
  sc.querySelectorAll('[data-type]').forEach((el) => {
    const text = el.dataset.text, p = clamp((t - num(el, 'type')) / num(el, 'dur'));
    el.textContent = text.slice(0, Math.round(text.length * p));
  });
  sc.querySelectorAll('[data-count]').forEach((el) => {
    const [st, d, from, to] = el.dataset.count.split(',').map(Number);
    const v = Math.round(from + (to - from) * ease((t - st) / d));
    el.textContent = v.toLocaleString('fr-FR');
  });
  sc.querySelectorAll('[data-scroll]').forEach((el) => {
    const [st, d, px] = el.dataset.scroll.split(',').map(Number);
    el.style.transform = 'translateY(' + (-px * ease((t - st) / d)).toFixed(1) + 'px)';
  });
  // doigt qui appuie : le dernier appui commencé il y a moins de 0,7 s
  const rip = sc.querySelector('.ripple');
  rip.style.display = 'none';
  let best = null;
  sc.querySelectorAll('[data-tap]').forEach((el) => {
    const dt = t - num(el, 'tap');
    const pressed = dt >= 0 && dt < 0.25;
    if (!el.dataset.in && !el.dataset.pop) el.style.transform = pressed ? 'scale(0.95)' : '';
    if (dt >= -0.35 && dt < 0.7 && (!best || num(el, 'tap') > num(best, 'tap'))) best = el;
  });
  if (best) {
    const dt = t - num(best, 'tap');
    const r = best.getBoundingClientRect(), base = sc.getBoundingClientRect();
    const size = dt < 0 ? 46 : 46 + 50 * ease(dt / 0.7);
    rip.style.display = 'block';
    rip.style.width = rip.style.height = size + 'px';
    rip.style.left = (r.left - base.left + r.width / 2 - size / 2) + 'px';
    rip.style.top = (r.top - base.top + r.height / 2 - size / 2) + 'px';
    rip.style.opacity = dt < 0 ? clamp((dt + 0.35) / 0.35) : 1 - ease(dt / 0.7);
  }
  const sub = sc.querySelector('[data-sub]');
  const list = subs || [];
  const chunk = list.find((c) => clock >= c.start && clock < c.end) || (list.length && clock >= list[0].start ? list[list.length - 1] : null);
  sub.textContent = chunk ? chunk.text.replace(/ (?=[?!:»])/g, '\u00a0').replace(/« /g, '«\u00a0') : '';
  sub.parentElement.style.visibility = chunk ? 'visible' : 'hidden';
};
`;
