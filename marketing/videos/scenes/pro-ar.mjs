// Vidéo explicative pour le PROFESSIONNEL, en ARABE standard simple (écrans = textes arabes de l'app).
// Voix de brouillon « Microsoft Naayf » ; version finale avec une vraie voix (import-voice.mjs).
// Les personnes et numéros montrés sont fictifs. Règles des points : backend/config/settings.py.
import {
  appBar, avatar, bottomNav, button, field, fingerSheet, NAV_PRO_AR, phone, screen, stars, statusBar, typed,
} from '../lib/ui.mjs';

const N = 14;
const step = (n) => `المرحلة ${n}/${N}`;
const NAVY = '#0A0A0A'; // noir de l'espace Pro
const RED = '#E4002B';
const ltr = { dir: 'ltr', style: 'text-align:right' };

const trades = [
  ['🔧', 'سبّاك'], ['💡', 'كهربائي'], ['🎨', 'دهّان'], ['❄️', 'تكييف'], ['🪚', 'نجّار'],
  ['🧵', 'خيّاطة'], ['🎂', 'صانعة حلويات'], ['🍲', 'طبّاخة'], ['🎧', 'دي جي للأعراس'], ['🚚', 'نقل الأثاث'],
];

const requestCard = (extra = '', at = 0.6) => `
  <div class="card" data-in="${at}">
    <div class="row between"><span class="tag">🔧 سباكة</span><span class="tiny b" style="color:${NAVY}">📍 على بعد 2,5 كم</span></div>
    <div class="b" style="font-size:14px;margin-top:6px">تسرّب ماء تحت المغسلة</div>
    <div class="small">عندي تسرّب ماء تحت مغسلة المطبخ، والماء يسيل كثيراً.</div>
    <div class="row" style="gap:6px;margin-top:6px">
      <div class="photo" style="width:46px;height:46px;font-size:18px">🚰</div>
      <div class="photo" style="width:46px;height:46px;font-size:18px;background:#D2DCE3">💧</div>
      <div class="col" style="margin-right:4px"><span class="tag hot">⚡ اليوم</span><span class="tiny">القبة · قبل دقيقتين</span></div></div>
    ${extra}
  </div>`;

