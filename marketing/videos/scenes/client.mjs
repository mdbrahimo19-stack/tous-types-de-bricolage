// Vidéo explicative pour le CLIENT (français, voix « Microsoft Julie »).
// Les personnes et numéros montrés sont fictifs.
import {
  appBar, avatar, bottomNav, button, field, NAV_CLIENT, phone, screen, stars, statusBar, typed, verifiedDot,
} from '../lib/ui.mjs';

const N = 11; // nombre d'étapes
const step = (n) => `Étape ${n}/${N}`;

const services = [
  ['🔧', 'Plomberie'], ['💡', 'Électricité'], ['🎨', 'Peinture'], ['❄️', 'Climatisation'], ['🧱', 'Maçonnerie'],
  ['🪚', 'Menuiserie'], ['🧹', 'Nettoyage'], ['🚚', 'Déménagement'], ['🎂', 'Pâtisserie'], ['🧵', 'Couture'],
];

const quote = (ini, color, name, rating, reviews, missions, price, delay, msg, at, extra = '') => `
  <div class="card" data-in="${at}">
    <div class="row" style="align-items:flex-start;gap:8px">${avatar(ini, color, 38)}
      <div class="col grow" style="min-width:0;gap:1px"><div class="row" style="gap:5px"><span class="b nowrap" style="font-size:12.5px">${name}</span>${verifiedDot()}</div>
        <div class="tiny nowrap">${stars(rating, 9)} ${rating === 5 ? '5,0' : '4,6'} (${reviews} avis)</div>
        <div class="tiny nowrap">${missions} missions réalisées</div></div>
      <div class="price nowrap" style="flex:none;font-size:15px">${price}</div></div>
    <div class="small" style="margin-top:6px">⏱ Intervention sous ${delay} · « ${msg} »</div>
    ${extra}
  </div>`;

