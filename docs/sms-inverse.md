# SMS inversé : vérifier un numéro sans envoyer de SMS

1. L'utilisateur saisit son numéro. L'app affiche « BRICOOL 482915 ».
2. Il appuie sur « Envoyer le SMS » : son application SMS s'ouvre, message déjà rédigé.
3. Il l'envoie au numéro BRICOOL (il paie un SMS normal, BRICOOL ne paie rien).
4. Votre téléphone le reçoit et prévient le serveur. L'app se connecte toute seule.

## Essayer sur le PC, sans passerelle

Dans `backend/.env` :

    OTP_MODE=inbound
    OTP_INBOUND_NUMBER=+213XXXXXXXXX
    OTP_INBOUND_SIGNING_KEY=essai-local

Lancez le serveur et l'app, saisissez un numéro, appuyez sur « Envoyer le SMS » mais ne
l'envoyez pas. Puis, avec le code affiché :

    python manage.py simulate_inbound_sms 0555123456 "BRICOOL 482915"

L'app doit se connecter en 3 secondes environ. Cette commande est refusée en production.

## Avec le vrai téléphone

Le serveur doit avoir une adresse **HTTPS** publique avec un certificat valide (c'est le cas du VPS
avec Caddy). Le VPN n'est pas nécessaire : c'est le téléphone qui appelle le serveur.

1. Installez **SMS Gateway for Android** (https://sms-gate.app), autorisez la lecture des SMS et
   désactivez l'optimisation de batterie. Activez le serveur local.
2. Dans Settings → Webhooks → Signing Key, mettez une longue clé aléatoire
   (`python -c "import secrets; print(secrets.token_urlsafe(40))"`) et la même dans
   `OTP_INBOUND_SIGNING_KEY` du serveur.
3. Depuis un PC sur le même Wi-Fi, enregistrez l'adresse du serveur (identifiants affichés dans l'app) :

       curl -X POST -u UTILISATEUR:MOTDEPASSE -H "Content-Type: application/json" \
         -d '{"url": "https://VOTRE-DOMAINE/api/auth/otp/inbound/webhook/", "event": "sms:received"}' \
         http://IP-DU-TELEPHONE:8080/webhooks

4. Dans `deploy/.env` : `OTP_MODE=inbound`, `OTP_INBOUND_NUMBER`, `OTP_INBOUND_SIGNING_KEY`,
   puis `docker compose up -d`.
5. Inscrivez-vous depuis un autre téléphone. Admin → « Vérifications par SMS reçu » montre le résultat.

## Limites à connaître

- **Sécurité** : un numéro d'expéditeur peut être falsifié par un attaquant équipé, qui pourrait
  alors ouvrir le compte de quelqu'un d'autre. Un code envoyé par SMS (`OTP_MODE=send`) est plus
  sûr. Convient à une bêta ; à remplacer avant un lancement public, surtout s'il y a des paiements.
- **Vos SMS personnels** : le téléphone transmet au serveur TOUS les SMS reçus, codes bancaires
  compris. BRICOOL ne garde et ne journalise que ce qui valide un numéro, mais ils transitent par
  le serveur. Mieux vaut une puce qui ne sert à rien d'autre.
- Le numéro BRICOOL est visible par tous les utilisateurs.
- Téléphone éteint ou sans internet = aucune inscription. SMS non reçu = l'utilisateur recommence.
- Les devis et rendez-vous restent signalés par les notifications de l'application, gratuites.
- Un appel du téléphone passerelle vieux de plus de 15 minutes est ignoré (appel rejoué, ou SMS
  arrivé après l'expiration de son code).
- **Avant d'activer ce mode pour le public** : mettre à jour la politique de confidentialité et le
  site web (le SMS passe par le téléphone passerelle et le numéro BRICOOL devient visible), puis
  le déclarer à l'ANPDP.