export default {
  output: 'BRICOOL-professionnel-arabe.mp4',
  voice: 'Microsoft Naayf',
  rate: 0,
  theme: {
    brand: NAVY, brand2: NAVY, app: NAVY, app2: NAVY, logoAccent: RED, suffix: 'Pro', rtl: true,
  },
  scenes: [
    // 0 ── intro
    {
      title: 'زبائن بالقرب منك، بدون بحث',
      say: 'هل أنت سبّاك، أو كهربائي، أو دهّان، أو خيّاطة، أو صانعة حلويات، أو مهني آخر؟ مع بريكول، يأتيك زبائن حيّك. إليك كيف يعمل، خطوة بخطوة.',
      body: `
        <div class="col" style="align-items:center;gap:26px">
          <div class="mega" data-pop="0.2">BRI<span>COOL</span></div>
          <div style="display:flex;flex-wrap:wrap;gap:10px;justify-content:center;width:460px">
            ${trades.map(([i, l], k) => `<div class="pill" data-pop="${(0.9 + k * 0.38).toFixed(2)}">${i} ${l}</div>`).join('')}
          </div>
          <div class="pill" data-in="5.4" style="background:${RED};color:#fff">📍 طلبات حيّك على هاتفك</div>
        </div>`,
    },

    // 1 ── choisir l'espace professionnel
    {
      tempo: 0.8,
      step: step(1),
      title: 'اختر «أنا مهني»',
      say: 'حمّل تطبيق بريكول. عند أول تشغيل، اضغط على «أنا مهني». وإذا كنت زبوناً من قبل، يمكنك الانتقال إلى فضاء المهني من حسابك.',
      body: phone(screen(`${statusBar()}
        <div class="body" style="justify-content:center;gap:14px;padding:18px">
          <div style="text-align:center;font-weight:800;font-size:26px;color:${RED};font-family:Poppins">BRICOOL</div>
          <div style="text-align:center;font-weight:600;font-size:15px">مرحباً! ماذا تريد أن تفعل؟</div>
          <div class="hero" style="padding:16px;background:${RED}"><div class="row"><span style="font-size:26px">🏠</span>
            <div class="col"><span class="b" style="font-size:15px">أبحث عن مهني</span><span style="font-size:11px">انشر طلباً واستلم عروض الأسعار</span></div></div></div>
          <div class="hero" data-tap="4.4" style="padding:16px"><div class="row"><span style="font-size:26px">🧰</span>
            <div class="col"><span class="b" style="font-size:15px">أنا مهني (حرفي، مقدّم خدمة)</span><span style="font-size:11px">استلم الطلبات القريبة مني</span></div></div></div>
          <div class="tiny" style="text-align:center">يمكنك التغيير في أي وقت من الملف.</div>
        </div>`)),
    },

    // 2 ── compte
    {
      tempo: 0.74,
      step: step(2),
      title: 'سجّل برقم هاتفك',
      say: 'سجّل برقم هاتفك. اكتب الرمز الذي يصلك في رسالة قصيرة، ثم اسمك، واختر بلديتك. وافق على سياسة الخصوصية وعلى شروط المهنيين، ثم أكّد. بدون كلمة سر. ولا تعطِ هذا الرمز لأي أحد.',
      body: phone(
        screen(`${statusBar(true)}
          <div style="height:200px;background:linear-gradient(180deg,#1A1A1A,${NAVY});color:#fff;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:6px;margin-top:-34px;padding-top:34px">
            <div style="font-weight:800;font-size:28px;font-family:Poppins" dir="ltr">BRICOOL <span style="color:#FFFFFF">Pro</span></div><div style="font-size:11px;opacity:.9">🔧 💡 🎨 ❄️ 🧵 🎂</div></div>
          <div class="body">
            <div class="h">استلم الطلبات القريبة منك</div>
            ${field('رقم الهاتف', typed('0770 45 67 89', 0.8, 2.0), ltr)}
            ${button('متابعة', { 'data-tap': '3.4' })}
          </div>`) +
        screen(`${statusBar()}${appBar('رمز التحقق')}
          <div class="body">
            <div class="small">تم إرسال الرمز عبر SMS إلى <span dir="ltr">0770 45 67 89</span></div>
            ${field('رمز من 6 أرقام', typed('305871', 4.6, 1.3), ltr)}
            ${field('الاسم الكامل', typed('كريم بوزيد', 6.2, 1.5))}
            ${field('بلديتك', typed('القبة، الجزائر', 8.2, 1.2))}
            <div class="row" style="align-items:flex-start;gap:8px"><span class="check" style="background:#fff"><span data-pop="10.6" style="background:${NAVY};width:16px;height:16px;display:flex;align-items:center;justify-content:center;color:#fff">✓</span></span>
              <span class="tiny" data-tap="10.4">قرأت وأوافق على سياسة الخصوصية وعلى معالجة معطياتي الشخصية (القانون 18-07).</span></div>
            <div class="row" style="align-items:flex-start;gap:8px"><span class="check" style="background:#fff"><span data-pop="12.8" style="background:${NAVY};width:16px;height:16px;display:flex;align-items:center;justify-content:center;color:#fff;flex:none">✓</span></span>
              <span class="tiny" data-tap="12.6">قرأت وأوافق على شروط الاستخدام الخاصة بالمهنيين.</span></div>
            ${button('تأكيد', { 'data-tap': '14.4' })}
          </div>`, { 'data-in': '3.9' }),
      ),
    },

    // 3 ── profil
    {
      tempo: 0.85,
      step: step(3),
      title: 'أكمل ملفك',
      say: 'أكمل ملفك: أضف صورة حقيقية لك، وقدّم نفسك، وحدّد سنوات خبرتك ووضعيتك. اختر حتى خمس حرف. الملف الكامل يبعث الثقة في الزبائن.',
      body: phone(screen(`${statusBar()}${appBar('ملفي كمقدّم خدمات')}
        <div class="body" style="gap:8px"><div class="scroller" data-scroll="8.4,2.2,120">
          <div class="row" style="gap:12px">
            <div style="position:relative">${avatar('📷', '#9AA7B8', 56)}<div data-pop="1.4" style="position:absolute;inset:0">${avatar('ك', '#1B6FA8', 56)}</div></div>
            <div class="col"><span class="b" style="font-size:13.5px">كريم بوزيد</span><span class="tiny" data-tap="0.8" style="color:${NAVY};font-weight:700">📷 تغيير صورتي</span></div></div>
          <div class="tiny" style="margin-top:-2px">يرى الزبائن صورتك على عروضك: صورة حقيقية لك تبعث على الثقة.</div>
          ${field('تقديم', typed('سبّاك منذ 12 سنة. عمل نظيف، وسعر واضح، وتدخل سريع.', 2.4, 3.2))}
          <div class="row" style="gap:8px">${field('سنوات الخبرة', '<span data-in="5.8">12</span>')}${field('الوضعية', '<span data-in="6.2">حرفي مسجل</span>')}</div>
          <div class="b" style="font-size:12.5px">أصنافي (2/5)</div>
          <div class="row" style="gap:6px;flex-wrap:wrap">
            <span class="tag" data-pop="6.8" style="background:${NAVY};color:#fff">🔧 سباكة</span>
            <span class="tag" data-pop="7.4" style="background:${NAVY};color:#fff">🔥 تدفئة وسخانات</span>
            <span class="tag" style="border:1px dashed ${NAVY}">＋ إضافة صنف</span></div>
          ${button('حفظ')}
        </div></div>`)),
    },

    // 4 ── zone de travail
    {
      tempo: 0.85,
      step: step(4),
      title: 'حدّد منطقة عملك',
      say: 'حدّد منطقة عملك: سجّل موقعك، ثم اختر المسافة التي تقبل التنقل إليها. تصلك أولاً طلبات الزبائن الأقرب إليك.',
      body: phone(screen(`${statusBar()}${appBar('منطقة عملي')}
        <div class="body">
          <div class="small">تصلك طلبات الزبائن داخل هذا النطاق، والأقرب أولاً.</div>
          <div style="height:190px;background:#DDE3E8;position:relative;overflow:hidden" dir="ltr">
            ${[0, 1, 2, 3].map((k) => `<div style="position:absolute;left:0;right:0;top:${30 + k * 45}px;height:2px;background:rgba(255,255,255,.7)"></div><div style="position:absolute;top:0;bottom:0;left:${40 + k * 70}px;width:2px;background:rgba(255,255,255,.7)"></div>`).join('')}
            <div data-pop="3.6" style="position:absolute;left:50%;top:50%;width:150px;height:150px;margin:-75px 0 0 -75px;border-radius:50%;background:rgba(228,0,43,.16);border:2px solid ${NAVY}"></div>
            <div data-pop="2.2" style="position:absolute;left:50%;top:50%;margin:-16px 0 0 -12px;font-size:26px">📍</div></div>
          ${button('📍 اعتمد موقعي الحالي', { 'data-tap': '1.6' }, 'ghost')}
          <div class="tiny" data-in="2.4" style="color:#0E7A55;font-weight:700">✓ تم حفظ موقع العمل</div>
          <div class="card" data-in="3.4"><div class="b" style="font-size:12.5px">نطاق التنقل: <span data-count="3.6,1.6,2,10">2</span> كم</div>
            <div style="height:6px;border-radius:3px;background:#E4E8EE;margin-top:8px;position:relative">
              <div data-in="3.6" style="position:absolute;right:0;top:0;bottom:0;width:62%;border-radius:3px;background:${NAVY}"></div>
              <div data-in="3.6" style="position:absolute;right:62%;top:-6px;width:18px;height:18px;margin-right:-9px;border-radius:50%;background:#fff;border:3px solid ${NAVY}"></div></div></div>
        </div>`)),
    },

    // 5 ── pièces
    {
      step: step(5),
      title: 'أرسل صور وثائقك',
      say: 'ليُعتمد حسابك، أرسل صورة واضحة لبطاقة هويتك، من الوجه الأمامي والخلفي. ويمكنك إضافة بطاقة الحرفي أو شهادة. فريق بريكول وحده يستطيع فتح هذه الصور. لا يراها الزبائن أبداً، وتُحذف بعد التحقق.',
      body: phone(screen(`${statusBar()}${appBar('وثائقي')}
        <div class="body">
          <div class="small">أرسل صورة واضحة لوثائقك. يتحقق منها فريق BRICOOL ثم يفعّل حسابك.</div>
          ${[['بطاقة الهوية (الوجه الأمامي)', 2.6], ['بطاقة الهوية (الوجه الخلفي)', 4.2], ['السجل التجاري أو بطاقة الحرفي', 6.4], ['شهادة أو إفادة', null]].map(([l, t]) => `
            <div class="card row"><span style="font-size:18px">🪪</span><span class="b grow" style="font-size:11.5px">${l}</span>
              <span style="position:relative;width:66px;height:24px;flex:none"><span class="btn primary" ${t ? `data-tap="${t}" data-out="${t + 0.4}"` : ''} style="position:absolute;inset:0;padding:4px;font-size:10.5px">إرسال</span>
                ${t ? `<span class="verified" data-in="${t + 0.6}" style="position:absolute;inset:0;text-align:center;padding-top:5px">✓ أُرسلت</span>` : ''}</span></div>`).join('')}
          <div class="card" data-in="9.6" style="background:#F2F2F2"><div class="row" style="align-items:flex-start"><span style="font-size:18px">🔒</span>
            <span class="small" style="color:#0A0A0A">فريق BRICOOL وحده يستطيع فتح هذه الصور. لا يراها الزبائن أبداً، وتُحذف بعد التحقق.</span></div></div>
        </div>`)),
    },

    // 6 ── validation
    {
      step: step(6),
      title: 'فريق BRICOOL يعتمد حسابك',
      say: 'يتحقق فريق بريكول من هويتك، ثم يعتمد حسابك. شارة «موثّق» تُظهر للزبائن أنهم يستطيعون الوثوق بك. بعد الاعتماد، يمكنك إرسال عروض الأسعار.',
      body: phone(screen(`${statusBar()}${appBar('حسابي', { back: false })}
        <div class="body">
          <div class="row" style="gap:12px">${avatar('ك', '#1B6FA8', 52)}<div class="col"><span class="b" style="font-size:14px">كريم بوزيد</span><span class="tiny">سبّاك · الجزائر</span></div></div>
          <div style="position:relative;height:70px">
            <div class="card" data-out="4.2" style="position:absolute;inset:0;background:#FFF6E8;border-color:#F3D3A3">
              <div class="small">⏳ حسابك كمقدّم خدمات في انتظار موافقة الفريق. أكمل ملفك في الأثناء.</div></div>
            <div class="card" data-in="4.6" style="position:absolute;inset:0;background:#E8F6EF;border-color:#A8DCC2">
              <div class="row between"><span class="b" style="font-size:13px;color:#0E7A55">تم اعتماد الحساب</span><span data-pop="5.2" class="verified">✓ موثّق من BRICOOL</span></div>
              <div class="tiny">يمكنك الآن إرسال عروض الأسعار.</div></div></div>
          <div class="card row between"><span class="small b">🧰 ملفي كمقدّم خدمات</span>
            <span style="position:relative;width:74px;height:18px"><span class="tag" data-out="4.2" style="position:absolute;left:0">في الانتظار</span><span class="tag" data-pop="4.8" style="position:absolute;left:0;background:#E3F4EC;color:#0E7A55">مُعتمد</span></span></div>
          <div class="card row between"><span class="small b">🪙 نقاطي</span><span class="tiny">النقاط المجانية، الدفع</span></div>
          <div class="card row between"><span class="small b">🔒 الخصوصية</span><span class="tiny">↗</span></div>
        </div>${bottomNav(NAV_PRO_AR, 4)}`)),
    },

    // 7 ── la sonnerie
    {
      step: step(7),
      title: 'يصل طلب: هاتفك يرنّ 🔔',
      voiceAt: 5.0,
      sounds: [{ file: '../../mobile_ia/android/app/src/main/res/raw/bricool_ring.wav', at: 0.7, volume: 0.8 }],
      say: 'عندما ينشر زبون طلباً بالقرب منك، يرنّ هاتفك، حتى والتطبيق مغلق. تصلك المعلومة فوراً: أجب بسرعة لتزيد فرصك في الاختيار.',
      body: phone(screen(`
        <div style="position:absolute;inset:0;background:radial-gradient(120% 90% at 30% 10%,#1A1A1A,#0c0f14)"></div>
        <div style="position:relative;color:#fff;text-align:center;margin-top:90px">
          <div style="font-size:58px;font-weight:700;letter-spacing:1px;font-family:Poppins">10:42</div><div style="font-size:12.5px;opacity:.85">الاثنين 21 ديسمبر</div></div>
        <div class="notif" data-slide="0.7" style="top:200px">
          <div class="row" style="gap:8px"><div style="width:22px;height:22px;border-radius:6px;background:${RED};color:#fff;font-weight:800;font-size:11px;display:flex;align-items:center;justify-content:center;font-family:Poppins">B</div>
            <span class="tiny b">BRICOOL · الآن</span><span class="grow"></span><span style="font-size:14px">🔔</span></div>
          <div class="b" style="font-size:13.5px;margin-top:6px">طلب جديد بالقرب منك</div>
          <div class="small">سباكة على بعد 2,5 كم: «تسرّب ماء تحت المغسلة».</div></div>
        <div data-in="5.2" style="position:absolute;bottom:60px;left:0;right:0;text-align:center;color:#fff;font-size:11.5px;opacity:.8">رنّة BRICOOL · حتى والتطبيق مغلق</div>
      `, { cls: 'dark' })),
    },

    // 8 ── le fil des travaux
    {
      tempo: 0.93,
      step: step(8),
      title: 'اطّلع على الطلب',
      say: 'في تبويب «الأشغال»، ترى الطلبات القريبة منك: الحرفة، والمسافة، ودرجة الاستعجال، والوصف، وصور الزبون. اضغط على «عرض الطلب» لترى التفاصيل.',
      body: phone(screen(`${statusBar()}
        <div style="background:linear-gradient(135deg,${NAVY},#1A1A1A);color:#fff;padding:12px 16px 14px;margin-top:-1px">
          <div class="row between"><span class="b" style="font-size:14.5px">أشغال بالقرب منك</span><span class="tag" style="background:#E3F4EC;color:#0E7A55">● متاح</span></div>
          <div style="font-size:10.5px;opacity:.9;margin-top:4px">🪙 50 نقطة مجانية متبقية</div></div>
        <div class="body">
          ${requestCard(`<div style="margin-top:8px">${button('عرض الطلب', { 'data-tap': '9.6' })}</div>`, 0.6)}
          <div class="card" data-in="2.2" style="opacity:.9"><div class="row between"><span class="tag">🔥 تدفئة وسخانات</span><span class="tiny b">📍 على بعد 4,1 كم</span></div>
            <div class="b" style="font-size:13px;margin-top:4px">سخان لا يشتعل</div><span class="tiny">هذا الأسبوع · حسين داي</span></div>
        </div>${bottomNav(NAV_PRO_AR, 0)}`)),
    },

    // 9 ── envoyer un devis (sans IA, comme en français)
    {
      tempo: 0.8,
      step: step(9),
      title: 'أرسل عرض سعرك',
      say: 'اقترح سعرك، وأجل تدخلك، ورسالة قصيرة للزبون. سعر واضح ورسالة لطيفة يصنعان الفرق. يبقى عرضك صالحاً اثنتين وسبعين ساعة.',
      body: phone(screen(`${statusBar()}${appBar('إرسال عرض سعر')}
        <div class="body" style="gap:8px">
          <div class="card" style="padding:9px 12px;background:#F2F2F2"><span class="b" style="font-size:12.5px">تسرّب ماء تحت المغسلة</span><div class="tiny">ميزانية الزبون: <span dir="ltr">2 500 – 4 500</span> دج · على بعد 2,5 كم</div></div>
          ${field('المبلغ (دج)', typed('3500', 2.4, 0.8), ltr)}
          <div class="row" style="gap:8px">${field('أجل التدخل (أيام)', typed('1', 3.4, 0.3))}${field('المدة المقدرة', typed('ساعتان', 3.9, 0.8))}</div>
          ${field('رسالة للزبون', typed('السلام عليكم، أمرّ غداً صباحاً مع قطع الغيار. التصليح يستغرق ساعتين.', 5.0, 3.0))}
          ${button('إرسال عرض سعر', { 'data-tap': '8.6' })}
        </div>
        <div class="toast" data-in="9.1">✓ تم إرسال العرض للزبون.</div>`)),
    },

    // 10 ── devis accepté et discussion
    {
      step: step(10),
      title: 'الزبون يقبل: تتحدثان',
      say: 'عندما يقبل الزبون عرضك، يصلك إشعار، وتُشارك معك معلومات اتصاله. تحدّث معه داخل التطبيق لتنظيم التدخل.',
      body: phone(screen(`${statusBar()}${appBar('سارة ك.')}
        <div class="body" style="justify-content:flex-end;gap:8px">
          <div class="sys" data-in="2.0">✓ تم قبول العرض · تمت مشاركة معلومات الاتصال</div>
          <div class="bubble me" data-in="3.4">السلام عليكم سارة، هل أمرّ غداً على الساعة العاشرة؟</div>
          <div class="bubble them" data-in="5.0">نعم ممتاز! في الطابق الثالث، شكراً.</div>
          <div class="bubble me" data-in="6.6">حسناً، إلى الغد. 👍</div>
          <div class="field row" style="padding:8px 12px"><span class="small grow">رسالتك…</span><span style="color:${NAVY};display:inline-block;transform:scaleX(-1)">➤</span></div>
        </div>
        <div class="notif" data-slide="0.4" data-out="3.0">
          <div class="row" style="gap:8px"><span class="tiny b">BRICOOL · الآن</span><span class="grow"></span><span>🎉</span></div>
          <div class="b" style="font-size:13px;margin-top:4px">تم قبول عرضك!</div>
          <div class="small">قبلت سارة ك. عرضك بمبلغ 3 500 دج.</div></div>`)),
    },

    // 11 ── jour J : arrivée par GPS
    {
      tempo: 0.9,
      step: step(11),
      title: 'يوم الموعد: اضغط على «لقد وصلت»',
      say: 'اقترح موعداً، فيؤكّده الزبون. في اليوم المحدد، عندما تكون أمام منزله، اضغط على «لقد وصلت». يُقرأ موقعك مرة واحدة فقط لتأكيد حضورك، ويصل إشعار إلى الزبون. لا يجيب؟ اضغط على «الزبون غائب». انتبه: كثرة غياباتك تؤدي إلى تعليق حسابك.',
      body: phone(screen(`${statusBar()}${appBar('المهمة')}
        <div class="body">
          <div class="card"><div class="b" style="font-size:13px">تسرّب ماء تحت المغسلة</div>
            <div class="row" style="gap:8px;margin-top:6px">${avatar('س', '#B23C0A', 30)}<span class="small">سارة ك. · <b style="color:${NAVY}">3 500 دج</b></span></div></div>
          <div class="card"><div class="tiny">الموعد</div><div class="b" style="font-size:13px">📅 غداً · 10:00</div>
            <div class="tiny" data-in="2.0" style="color:#0E7A55;font-weight:600">✓ الموعد مؤكد من الطرفين</div>
            <div class="tiny" data-in="8.4" style="color:#0E7A55;font-weight:700">📍 وصل الحرفي إلى المكان: 09:58</div></div>
          ${button('📍 لقد وصلت', { 'data-tap': '7.4' })}
          <div class="tiny">عند وصولك أمام منزل الزبون، اضغط على «لقد وصلت»: يُقرأ موقعك مرة واحدة فقط لتأكيد حضورك.</div>
          <div data-in="14.2">${button('الزبون غائب', {}, 'ghost')}</div>
        </div>
        <div class="toast" data-in="8.4" data-out="13.6">✓ تم تأكيد وصولك. تم إعلام الزبون.</div>`)),
    },

    // 12 ── fin du travail, paiement et empreinte
    {
      tempo: 0.82,
      step: step(12),
      title: 'أنهِ العمل، ثم أكّد استلام المبلغ',
      say: 'بعد انتهاء العمل، اضغط على «إنهاء التدخل». يؤكد الزبون ويدفع لك نقداً. اضغط حينها على «تأكيد استلام المبلغ»، ثم ضع إصبعك. بصمتك تحمي مدفوعاتك: تبقى في هاتفك، ولا يستلمها بريكول أبداً.',
      body: phone(screen(`${statusBar()}${appBar('المهمة')}
        <div class="body">
          <div class="card"><div class="b" style="font-size:13px">تسرّب ماء تحت المغسلة</div>
            <div class="row" style="gap:8px;margin-top:6px">${avatar('س', '#B23C0A', 30)}<span class="small">سارة ك. · <b style="color:${NAVY}">3 500 دج</b></span></div></div>
          <div class="card">
            ${[['مؤكدة', 0.4], ['قيد التنفيذ', 0.8], ['منتهية', 3.6], ['مدفوعة', 13.4]].map(([l, t]) => `
              <div class="row" style="gap:8px;padding:3px 0"><span style="position:relative;width:18px;height:18px;border-radius:50%;border:2px solid #CFCFCF"><span data-pop="${t}" style="position:absolute;inset:-2px;border-radius:50%;background:#0E7A55;color:#fff;font-size:11px;display:flex;align-items:center;justify-content:center">✓</span></span><span class="b" style="font-size:12px">${l}</span></div>`).join('')}</div>
          <div class="tiny" data-in="5.0" style="color:#0E7A55;font-weight:700">✓ تم إنجاز العمل، بتأكيد من الزبون.</div>
          <div style="position:relative;height:44px">
            <div data-out="3.8" style="position:absolute;inset:0">${button('✓ إنهاء التدخل', { 'data-tap': '3.0' })}</div>
            <div data-in="6.6" data-out="13.0" style="position:absolute;inset:0">${button('💵 تأكيد استلام المبلغ', { 'data-tap': '9.6', style: 'font-size:11px;white-space:nowrap' })}</div></div>
        </div>
        ${fingerSheet('أكّد الدفع ببصمتك', 'تم التعرّف', 10.1, 11.6)}`)),
    },

    // 13 ── avis et réalisations
    {
      step: step(13),
      title: 'الآراء والأعمال: واجهتك',
      say: 'بعد كل مهمة، يترك لك الزبون رأيه. أضف أيضاً صور أجمل أعمالك، قبل وبعد. كلما زادت آراؤك الجيدة وأعمالك الجميلة، زاد اختيار الزبائن لك.',
      body: phone(screen(`${statusBar()}${appBar('أعمالي')}
        <div class="body" style="gap:9px">
          <div class="tiny">اعرض أجمل أعمالك (قبل / بعد): يراها الزبائن في ملفك.</div>
          <div class="grid" style="gap:6px">
            ${[['🛁', '#cfd8dc,#90a4ae'], ['🚿', '#d7ccc8,#8d6e63'], ['🚰', '#c5cae9,#7986cb'], ['🔥', '#ffe0b2,#fb8c00']]
              .map(([e, g], k) => `<div class="photo" data-pop="${(0.6 + k * 0.5).toFixed(1)}" style="height:66px;background:linear-gradient(135deg,${g})">${e}</div>`).join('')}
            <div class="photo" data-tap="2.4" style="height:66px;background:#fff;border:1.5px dashed ${NAVY};color:${NAVY};font-size:11.5px;font-weight:700">＋ إضافة</div></div>
          <div class="b" style="font-size:13px">آراء الزبائن</div>
          <div class="card" data-in="5.2"><div class="row between"><span class="b" style="font-size:11.5px">سارة ك.</span>${stars(5, 10)}</div>
            <div class="small">عمل نظيف وسريع، وشرح لي كل شيء. أنصح به!</div>
            <div data-in="7.6" style="margin-top:6px;border-right:3px solid ${NAVY};padding-right:8px"><div class="tiny b">ردّ الحرفي</div><div class="tiny">شكراً سارة، في الخدمة دائماً!</div></div></div>
        </div>`)),
    },

    // 14 ── points
    {
      tempo: 0.94,
      step: step(14),
      title: 'كم يكلّف؟ فقط عندما تكسب زبوناً',
      say: 'كم يكلّف ذلك؟ عند التسجيل، يهديك بريكول خمسين نقطة: أول زبونين مجانيان. بعد ذلك، كل زبون يقبل عرضك يكلّف خمساً وعشرين نقطة، أي مئتين وخمسين ديناراً. إذا ألغى الزبون أو كان غائباً، تُعاد إليك نقاطك، إلا في حالة التحايل. ادفع عبر بريدي موب: أرسل لقطة الشاشة، ثم أكّد ببصمتك. احرص على الدفع قبل بلوغ ألفي دينار مستحقة: بعدها يُجمَّد الحساب حتى الدفع.',
      body: phone(screen(`${statusBar()}${appBar('نقاطي')}
        <div class="body" style="gap:8px">
          <div class="row" style="gap:8px;align-items:stretch">
            <div class="card grow" style="text-align:center"><div class="tiny">النقاط المجانية المتبقية</div><div class="big" style="color:#0E7A55"><span data-count="3.0,1.2,50,25">50</span></div></div>
            <div class="card grow" style="text-align:center"><div class="tiny">النقاط المستحقة</div><div class="big" style="color:${NAVY}">0</div></div></div>
          <div class="card" data-in="1.0" style="background:#F2F2F2"><div class="tiny" style="line-height:1.45;color:#0A0A0A">كل زبون يقبل عرضك = <b>25 نقطة (250 دج)</b>. تُستعمل نقاطك المجانية أولاً. عند بلوغ <b><span dir="ltr">2 000</span> دج</b> مستحقة يُجمَّد الحساب حتى الدفع.</div></div>
          <div class="b" style="font-size:12px;border-top:2px solid #0A0A0A;padding-top:6px">السجل</div>
          <div class="card row between" data-in="0.4" style="padding:9px"><span class="tiny b">🎁 نقاط مجانية عند التسجيل</span><span class="tiny b" style="color:#0E7A55"><span dir="ltr">+50</span></span></div>
          <div class="card row between" data-in="3.0" style="padding:9px"><span class="tiny b"><span dir="ltr">−25</span> نقطة · تسرّب ماء تحت المغسلة</span><span class="tiny">مجاني</span></div>
          <div class="card row between" data-in="14.4" style="padding:9px"><span class="tiny b">↩ الزبون غائب: أُعيدت النقاط</span><span class="tiny b" style="color:#0E7A55"><span dir="ltr">+25</span></span></div>
          <div class="grow"></div>
          <div data-in="18.6">${button('إرسال إثبات الدفع', { 'data-tap': '21.4' })}</div>
        </div>
        ${fingerSheet('أكّد الدفع ببصمتك', 'تم التعرّف', 22.0, 23.6)}`)),
    },

    // 15 ── conclusion
    {
      title: 'نصائحنا للنجاح',
      say: 'نصائحنا للنجاح: أجب بسرعة، واعرض أعمالك، وكن دقيقاً في مواعيدك، واعتنِ بكل زبون. حمّل بريكول، واختر «أنا مهني»، واستقبل زبائنك الأوائل من اليوم!',
      pause: 1.8,
      body: `
        <div class="col" style="align-items:center;gap:22px">
          <div class="list">
            ${[['⚡', 'أجب بسرعة', 'الزبائن ينتظرون ردّاً سريعاً'], ['📸', 'اعرض أعمالك', 'صور قبل / بعد'],
              ['⏰', 'كن دقيقاً في مواعيدك', 'احترم الموعد المؤكد'], ['⭐', 'اعتنِ بكل زبون', 'الآراء الجيدة تجلب الزبائن']]
              .map(([i, t, s], k) => `<div class="li" data-in="${0.4 + k * 1.0}"><span class="ico">${i}</span><div>${t}<small>${s}</small></div></div>`).join('')}
          </div>
          <div class="pill" data-pop="6.0" style="font-size:19px;padding:13px 24px;background:${RED};color:#fff">📲 حمّل BRICOOL</div>
          <div style="color:#fff;font-weight:700;font-size:16px" data-in="6.8">اختر «أنا مهني»</div>
        </div>`,
    },
  ],
};
