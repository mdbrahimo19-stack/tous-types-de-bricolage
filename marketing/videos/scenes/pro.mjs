// Vidéo explicative pour le PROFESSIONNEL (français, voix « Microsoft Paul »).
// Les personnes et numéros montrés sont fictifs. Règles des points : backend/config/settings.py.
import {
  appBar, avatar, bottomNav, button, field, fingerSheet, NAV_PRO, phone, screen, stars, statusBar, typed,
} from '../lib/ui.mjs';

const N = 14; // nombre d'étapes
const step = (n) => `Étape ${n}/${N}`;
const NAVY = '#0A0A0A'; // noir de l'espace Pro
const RED = '#E4002B';

const trades = [
  ['🔧', 'Plombier'], ['💡', 'Électricien'], ['🎨', 'Peintre'], ['❄️', 'Climatisation'], ['🪚', 'Menuisier'],
  ['🧵', 'Couturière'], ['🎂', 'Pâtissière'], ['🍲', 'Cuisinière'], ['🎧', 'DJ des fêtes'], ['🚚', 'Déménageur'],
];

const requestCard = (extra = '', at = 0.6) => `
  <div class="card" data-in="${at}">
    <div class="row between"><span class="tag">🔧 Plomberie</span><span class="tiny b" style="color:${NAVY}">📍 à 2,5 km</span></div>
    <div class="b" style="font-size:13.5px;margin-top:6px">Fuite d'eau sous l'évier</div>
    <div class="small">J'ai une fuite d'eau sous l'évier de la cuisine, ça coule beaucoup.</div>
    <div class="row" style="gap:6px;margin-top:6px">
      <div class="photo" style="width:46px;height:46px;font-size:18px">🚰</div>
      <div class="photo" style="width:46px;height:46px;font-size:18px;background:#D2DCE3">💧</div>
      <div class="col" style="margin-left:4px"><span class="tag hot">⚡ Aujourd'hui</span><span class="tiny">Kouba · il y a 2 min</span></div></div>
    ${extra}
  </div>`;

