// Petits morceaux d'écran qui imitent l'application BRICOOL (mêmes couleurs, police, textes).
// Animation : attributs data-* lus par le moteur (lib/page.mjs) à chaque image :
//   data-in="t"        apparaît (fondu + léger glissement) à t secondes
//   data-out="t"       disparaît à t secondes
//   data-pop="t"       apparaît en grossissant
//   data-slide="t"     descend depuis le haut (notification)
//   data-type="t" data-dur="d" data-text="..."   texte tapé au clavier
//   data-tap="t"       un doigt appuie au centre de l'élément (rond + bouton enfoncé)
//   data-scroll="t,d,px"  le contenu défile vers le haut de px pixels
//   data-count="t,d,de,à" nombre qui compte

export const esc = (s) =>
  String(s).replace(/&/g, '&amp;').replace(/</g, '&lt;').replace(/>/g, '&gt;').replace(/"/g, '&quot;');

const a = (attrs = {}) =>
  Object.entries(attrs)
    .filter(([, v]) => v !== undefined && v !== null && v !== false)
    .map(([k, v]) => ` ${k === 'cls' ? 'class' : k}="${esc(v)}"`)
    .join('');

export const statusBar = (dark = false) => `
  <div class="status ${dark ? 'dark' : ''}"><span>10:42</span><span class="sicons">▂▄▆ 📶 🔋</span></div>`;

export const appBar = (title, { back = true, color } = {}) => `
  <div class="appbar"${color ? ` style="background:${color};color:#fff"` : ''}>
    ${back ? '<span class="back">←</span>' : ''}<span class="abtitle">${esc(title)}</span>
  </div>`;

export const button = (text, attrs = {}, kind = 'primary') =>
  `<div${a({ ...attrs, cls: `btn ${kind} ${attrs.cls || ''}` })}>${text}</div>`;

export const field = (label, value = '', attrs = {}) => `
  <div class="field"><div class="flabel">${esc(label)}</div>
    <div${a({ ...attrs, cls: `fvalue ${attrs.cls || ''}` })}>${value}</div></div>`;

export const typed = (text, at, dur) =>
  `<span data-type="${at}" data-dur="${dur}" data-text="${esc(text)}"></span><span class="caret" data-in="${at}" data-out="${at + dur + 0.6}"></span>`;

export const avatar = (initials, color = '#E4002B', size = 40) =>
  `<div class="avatar" style="width:${size}px;height:${size}px;background:${color};font-size:${size * 0.38}px">${esc(initials)}</div>`;

export const verified = (label = 'Vérifié') => `<span class="verified nowrap">✓ ${label}</span>`;
/** Pastille verte « vérifié » (pour les cartes étroites). */
export const verifiedDot = () =>
  `<span style="width:15px;height:15px;border-radius:50%;background:#0E7A55;color:#fff;font-size:9px;font-weight:800;display:inline-flex;align-items:center;justify-content:center;flex:none">✓</span>`;

export const stars = (n, size = 12) =>
  `<span class="stars" style="font-size:${size}px">${'★'.repeat(n)}<span class="off">${'★'.repeat(5 - n)}</span></span>`;

export const bottomNav = (items, active) => `
  <div class="bnav">${items
    .map(([icon, label], i) => `<div class="bitem ${i === active ? 'on' : ''}"><span>${icon}</span><small>${esc(label)}</small></div>`)
    .join('')}</div>`;

export const NAV_CLIENT = [['🏠', 'Accueil'], ['📋', 'Demandes'], ['💬', 'Messages'], ['🗂️', 'Missions'], ['👤', 'Profil']];
export const NAV_PRO = [['🧰', 'Travaux'], ['🧾', 'Mes devis'], ['💬', 'Messages'], ['🗂️', 'Missions'], ['👤', 'Profil']];
// mêmes onglets en arabe (textes de l'app, mobile_ia/lib/l10n.dart)
export const NAV_CLIENT_AR = [['🏠', 'الرئيسية'], ['📋', 'طلباتي'], ['💬', 'الرسائل'], ['🗂️', 'المهام'], ['👤', 'حسابي']];
export const NAV_PRO_AR = [['🧰', 'الأشغال'], ['🧾', 'عروضي'], ['💬', 'الرسائل'], ['🗂️', 'المهام'], ['👤', 'حسابي']];

/** Empreinte digitale dessinée (l'emoji n'existe pas partout). */
export const fingerprint = (size = 64, color = '#E4002B') => `
  <svg width="${size}" height="${size}" viewBox="0 0 64 64" fill="none" stroke="${color}" stroke-width="3.4" stroke-linecap="round" style="flex:none">
    <path d="M14 18a25 25 0 0 1 36 0"/><path d="M9 38v-4a23 23 0 0 1 46 0v6"/><path d="M15.500 47c1.500-4 2-8 2-13a14.500 14.500 0 0 1 29 0c0 6-.5 11-2 16"/>
    <path d="M24 54c3-6 3.500-13 3.500-20a4.500 4.500 0 0 1 9 0c0 8-1 15-3.500 21"/></svg>`;

/** Fenêtre « posez votre doigt » du téléphone : s'ouvre à `at`, le doigt se pose à `touch`, puis elle se ferme. */
export const fingerSheet = (text, okText, at, touch) => `
  <div data-in="${at}" data-out="${touch + 1.5}" style="position:absolute;inset:0;background:rgba(0,0,0,.5);z-index:22">
    <div class="sheet"><div class="b" style="font-size:14px;font-family:Poppins">BRICOOL</div><div class="small" style="font-size:11.5px">${text}</div>
      <div data-tap="${touch}" style="position:relative;width:70px;height:70px;margin-top:6px">
        <div data-out="${touch + 0.35}" style="position:absolute;inset:0">${fingerprint(70, '#0A0A0A')}</div>
        <div data-in="${touch + 0.35}" style="position:absolute;inset:0">${fingerprint(70, '#0E7A55')}</div></div>
      <div class="small b" data-in="${touch + 0.4}" style="color:#0E7A55">✓ ${okText}</div></div></div>`;

/** Un écran de l'app (calque) qui peut apparaître / disparaître dans le téléphone. */
export const screen = (inner, attrs = {}) => `<div${a({ ...attrs, cls: `screen ${attrs.cls || ''}` })}>${inner}</div>`;

/** Le téléphone qui contient les écrans. */
export const phone = (screens) => `<div class="phone"><div class="notch"></div><div class="display">${screens}</div></div>`;

export { a as attrs };