export default {
  output: 'BRICOOL-client.mp4',
  voice: 'Microsoft Julie',
  rate: 0,
  theme: { brand: '#C2560A', brand2: '#E9843A', deep: '#6E2C04', app: '#C2560A', app2: '#E07A2E', logoAccent: '#FFE1C7' },
  scenes: [
    // 0 ── intro
    {
      title: 'Trouvez le bon professionnel, près de chez vous',
      say: "Bienvenue sur Bricool ! Une fuite d'eau, une panne électrique, un mur à repeindre ? Bricool vous met en relation avec des professionnels vérifiés, près de chez vous. Voici comment ça marche, étape par étape.",
      body: `
        <div class="col" style="align-items:center;gap:26px">
          <div class="mega" data-pop="0.2">BRI<span>COOL</span></div>
          <div style="display:flex;flex-wrap:wrap;gap:10px;justify-content:center;width:460px">
            ${services.map(([i, l], k) => `<div class="pill" data-pop="${(1 + k * 0.35).toFixed(2)}">${i} ${l}</div>`).join('')}
          </div>
          <div class="pill" data-in="5.2" style="background:#1F1A17;color:#fff">✓ Professionnels vérifiés · Gratuit pour vous</div>
        </div>`,
    },

    // 1 ── installer + choisir l'espace
    {
      step: step(1),
      title: "Installez l'application et choisissez « client »",
      say: "Téléchargez l'application Bricool, puis ouvrez-la. Au premier lancement, choisissez votre espace : appuyez sur « Je cherche un professionnel ».",
      body: phone(screen(`${statusBar()}
        <div class="body" style="justify-content:center;gap:14px;padding:18px">
          <div style="text-align:center;font-weight:800;font-size:26px;color:#C2560A">BRICOOL</div>
          <div style="text-align:center;font-weight:600;font-size:14px">Bienvenue ! Que voulez-vous faire ?</div>
          <div class="hero" data-tap="5.6" style="padding:16px"><div class="row"><span style="font-size:26px">🏠</span>
            <div class="col"><span class="b" style="font-size:14px">Je cherche un professionnel</span><span style="font-size:10.5px">Publier une demande et recevoir des devis</span></div></div></div>
          <div class="hero" style="padding:16px;background:#1B2A41"><div class="row"><span style="font-size:26px">🧰</span>
            <div class="col"><span class="b" style="font-size:14px">Je suis professionnel</span><span style="font-size:10.5px">Recevoir les demandes près de chez moi</span></div></div></div>
          <div class="tiny" style="text-align:center">Vous pourrez changer à tout moment dans le Profil.</div>
        </div>`)),
    },

    // 2 ── compte
    {
      step: step(2),
      title: 'Créez votre compte en une minute',
      say: "Entrez votre numéro de téléphone, puis appuyez sur « Continuer ». Vous recevez un code par SMS : tapez-le, écrivez votre nom, cochez la case pour accepter la politique de confidentialité, et validez. Pas de mot de passe à retenir !",
      body: phone(
        screen(`${statusBar(true)}
          <div style="height:200px;background:linear-gradient(180deg,#E07A2E,#C2560A);color:#fff;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:6px;margin-top:-34px;padding-top:34px">
            <div style="font-weight:800;font-size:28px">BRICOOL</div><div style="font-size:11px;opacity:.9">🔧 💡 🎨 ❄️ 🧱 🪚</div></div>
          <div class="body">
            <div class="h">Trouvez le bon professionnel, près de chez vous</div>
            ${field('Numéro de téléphone', typed('0661 23 45 67', 1.0, 2.2))}
            ${button('Continuer', { 'data-tap': '3.8' })}
          </div>`) +
        screen(`${statusBar()}${appBar('Code de vérification')}
          <div class="body">
            <div class="small">Code envoyé par SMS au 0661 23 45 67</div>
            ${field('Code à 6 chiffres', typed('482913', 5.2, 1.4))}
            <div class="b" style="font-size:12px;margin-top:4px">Nouveau compte</div>
            ${field('Nom complet', typed('Amine Benali', 7.0, 1.6))}
            <div class="row" style="align-items:flex-start;gap:8px"><span class="check" style="background:#fff"><span data-pop="9.4" style="background:#C2560A;width:16px;height:16px;border-radius:3px;display:flex;align-items:center;justify-content:center;color:#fff">✓</span></span>
              <span class="tiny" data-tap="9.2">J'ai lu et j'accepte la politique de confidentialité et le traitement de mes données personnelles (loi 18-07).</span></div>
            ${button('Valider', { 'data-tap': '10.6' })}
          </div>`, { 'data-in': '4.4' }),
      ),
    },

    // 3 ── accueil
    {
      step: step(3),
      title: 'Choisissez un service',
      say: "Sur l'accueil, choisissez un service : plomberie, électricité, peinture, climatisation, et plus de quarante autres. Ou appuyez simplement sur « Publier une demande » pour décrire votre problème.",
      body: phone(screen(`${statusBar()}
        <div class="body" style="gap:9px">
          <div class="big">Bonjour Amine 👋</div>
          <div class="b" style="font-size:13px;margin-top:-6px">De quoi avez-vous besoin ?</div>
          <div class="field" style="padding:9px 12px"><span class="small">🔍 Fuite d'eau, prise, peinture…</span></div>
          <div class="hero" data-in="0.6"><div class="b" style="font-size:13px">Décrivez votre problème, on s'occupe du reste</div>
            <div style="font-size:9.5px;opacity:.92;margin:3px 0 8px">Votre demande part automatiquement aux professionnels vérifiés les plus proches de chez vous.</div>
            <div class="btn" data-tap="9.4" style="background:#fff;color:#C2560A;padding:8px">Publier une demande</div></div>
          <div class="row between"><span class="b" style="font-size:12.5px">Services</span><span class="small" style="color:#C2560A;font-weight:600">Tout voir</span></div>
          <div class="grid">${services.slice(0, 6).map(([i, l], k) => `<div class="tile" data-pop="${(1.5 + k * 0.45).toFixed(2)}"><span class="ico">${i}</span>${l}</div>`).join('')}</div>
          <div class="row" style="justify-content:space-around;margin-top:2px">
            <span class="tiny">✓ Vérifiés</span><span class="tiny">★ Avis réels</span><span class="tiny">💵 Payez à la fin</span></div>
        </div>${bottomNav(NAV_CLIENT, 0)}`)),
    },

    // 4 ── décrire avec l'IA
    {
      step: step(4),
      title: 'Décrivez votre besoin, avec vos mots',
      say: "Décrivez votre problème avec vos mots : en français, en arabe, ou même en darija. L'assistant intelligent prépare votre demande : il choisit la bonne catégorie, écrit un titre clair, et évalue l'urgence.",
      body: phone(screen(`${statusBar()}${appBar('Nouvelle demande')}
        <div class="body">
          <div class="card"><div class="b" style="font-size:13px">Décrivez votre problème</div>
            <div class="tiny" style="margin:2px 0 8px">En français, en arabe ou en darija : l'IA prépare votre demande.</div>
            <div class="field" style="min-height:74px"><div class="fvalue" style="font-weight:500;font-size:12px">${typed("J'ai une fuite d'eau sous l'évier de la cuisine, ça coule beaucoup.", 1.0, 3.6)}</div></div>
            <div style="margin-top:8px">${button('✨ Préparer ma demande', { 'data-tap': '5.4' })}</div></div>
          <div class="small" data-in="5.8" data-out="7.4" style="text-align:center">⏳ L'IA analyse votre demande…</div>
          <div class="card" data-in="7.6" style="border-color:#0E7A55">
            <div class="tiny" style="color:#0E7A55;font-weight:700">✓ Votre demande est prête, vérifiez-la avant de publier.</div>
            <div class="col" style="margin-top:6px;gap:6px">
              ${field('Catégorie', '🔧 Plomberie')}${field('Titre', "Fuite d'eau sous l'évier")}${field('Urgence', '⚡ Aujourd\'hui')}</div></div>
        </div>`)),
    },

    // 5 ── photos, position, publier
    {
      step: step(5),
      title: 'Ajoutez des photos et publiez',
      say: "Ajoutez jusqu'à quatre photos : c'est plus facile pour le professionnel de donner un prix juste. L'application trouve votre position. Vous pouvez même demander une estimation du prix. Puis appuyez sur « Publier la demande ».",
      body: phone(screen(`${statusBar()}${appBar('Nouvelle demande')}
        <div class="body">
          <div class="b" style="font-size:12px">Photos (2/4)</div>
          <div class="row" style="gap:8px">
            <div class="photo" data-pop="1.0" style="width:64px;height:64px">🚰</div>
            <div class="photo" data-pop="1.7" style="width:64px;height:64px;background:linear-gradient(135deg,#b3c7d6,#6d8ea8)">💧</div>
            <div class="photo" data-tap="0.6" style="width:64px;height:64px;background:#fff;border:1.5px dashed #C2560A;color:#C2560A;font-size:11px;font-weight:700">＋ Ajouter</div></div>
          <div class="card" data-in="3.4"><div class="row"><span style="font-size:20px">📍</span><div class="col">
            <span class="b" style="font-size:12px">Votre position</span><span class="tiny" style="color:#0E7A55;font-weight:600">Position trouvée (précision ± 12 m)</span></div></div></div>
          ${button('💡 Estimer le prix avec l\'IA', { 'data-in': '5.2' }, 'ghost')}
          <div class="card" data-in="6.6"><div class="tiny">Prix indicatif</div><div class="price">2 500 – 4 500 DA</div>
            <div class="tiny">Basé sur les devis acceptés sur l'application</div></div>
          <div class="grow"></div>
          ${button('Publier la demande', { 'data-tap': '10.0' })}
        </div>
        <div class="toast" data-in="10.6">✓ Demande publiée ! Elle est envoyée aux professionnels les plus proches de vous.</div>`)),
    },

    // 6 ── envoi aux plus proches (radar)
    {
      step: step(6),
      title: 'Votre demande part aux 5 professionnels les plus proches',
      say: "Votre demande part automatiquement aux cinq professionnels vérifiés les plus proches de chez vous. Pas besoin de chercher, ni d'appeler au hasard. Si personne ne répond, elle est envoyée aux suivants.",
      body: `
        <div style="position:relative;width:440px;height:440px">
          ${[420, 300, 180].map((d, k) => `<div data-pop="${0.2 + k * 0.3}" style="position:absolute;left:${220 - d / 2}px;top:${220 - d / 2}px;width:${d}px;height:${d}px;border-radius:50%;border:2px dashed rgba(255,255,255,.45)"></div>`).join('')}
          <div data-pop="0.4" style="position:absolute;left:180px;top:180px;width:80px;height:80px;border-radius:50%;background:#fff;display:flex;flex-direction:column;align-items:center;justify-content:center;font-size:30px;box-shadow:0 8px 24px rgba(0,0,0,.25)">🏠<span style="font-size:11px;font-weight:700;color:#C2560A">Vous</span></div>
          ${[
            ['KB', '#1B6FA8', 70, 60, '1,2 km', 1.6], ['YM', '#7B3FA0', 320, 40, '1,8 km', 2.2], ['ST', '#0E7A55', 360, 240, '2,4 km', 2.8],
            ['NA', '#B23C0A', 250, 360, '3,1 km', 3.4], ['RH', '#3F51B5', 30, 280, '3,9 km', 4.0],
          ].map(([ini, c, x, y, km, t]) => `
            <div data-pop="${t}" style="position:absolute;left:${x}px;top:${y}px;display:flex;flex-direction:column;align-items:center;gap:4px">
              ${avatar(ini, c, 52)}<span class="pill" style="padding:3px 9px;font-size:11px">✓ ${km}</span></div>`).join('')}
        </div>`,
    },

    // 7 ── comparer les devis
    {
      step: step(7),
      title: 'Recevez et comparez les devis',
      say: "Les devis arrivent rapidement. Pour chaque professionnel, vous voyez son prix, son délai, sa note, et le nombre de missions réalisées. Comparez tranquillement : c'est vous qui choisissez.",
      body: phone(screen(`${statusBar()}${appBar("Fuite d'eau sous l'évier")}
        <div class="body">
          <div class="row between"><span class="b" style="font-size:13px">Devis reçus (3)</span><span class="tag">Devis reçus</span></div>
          ${quote('KB', '#1B6FA8', 'Karim B.', 5, 32, 120, '3 500 DA', '1 j', 'Je passe demain matin', 0.8,
            `<div class="row" style="gap:6px;margin-top:8px"><div class="btn ghost nowrap" style="flex:1.3;padding:6px 4px;font-size:9.5px">Voir le profil</div><div class="btn ghost" style="flex:1;padding:6px;font-size:10.5px">Discuter</div><div class="btn primary" style="flex:1;padding:6px;font-size:10.5px">Accepter</div></div>`)}
          ${quote('YM', '#7B3FA0', 'Yacine M.', 4, 18, 45, '4 000 DA', '2 j', 'Pièces comprises', 2.6)}
          ${quote('ST', '#0E7A55', 'Samir T.', 4, 9, 21, '3 200 DA', '3 j', 'Disponible jeudi', 4.4)}
        </div>`)),
    },

    // 8 ── profil du professionnel
    {
      step: step(8),
      title: 'Découvrez le professionnel',
      say: "Touchez « Voir le profil » pour tout savoir : son identité vérifiée par l'équipe Bricool, ses années d'expérience, les photos de ses réalisations, et les avis des vrais clients.",
      body: phone(screen(`${statusBar()}${appBar('Profil du professionnel')}
        <div class="body"><div class="scroller" data-scroll="6.5,2.5,190">
          <div class="col" style="align-items:center;gap:6px">${avatar('KB', '#1B6FA8', 70)}
            <div class="h">Karim Bouzid</div><div class="small">Plombier · Alger · Membre depuis 2025</div>
            <div class="row" style="gap:6px"><span class="verified" data-pop="1.2">✓ Vérifié par BRICOOL</span><span class="tag" data-pop="1.6">Professionnel déclaré</span></div></div>
          <div class="row" style="justify-content:space-around" data-in="2.4">
            ${[['4,9', 'Note'], ['32', 'Avis'], ['120', 'Missions'], ['12', "Ans d'exp."]].map(([v, l]) => `<div class="col" style="align-items:center;gap:0"><span class="b" style="font-size:15px;color:#C2560A">${v}</span><span class="tiny">${l}</span></div>`).join('')}</div>
          <div class="b" style="font-size:12.5px">Réalisations (6)</div>
          <div class="row" style="gap:6px" data-in="3.6">
            <div class="photo" style="flex:1;height:70px">🛁</div><div class="photo" style="flex:1;height:70px;background:linear-gradient(135deg,#d7ccc8,#8d6e63)">🚿</div><div class="photo" style="flex:1;height:70px;background:linear-gradient(135deg,#c5cae9,#7986cb)">🚰</div></div>
          <div class="b" style="font-size:12.5px">Avis clients (32)</div>
          <div class="card" data-in="5"><div class="row between"><span class="b" style="font-size:11px">Sara K.</span>${stars(5, 10)}</div>
            <div class="small">Travail propre et rapide, il a tout expliqué. Je recommande !</div></div>
          <div class="card"><div class="row between"><span class="b" style="font-size:11px">Mourad A.</span>${stars(5, 10)}</div>
            <div class="small">Ponctuel et prix respecté.</div></div>
          ${button('Accepter ce devis')}
        </div></div>`)),
    },

    // 9 ── accepter + discuter
    {
      step: step(9),
      title: 'Acceptez le devis et discutez',
      say: "Quand un devis vous convient, appuyez sur « Accepter ». Les autres devis sont refusés automatiquement. Discutez avec le professionnel dans l'application : vos numéros restent cachés tant que vous n'avez pas accepté de devis.",
      body: phone(
        screen(`${statusBar()}${appBar("Fuite d'eau sous l'évier")}
          <div class="body">${quote('KB', '#1B6FA8', 'Karim B.', 5, 32, 120, '3 500 DA', '1 j', 'Je passe demain matin', 0,
            `<div style="margin-top:8px">${button('Accepter', { 'data-tap': '1.2' })}</div>`)}</div>
          <div class="dialog" data-in="1.6"><div class="card">
            <div class="b" style="font-size:13px;margin-bottom:6px">Accepter ce devis de 3 500 DA ?</div>
            <div class="small">Les autres devis seront refusés et vos coordonnées partagées avec ce professionnel.</div>
            <div class="row" style="justify-content:flex-end;gap:14px;margin-top:12px"><span class="small b">Annuler</span>
              <span class="b" data-tap="4.0" style="color:#C2560A;font-size:12px">Confirmer</span></div></div></div>`) +
        screen(`${statusBar()}${appBar('Karim B.')}
          <div class="body" style="justify-content:flex-end;gap:8px">
            <div class="sys" data-in="5.2">✓ Devis accepté · coordonnées partagées</div>
            <div class="bubble them" data-in="6.2">Bonjour Amine, je peux passer demain à 10 h. Ça vous va ?</div>
            <div class="bubble me" data-in="8.0">Parfait, à demain ! L'immeuble est au 3e étage.</div>
            <div class="bubble them" data-in="9.6">Très bien, j'apporte les pièces. 👍</div>
            <div class="field row" style="padding:8px 12px"><span class="small grow">Votre message…</span><span style="color:#C2560A">➤</span></div>
          </div>`, { 'data-in': '4.6' }),
      ),
    },

    // 10 ── mission + paiement
    {
      step: step(10),
      title: 'Le jour J : vous payez à la fin',
      say: "Fixez le rendez-vous ensemble dans la mission. Le professionnel vient, fait le travail, puis le marque comme terminé. Vous payez seulement à la fin, en espèces, une fois le travail fini. Aucun paiement à l'avance.",
      body: phone(screen(`${statusBar()}${appBar('Mission')}
        <div class="body">
          <div class="card"><div class="b" style="font-size:13px">Fuite d'eau sous l'évier</div>
            <div class="row" style="gap:8px;margin-top:6px">${avatar('KB', '#1B6FA8', 30)}<span class="small">Karim B. · <b style="color:#C2560A">3 500 DA</b></span></div></div>
          <div class="card" data-in="0.8"><div class="tiny">Rendez-vous</div><div class="b" style="font-size:13px">📅 Demain · 10:00</div>
            <div class="tiny" style="color:#0E7A55;font-weight:600">✓ Créneau confirmé par les deux parties</div></div>
          <div class="card">
            ${[['Confirmée', 1.8], ['En cours', 3.4], ['Terminée', 5.0]].map(([l, t]) => `
              <div class="row" style="gap:8px;padding:3px 0"><span data-pop="${t}" style="width:18px;height:18px;border-radius:50%;background:#0E7A55;color:#fff;font-size:11px;display:flex;align-items:center;justify-content:center">✓</span><span class="b" style="font-size:12px">${l}</span></div>`).join('')}</div>
          <div class="grow"></div>
          ${button('💵 J\'ai payé en espèces', { 'data-tap': '8.2', 'data-in': '6.4' }, 'ok')}
          <div class="tiny" data-in="9.0" style="text-align:center">Paiement déclaré, en attente de confirmation du professionnel.</div>
        </div>`)),
    },

    // 11 ── avis
    {
      step: step(11),
      title: 'Donnez votre avis',
      say: "Enfin, notez le professionnel et laissez un commentaire. Votre avis aide les autres clients à bien choisir. Seuls les clients qui ont vraiment fait appel à lui peuvent laisser un avis.",
      body: phone(screen(`${statusBar()}${appBar('Évaluer le professionnel')}
        <div class="body" style="gap:14px">
          <div class="col" style="align-items:center;gap:6px">${avatar('KB', '#1B6FA8', 60)}<div class="h">Karim B.</div></div>
          <div class="row" style="justify-content:center;gap:6px;font-size:34px">
            ${[0, 1, 2, 3, 4].map((k) => `<span style="position:relative;color:#DDD">★<span data-pop="${(1.0 + k * 0.35).toFixed(2)}" style="position:absolute;left:0;top:0;color:#F2A516">★</span></span>`).join('')}</div>
          ${field('Commentaire', typed('Travail propre et rapide, merci beaucoup !', 3.2, 2.6))}
          ${button('Envoyer', { 'data-tap': '6.6' })}
        </div>
        <div class="toast" data-in="7.2">✓ Merci pour votre avis !</div>`)),
    },

    // 12 ── conclusion
    {
      title: 'BRICOOL, en résumé',
      say: "Avec Bricool, c'est simple : des professionnels vérifiés, des devis gratuits, de vrais avis, et vous payez à la fin. Téléchargez Bricool dès aujourd'hui. C'est gratuit pour les clients !",
      pause: 1.8,
      body: `
        <div class="col" style="align-items:center;gap:22px">
          <div class="list">
            ${[['✅', 'Professionnels vérifiés', "Contrôlés par l'équipe BRICOOL"], ['🧾', 'Devis gratuits', 'Comparez prix, délais et avis'],
              ['⭐', 'Avis réels', 'Seulement après une vraie mission'], ['💵', 'Payez à la fin', 'En espèces, une fois le travail fini']]
              .map(([i, t, s], k) => `<div class="li" data-in="${0.4 + k * 0.9}"><span class="ico">${i}</span><div>${t}<small>${s}</small></div></div>`).join('')}
          </div>
          <div class="pill" data-pop="5.2" style="font-size:19px;padding:13px 24px;background:#1F1A17;color:#fff">📲 Téléchargez BRICOOL</div>
          <div style="color:#fff;font-weight:700;font-size:15px" data-in="6">Gratuit pour les clients</div>
        </div>`,
    },
  ],
};