export default {
  output: 'BRICOOL-professionnel.mp4',
  voice: 'Microsoft Paul',
  rate: 0,
  theme: {
    brand: NAVY, brand2: NAVY, app: NAVY, app2: NAVY, logoAccent: RED, suffix: 'Pro',
  },
  scenes: [
    // 0 ── intro
    {
      title: 'Des clients près de chez vous, sans chercher',
      say: "Vous êtes plombier, électricien, peintre, couturière, pâtissière, ou un autre professionnel ? Avec Bricool, les clients de votre quartier viennent à vous. Voici comment ça marche, étape par étape.",
      body: `
        <div class="col" style="align-items:center;gap:26px">
          <div class="mega" data-pop="0.2">BRI<span>COOL</span></div>
          <div style="display:flex;flex-wrap:wrap;gap:10px;justify-content:center;width:460px">
            ${trades.map(([i, l], k) => `<div class="pill" data-pop="${(0.9 + k * 0.38).toFixed(2)}">${i} ${l}</div>`).join('')}
          </div>
          <div class="pill" data-in="5.4" style="background:${RED};color:#fff">📍 Les demandes de votre quartier, sur votre téléphone</div>
        </div>`,
    },

    // 1 ── choisir l'espace professionnel
    {
      step: step(1),
      title: 'Choisissez « Je suis professionnel »',
      say: "Téléchargez l'application Bricool. Au premier lancement, appuyez sur « Je suis professionnel ». Si vous êtes déjà client, vous pouvez aussi passer à l'espace professionnel depuis votre profil.",
      body: phone(screen(`${statusBar()}
        <div class="body" style="justify-content:center;gap:14px;padding:18px">
          <div style="text-align:center;font-weight:800;font-size:26px;color:${RED}">BRICOOL</div>
          <div style="text-align:center;font-weight:600;font-size:14px">Bienvenue ! Que voulez-vous faire ?</div>
          <div class="hero" style="padding:16px;background:${RED}"><div class="row"><span style="font-size:26px">🏠</span>
            <div class="col"><span class="b" style="font-size:14px">Je cherche un professionnel</span><span style="font-size:10.5px">Publier une demande et recevoir des devis</span></div></div></div>
          <div class="hero" data-tap="4.4" style="padding:16px"><div class="row"><span style="font-size:26px">🧰</span>
            <div class="col"><span class="b" style="font-size:14px">Je suis professionnel</span><span style="font-size:10.5px">(artisan, prestataire) · Recevoir les demandes près de chez moi</span></div></div></div>
          <div class="tiny" style="text-align:center">Vous pourrez changer à tout moment dans le Profil.</div>
        </div>`)),
    },

    // 2 ── compte
    {
      step: step(2),
      title: 'Inscrivez-vous avec votre numéro',
      say: "Inscrivez-vous avec votre numéro de téléphone. Tapez le code reçu par SMS, écrivez votre nom et choisissez votre commune. Acceptez la politique de confidentialité et les conditions des professionnels, puis validez. Pas de mot de passe. Et ne donnez jamais ce code à personne.",
      body: phone(
        screen(`${statusBar(true)}
          <div style="height:200px;background:linear-gradient(180deg,#1A1A1A,${NAVY});color:#fff;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:6px;margin-top:-34px;padding-top:34px">
            <div style="font-weight:800;font-size:28px">BRICOOL <span style="color:#FFFFFF">Pro</span></div><div style="font-size:11px;opacity:.9">🔧 💡 🎨 ❄️ 🧵 🎂</div></div>
          <div class="body">
            <div class="h">Recevez les demandes près de chez vous</div>
            ${field('Numéro de téléphone', typed('0770 45 67 89', 0.8, 2.0))}
            ${button('Continuer', { 'data-tap': '3.4' })}
          </div>`) +
        screen(`${statusBar()}${appBar('Code de vérification')}
          <div class="body">
            <div class="small">Code envoyé par SMS au 0770 45 67 89</div>
            ${field('Code à 6 chiffres', typed('305871', 4.6, 1.3))}
            ${field('Nom complet', typed('Karim Bouzid', 6.2, 1.5))}
            ${field('Votre commune', typed('Kouba, Alger', 8.2, 1.2))}
            <div class="row" style="align-items:flex-start;gap:8px"><span class="check" style="background:#fff"><span data-pop="10.6" style="background:${NAVY};width:16px;height:16px;display:flex;align-items:center;justify-content:center;color:#fff">✓</span></span>
              <span class="tiny" data-tap="10.4">J'ai lu et j'accepte la politique de confidentialité et le traitement de mes données personnelles (loi 18-07).</span></div>
            <div class="row" style="align-items:flex-start;gap:8px"><span class="check" style="background:#fff"><span data-pop="12.8" style="background:${NAVY};width:16px;height:16px;display:flex;align-items:center;justify-content:center;color:#fff;flex:none">✓</span></span>
              <span class="tiny" data-tap="12.6">J'ai lu et j'accepte les conditions d'utilisation pour les professionnels.</span></div>
            ${button('Valider', { 'data-tap': '14.4' })}
          </div>`, { 'data-in': '3.9' }),
      ),
    },

    // 3 ── profil
    {
      step: step(3),
      title: 'Complétez votre profil',
      say: "Complétez votre profil : ajoutez une vraie photo de vous, présentez-vous, indiquez vos années d'expérience et votre statut. Choisissez jusqu'à cinq métiers. Un profil complet inspire confiance aux clients.",
      body: phone(screen(`${statusBar()}${appBar('Mon profil prestataire')}
        <div class="body" style="gap:8px"><div class="scroller" data-scroll="8.4,2.2,120">
          <div class="row" style="gap:12px">
            <div style="position:relative">${avatar('📷', '#9AA7B8', 56)}<div data-pop="1.4" style="position:absolute;inset:0">${avatar('KB', '#1B6FA8', 56)}</div></div>
            <div class="col"><span class="b" style="font-size:13px">Karim Bouzid</span><span class="tiny" data-tap="0.8" style="color:${NAVY};font-weight:700">📷 Changer ma photo</span></div></div>
          <div class="tiny" style="margin-top:-2px">Les clients voient votre photo sur vos devis : une vraie photo de vous inspire confiance.</div>
          ${field('Présentation', typed('Plombier depuis 12 ans. Travail propre, devis clair, intervention rapide.', 2.4, 3.2))}
          <div class="row" style="gap:8px">${field("Années d'expérience", '<span data-in="5.8">12</span>')}${field('Statut', '<span data-in="6.2">Artisan inscrit</span>')}</div>
          <div class="b" style="font-size:12px">Mes catégories (2/5)</div>
          <div class="row" style="gap:6px;flex-wrap:wrap">
            <span class="tag" data-pop="6.8" style="background:${NAVY};color:#fff">🔧 Plomberie</span>
            <span class="tag" data-pop="7.4" style="background:${NAVY};color:#fff">🔥 Chauffage et chaudière</span>
            <span class="tag" style="border:1px dashed ${NAVY}">＋ Ajouter</span></div>
          ${button('Enregistrer')}
        </div></div>`)),
    },

    // 4 ── zone de travail
    {
      step: step(4),
      title: 'Définissez votre zone de travail',
      say: "Définissez votre zone de travail : enregistrez votre position, puis choisissez jusqu'où vous acceptez de vous déplacer. Vous recevez en priorité les demandes des clients les plus proches.",
      body: phone(screen(`${statusBar()}${appBar('Ma zone de travail')}
        <div class="body">
          <div class="small">Vous recevez les demandes des clients situés dans ce rayon, les plus proches en priorité.</div>
          <div style="height:190px;background:#DDE3E8;position:relative;overflow:hidden">
            ${[0, 1, 2, 3].map((k) => `<div style="position:absolute;left:0;right:0;top:${30 + k * 45}px;height:2px;background:rgba(255,255,255,.7)"></div><div style="position:absolute;top:0;bottom:0;left:${40 + k * 70}px;width:2px;background:rgba(255,255,255,.7)"></div>`).join('')}
            <div data-pop="3.6" style="position:absolute;left:50%;top:50%;width:150px;height:150px;margin:-75px 0 0 -75px;border-radius:50%;background:rgba(228,0,43,.16);border:2px solid ${NAVY}"></div>
            <div data-pop="2.2" style="position:absolute;left:50%;top:50%;margin:-16px 0 0 -12px;font-size:26px">📍</div></div>
          ${button('📍 Prendre ma position actuelle', { 'data-tap': '1.6' }, 'ghost')}
          <div class="tiny" data-in="2.4" style="color:#0E7A55;font-weight:700">✓ Position de travail enregistrée</div>
          <div class="card" data-in="3.4"><div class="b" style="font-size:12px">Rayon de déplacement : <span data-count="3.6,1.6,2,10">2</span> km</div>
            <div style="height:6px;border-radius:3px;background:#E4E8EE;margin-top:8px;position:relative">
              <div data-in="3.6" style="position:absolute;left:0;top:0;bottom:0;width:62%;border-radius:3px;background:${NAVY}"></div>
              <div data-in="3.6" style="position:absolute;left:62%;top:-6px;width:18px;height:18px;margin-left:-9px;border-radius:50%;background:#fff;border:3px solid ${NAVY}"></div></div></div>
        </div>`)),
    },

    // 5 ── pièces
    {
      step: step(5),
      title: 'Envoyez vos pièces en photo',
      say: "Pour être validé, envoyez une photo nette de votre pièce d'identité, recto et verso. Vous pouvez ajouter votre carte d'artisan ou un diplôme. Seule l'équipe Bricool peut ouvrir ces images. Les clients ne les voient jamais, et elles sont effacées après la vérification.",
      body: phone(screen(`${statusBar()}${appBar('Mes pièces')}
        <div class="body">
          <div class="small">Envoyez une photo nette de vos pièces. L'équipe BRICOOL les vérifie, puis valide votre compte.</div>
          ${[["Pièce d'identité (recto)", 2.6], ["Pièce d'identité (verso)", 4.2], ["Registre de commerce ou carte d'artisan", 6.4], ['Diplôme ou attestation', null]].map(([l, t]) => `
            <div class="card row"><span style="font-size:18px">🪪</span><span class="b grow" style="font-size:11.5px">${l}</span>
              <span style="position:relative;width:66px;height:24px;flex:none"><span class="btn primary" ${t ? `data-tap="${t}" data-out="${t + 0.4}"` : ''} style="position:absolute;inset:0;padding:4px;font-size:10.5px">Envoyer</span>
                ${t ? `<span class="verified" data-in="${t + 0.6}" style="position:absolute;inset:0;text-align:center;padding-top:5px">✓ Envoyée</span>` : ''}</span></div>`).join('')}
          <div class="card" data-in="9.6" style="background:#F2F2F2"><div class="row" style="align-items:flex-start"><span style="font-size:18px">🔒</span>
            <span class="small" style="color:#0A0A0A">Seule l'équipe BRICOOL peut ouvrir ces images. Les clients ne les voient jamais. Elles sont effacées après la vérification.</span></div></div>
        </div>`)),
    },

    // 6 ── validation
    {
      step: step(6),
      title: "L'équipe BRICOOL valide votre compte",
      say: "L'équipe Bricool vérifie votre identité, puis valide votre compte. Le badge « Vérifié » montre aux clients qu'ils peuvent vous faire confiance. Dès la validation, vous pouvez envoyer des devis.",
      body: phone(screen(`${statusBar()}${appBar('Profil', { back: false })}
        <div class="body">
          <div class="row" style="gap:12px">${avatar('KB', '#1B6FA8', 52)}<div class="col"><span class="b" style="font-size:13.5px">Karim Bouzid</span><span class="tiny">Plombier · Alger</span></div></div>
          <div style="position:relative;height:66px">
            <div class="card" data-out="4.2" style="position:absolute;inset:0;background:#FFF6E8;border-color:#F3D3A3">
              <div class="small">⏳ Votre compte prestataire est en attente de validation par l'équipe. Complétez votre profil en attendant.</div></div>
            <div class="card" data-in="4.6" style="position:absolute;inset:0;background:#E8F6EF;border-color:#A8DCC2">
              <div class="row between"><span class="b" style="font-size:12.5px;color:#0E7A55">Compte validé</span><span data-pop="5.2" class="verified">✓ Vérifié par BRICOOL</span></div>
              <div class="tiny">Vous pouvez maintenant envoyer des devis.</div></div></div>
          <div class="card row between"><span class="small b">🧰 Mon profil prestataire</span>
            <span style="position:relative;width:74px;height:18px"><span class="tag" data-out="4.2" style="position:absolute;right:0">En attente</span><span class="tag" data-pop="4.8" style="position:absolute;right:0;background:#E3F4EC;color:#0E7A55">Validé</span></span></div>
          <div class="card row between"><span class="small b">🪙 Mes points</span><span class="tiny">Points offerts, paiement</span></div>
          <div class="card row between"><span class="small b">🔒 Confidentialité</span><span class="tiny">↗</span></div>
        </div>${bottomNav(NAV_PRO, 4)}`)),
    },

    // 7 ── la sonnerie
    {
      step: step(7),
      title: 'Une demande arrive : votre téléphone sonne 🔔',
      voiceAt: 5.0,
      sounds: [{ file: '../../mobile_ia/android/app/src/main/res/raw/bricool_ring.wav', at: 0.7, volume: 0.8 }],
      say: "Quand un client publie une demande près de chez vous, votre téléphone sonne, même quand l'application est fermée. Vous êtes prévenu tout de suite : répondez vite pour avoir plus de chances d'être choisi.",
      body: phone(screen(`
        <div style="position:absolute;inset:0;background:radial-gradient(120% 90% at 30% 10%,#1A1A1A,#0c0f14)"></div>
        <div style="position:relative;color:#fff;text-align:center;margin-top:90px">
          <div style="font-size:58px;font-weight:700;letter-spacing:1px">10:42</div><div style="font-size:12px;opacity:.85">Lundi 21 décembre</div></div>
        <div class="notif" data-slide="0.7" style="top:200px">
          <div class="row" style="gap:8px"><div style="width:22px;height:22px;border-radius:6px;background:${RED};color:#fff;font-weight:800;font-size:11px;display:flex;align-items:center;justify-content:center">B</div>
            <span class="tiny b">BRICOOL · maintenant</span><span class="grow"></span><span style="font-size:14px">🔔</span></div>
          <div class="b" style="font-size:13px;margin-top:6px">Nouvelle demande près de vous</div>
          <div class="small">Plomberie à 2,5 km : « Fuite d'eau sous l'évier ».</div></div>
        <div data-in="5.2" style="position:absolute;bottom:60px;left:0;right:0;text-align:center;color:#fff;font-size:11px;opacity:.8">Sonnerie BRICOOL · même application fermée</div>
      `, { cls: 'dark' })),
    },

    // 8 ── le fil des travaux
    {
      step: step(8),
      title: 'Consultez la demande',
      say: "Dans l'onglet « Travaux », vous voyez les demandes près de chez vous : le métier, la distance, l'urgence, la description, et les photos du client. Touchez « Voir la demande » pour les détails.",
      body: phone(screen(`${statusBar()}
        <div style="background:linear-gradient(135deg,${NAVY},#1A1A1A);color:#fff;padding:12px 16px 14px;margin-top:-1px">
          <div class="row between"><span class="b" style="font-size:12.5px">Travaux près de chez vous</span><span class="tag" style="background:#E3F4EC;color:#0E7A55">● Disponible</span></div>
          <div style="font-size:10px;opacity:.9;margin-top:4px">🪙 50 points gratuits restants</div></div>
        <div class="body">
          ${requestCard(`<div style="margin-top:8px">${button('Voir la demande', { 'data-tap': '9.6' })}</div>`, 0.6)}
          <div class="card" data-in="2.2" style="opacity:.9"><div class="row between"><span class="tag">🔥 Chauffage et chaudière</span><span class="tiny b">📍 à 4,1 km</span></div>
            <div class="b" style="font-size:12.5px;margin-top:4px">Chaudière qui ne s'allume plus</div><span class="tiny">Cette semaine · Hussein Dey</span></div>
        </div>${bottomNav(NAV_PRO, 0)}`)),
    },

    // 9 ── envoyer un devis (sans IA : éteinte tant que l'ANPDP n'a pas autorisé)
    {
      step: step(9),
      title: 'Envoyez votre devis',
      say: "Proposez votre prix, votre délai, et un petit message au client. Un prix clair et un message poli font la différence. Votre devis reste valable soixante-douze heures.",
      body: phone(screen(`${statusBar()}${appBar('Envoyer un devis')}
        <div class="body" style="gap:8px">
          <div class="card" style="padding:9px 12px;background:#F2F2F2"><span class="b" style="font-size:12px">Fuite d'eau sous l'évier</span><div class="tiny">Budget client : 2 500 – 4 500 DA · à 2,5 km</div></div>
          ${field('Montant (DA)', typed('3 500', 2.4, 0.8))}
          <div class="row" style="gap:8px">${field("Délai d'intervention (jours)", typed('1', 3.4, 0.3))}${field('Durée estimée', typed('2 heures', 3.9, 0.8))}</div>
          ${field('Message au client', typed("Bonjour, je passe demain matin avec les pièces. C'est réparé en 2 heures.", 5.0, 3.0))}
          ${button('Envoyer un devis', { 'data-tap': '8.6' })}
        </div>
        <div class="toast" data-in="9.1">✓ Devis envoyé au client.</div>`)),
    },

    // 10 ── devis accepté et discussion
    {
      step: step(10),
      title: 'Le client accepte : vous discutez',
      say: "Quand le client accepte votre devis, vous êtes prévenu, et ses coordonnées vous sont partagées. Discutez avec lui dans l'application pour organiser l'intervention.",
      body: phone(screen(`${statusBar()}${appBar('Sara K.')}
        <div class="body" style="justify-content:flex-end;gap:8px">
          <div class="sys" data-in="2.0">✓ Devis accepté · coordonnées partagées</div>
          <div class="bubble me" data-in="3.4">Bonjour Sara, je peux passer demain à 10 h ?</div>
          <div class="bubble them" data-in="5.0">Oui parfait ! C'est au 3e étage, merci.</div>
          <div class="bubble me" data-in="6.6">Très bien, à demain. 👍</div>
          <div class="field row" style="padding:8px 12px"><span class="small grow">Votre message…</span><span style="color:${NAVY}">➤</span></div>
        </div>
        <div class="notif" data-slide="0.4" data-out="3.0">
          <div class="row" style="gap:8px"><span class="tiny b">BRICOOL · maintenant</span><span class="grow"></span><span>🎉</span></div>
          <div class="b" style="font-size:12.5px;margin-top:4px">Devis accepté !</div>
          <div class="small">Sara K. a accepté votre devis de 3 500 DA.</div></div>`)),
    },

    // 11 ── jour J : arrivée par GPS
    {
      step: step(11),
      title: 'Le jour J : appuyez sur « Je suis arrivé »',
      say: "Proposez un créneau : le client le confirme. Le jour J, une fois devant chez lui, appuyez sur « Je suis arrivé ». Votre position est lue une seule fois, pour confirmer votre venue, et le client est prévenu. Il ne répond pas ? Appuyez sur « Le client est absent ». Attention : trop d'absences de votre part suspendent votre compte.",
      body: phone(screen(`${statusBar()}${appBar('Mission')}
        <div class="body">
          <div class="card"><div class="b" style="font-size:13px">Fuite d'eau sous l'évier</div>
            <div class="row" style="gap:8px;margin-top:6px">${avatar('SK', '#B23C0A', 30)}<span class="small">Sara K. · <b style="color:${NAVY}">3 500 DA</b></span></div></div>
          <div class="card"><div class="tiny">Rendez-vous</div><div class="b" style="font-size:13px">📅 Demain · 10:00</div>
            <div class="tiny" data-in="2.0" style="color:#0E7A55;font-weight:600">✓ Créneau confirmé par les deux parties</div>
            <div class="tiny" data-in="8.4" style="color:#0E7A55;font-weight:700">📍 Artisan arrivé sur place : 09:58</div></div>
          ${button('📍 Je suis arrivé', { 'data-tap': '7.4' })}
          <div class="tiny">Une fois devant chez le client, appuyez sur « Je suis arrivé » : votre position est lue une seule fois pour confirmer votre venue.</div>
          <div data-in="14.2">${button('Le client est absent', {}, 'ghost')}</div>
        </div>
        <div class="toast" data-in="8.4" data-out="13.6">✓ Arrivée confirmée. Le client est prévenu.</div>`)),
    },

    // 12 ── fin du travail, paiement et empreinte
    {
      step: step(12),
      title: 'Terminez, puis confirmez le paiement',
      say: "Une fois le travail fini, appuyez sur « Terminer l'intervention ». Le client confirme et vous paie en espèces. Appuyez alors sur « Confirmer avoir reçu le paiement », et posez votre doigt. Votre empreinte protège vos paiements : elle reste dans votre téléphone, Bricool ne la reçoit jamais.",
      body: phone(screen(`${statusBar()}${appBar('Mission')}
        <div class="body">
          <div class="card"><div class="b" style="font-size:13px">Fuite d'eau sous l'évier</div>
            <div class="row" style="gap:8px;margin-top:6px">${avatar('SK', '#B23C0A', 30)}<span class="small">Sara K. · <b style="color:${NAVY}">3 500 DA</b></span></div></div>
          <div class="card">
            ${[['Confirmée', 0.4], ['En cours', 0.8], ['Terminée', 3.6], ['Payée', 13.4]].map(([l, t]) => `
              <div class="row" style="gap:8px;padding:3px 0"><span style="position:relative;width:18px;height:18px;border-radius:50%;border:2px solid #CFCFCF"><span data-pop="${t}" style="position:absolute;inset:-2px;border-radius:50%;background:#0E7A55;color:#fff;font-size:11px;display:flex;align-items:center;justify-content:center">✓</span></span><span class="b" style="font-size:12px">${l}</span></div>`).join('')}</div>
          <div class="tiny" data-in="5.0" style="color:#0E7A55;font-weight:700">✓ Travail effectué, confirmé par le client.</div>
          <div style="position:relative;height:44px">
            <div data-out="3.8" style="position:absolute;inset:0">${button("✓ Terminer l'intervention", { 'data-tap': '3.0' })}</div>
            <div data-in="6.6" data-out="13.0" style="position:absolute;inset:0">${button('💵 Confirmer avoir reçu le paiement', { 'data-tap': '9.6', style: 'font-size:11px;white-space:nowrap' })}</div></div>
        </div>
        ${fingerSheet('Confirmez le paiement avec votre empreinte', 'Reconnu', 10.1, 11.6)}`)),
    },

    // 13 ── avis et réalisations
    {
      step: step(13),
      title: 'Avis et réalisations : votre vitrine',
      say: "Après chaque mission, le client vous laisse un avis. Ajoutez aussi les photos de vos plus beaux travaux, avant et après. Plus vous avez de bons avis et de belles réalisations, plus les clients vous choisissent.",
      body: phone(screen(`${statusBar()}${appBar('Mes réalisations')}
        <div class="body" style="gap:9px">
          <div class="tiny">Montrez vos plus beaux travaux (avant / après) : les clients les voient sur votre profil.</div>
          <div class="grid" style="gap:6px">
            ${[['🛁', '#cfd8dc,#90a4ae'], ['🚿', '#d7ccc8,#8d6e63'], ['🚰', '#c5cae9,#7986cb'], ['🔥', '#ffe0b2,#fb8c00']]
              .map(([e, g], k) => `<div class="photo" data-pop="${(0.6 + k * 0.5).toFixed(1)}" style="height:66px;background:linear-gradient(135deg,${g})">${e}</div>`).join('')}
            <div class="photo" data-tap="2.4" style="height:66px;background:#fff;border:1.5px dashed ${NAVY};color:${NAVY};font-size:10.5px;font-weight:700">＋ Ajouter</div></div>
          <div class="b" style="font-size:12.5px">Avis clients</div>
          <div class="card" data-in="5.2"><div class="row between"><span class="b" style="font-size:11px">Sara K.</span>${stars(5, 10)}</div>
            <div class="small">Travail propre et rapide, il a tout expliqué. Je recommande !</div>
            <div data-in="7.6" style="margin-top:6px;border-left:3px solid ${NAVY};padding-left:8px"><div class="tiny b">Réponse du professionnel</div><div class="tiny">Merci Sara, au plaisir !</div></div></div>
        </div>`)),
    },

    // 14 ── points
    {
      tempo: 0.92,
      step: step(14),
      title: 'Combien ça coûte ? Seulement quand vous gagnez un client',
      say: "Combien ça coûte ? À l'inscription, Bricool vous offre cinquante points : vos deux premiers clients sont gratuits. Ensuite, chaque client qui accepte votre devis coûte vingt-cinq points, soit deux cent cinquante dinars. Si le client annule ou est absent, vos points vous sont rendus, sauf abus. Réglez par BaridiMob : envoyez la capture, puis confirmez avec votre empreinte. Pensez à régler avant deux mille dinars dus : au-delà, le compte est bloqué jusqu'au paiement.",
      body: phone(screen(`${statusBar()}${appBar('Mes points')}
        <div class="body" style="gap:8px">
          <div class="row" style="gap:8px;align-items:stretch">
            <div class="card grow" style="text-align:center"><div class="tiny">Points offerts restants</div><div class="big" style="color:#0E7A55"><span data-count="3.0,1.2,50,25">50</span></div></div>
            <div class="card grow" style="text-align:center"><div class="tiny">Points à payer</div><div class="big" style="color:${NAVY}">0</div></div></div>
          <div class="card" data-in="1.0" style="background:#F2F2F2"><div class="tiny" style="line-height:1.45;color:#0A0A0A">Chaque client qui accepte votre devis = <b>25 points (250 DA)</b>. Vos points offerts sont utilisés en premier. À <b>2 000 DA</b> à payer, le compte est bloqué jusqu'au paiement.</div></div>
          <div class="b" style="font-size:12px;border-top:2px solid #0A0A0A;padding-top:6px">Historique</div>
          <div class="card row between" data-in="0.4" style="padding:9px"><span class="tiny b">🎁 Points offerts à l'inscription</span><span class="tiny b" style="color:#0E7A55">+50</span></div>
          <div class="card row between" data-in="3.0" style="padding:9px"><span class="tiny b">−25 points · Fuite d'eau sous l'évier</span><span class="tiny">Offert</span></div>
          <div class="card row between" data-in="14.4" style="padding:9px"><span class="tiny b">↩ Client absent : points rendus</span><span class="tiny b" style="color:#0E7A55">+25</span></div>
          <div class="grow"></div>
          <div data-in="18.6">${button('Envoyer la preuve de paiement', { 'data-tap': '21.4' })}</div>
        </div>
        ${fingerSheet('Confirmez le paiement avec votre empreinte', 'Reconnu', 22.0, 23.6)}`)),
    },

    // 15 ── conclusion
    {
      title: 'Nos conseils pour réussir',
      say: "Nos conseils pour réussir : répondez vite, montrez vos réalisations, soyez ponctuel, et soignez chaque client. Téléchargez Bricool, choisissez « Je suis professionnel », et recevez vos premiers clients dès aujourd'hui !",
      pause: 1.8,
      body: `
        <div class="col" style="align-items:center;gap:22px">
          <div class="list">
            ${[['⚡', 'Répondez vite', 'Les clients attendent une réponse rapide'], ['📸', 'Montrez vos réalisations', 'Des photos avant / après'],
              ['⏰', 'Soyez ponctuel', 'Respectez le créneau confirmé'], ['⭐', 'Soignez chaque client', 'Les bons avis attirent les clients']]
              .map(([i, t, s], k) => `<div class="li" data-in="${0.4 + k * 1.0}"><span class="ico">${i}</span><div>${t}<small>${s}</small></div></div>`).join('')}
          </div>
          <div class="pill" data-pop="6.0" style="font-size:19px;padding:13px 24px;background:${RED};color:#fff">📲 Téléchargez BRICOOL</div>
          <div style="color:#fff;font-weight:700;font-size:15px" data-in="6.8">Choisissez « Je suis professionnel »</div>
        </div>`,
    },
  ],
};
