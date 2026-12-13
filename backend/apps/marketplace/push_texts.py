"""Textes envoyés au téléphone par Firebase (Google, hors d'Algérie).

Ils sont volontairement généraux : ni nom, ni titre de demande, ni montant. Le détail se lit
dans l'application (demande, mission, message, points).
"""

_OPEN = {
    "fr": "Ouvrez BRICOOL pour voir le détail.",
    "ar": "افتح BRICOOL لرؤية التفاصيل.",
    "en": "Open BRICOOL to see the details.",
}
_DEFAULT = {"fr": "Nouvelle notification", "ar": "إشعار جديد", "en": "New notification"}

_TITLES = {
    "request_nearby": {"fr": "Nouvelle demande près de vous", "ar": "طلب جديد بالقرب منك", "en": "New request near you"},
    "request_no_provider": {"fr": "Recherche en cours", "ar": "البحث جارٍ", "en": "Search in progress"},
    "quote_received": {"fr": "Nouveau devis reçu", "ar": "عرض سعر جديد", "en": "New quote received"},
    "quote_accepted": {"fr": "Devis accepté", "ar": "تم قبول عرضك", "en": "Quote accepted"},
    "quote_rejected": {"fr": "Devis non retenu", "ar": "لم يتم اختيار عرضك", "en": "Quote not selected"},
    "new_message": {"fr": "Nouveau message", "ar": "رسالة جديدة", "en": "New message"},
    "mission_scheduled": {"fr": "Proposition de rendez-vous", "ar": "اقتراح موعد", "en": "Appointment proposal"},
    "mission_started": {"fr": "Votre artisan est arrivé", "ar": "وصل الحرفي", "en": "Your professional has arrived"},
    "mission_completed": {"fr": "Le travail est-il effectué ?", "ar": "هل تم إنجاز العمل؟", "en": "Has the work been done?"},
    "attendance_question": {"fr": "Le travail est-il effectué ?", "ar": "هل تم إنجاز العمل؟", "en": "Has the work been done?"},
    "work_confirmed": {"fr": "Travail confirmé par le client", "ar": "أكد الزبون إنجاز العمل", "en": "Work confirmed by the client"},
    "work_not_done": {"fr": "Travail non effectué selon le client", "ar": "العمل لم يُنجز حسب الزبون", "en": "Work not done according to the client"},
    "work_auto_confirmed": {"fr": "Travail considéré comme effectué", "ar": "يُعتبر العمل منجزاً", "en": "Work considered done"},
    "mission_cancelled": {"fr": "Mission annulée", "ar": "أُلغيت المهمة", "en": "Job cancelled"},
    "no_show_reported": {"fr": "Absence signalée par le client", "ar": "أبلغ الزبون عن غيابك", "en": "Absence reported by the client"},
    "absence_contested": {"fr": "Absence contestée", "ar": "اعتراض على الغياب", "en": "Absence disputed"},
    "payment_declared": {"fr": "Paiement déclaré", "ar": "تم التصريح بالدفع", "en": "Payment declared"},
    "review_received": {"fr": "Nouvel avis", "ar": "تقييم جديد", "en": "New review"},
    "account_blocked": {"fr": "Paiement à faire", "ar": "يوجد دفع مطلوب", "en": "Payment needed"},
    "account_suspended": {"fr": "Votre compte est en vérification", "ar": "حسابك قيد التحقق", "en": "Your account is under review"},
    "payment_approved": {"fr": "Paiement validé", "ar": "تم تأكيد الدفع", "en": "Payment approved"},
    "account_approved": {"fr": "Votre compte est validé", "ar": "تم قبول حسابك", "en": "Your account is approved"},
    "account_rejected": {"fr": "Votre compte n'est pas validé", "ar": "لم يتم قبول حسابك", "en": "Your account is not approved"},
    "document_rejected": {"fr": "Pièce à renvoyer", "ar": "وثيقة يجب إعادة إرسالها", "en": "Document to send again"},
    "contact_reply": {"fr": "Réponse de BRICOOL", "ar": "رد من BRICOOL", "en": "Reply from BRICOOL"},
    "payment_rejected": {"fr": "Paiement non validé", "ar": "لم يتم تأكيد الدفع", "en": "Payment not approved"},
}


def push_text(type_, language):
    """(titre, texte) généraux pour ce type de notification, dans la langue de la personne."""
    lang = language if language in _OPEN else "fr"
    return _TITLES.get(type_, _DEFAULT)[lang], _OPEN[lang]
