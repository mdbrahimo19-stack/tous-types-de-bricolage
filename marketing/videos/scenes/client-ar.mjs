// Vidéo explicative pour le CLIENT, en ARABE standard simple (écrans = textes arabes de l'app).
// Voix de brouillon « Microsoft Naayf » ; version finale avec une vraie voix (import-voice.mjs).
// Les personnes et numéros montrés sont fictifs.
import {
  appBar, avatar, bottomNav, button, field, fingerprint, fingerSheet, NAV_CLIENT_AR, phone, screen, stars, statusBar, typed, verified, verifiedDot,
} from '../lib/ui.mjs';

const N = 12;
const step = (n) => `المرحلة ${n}/${N}`;
const ltr = { dir: 'ltr', style: 'text-align:right' }; // numéros de téléphone et codes

const services = [
  ['🔧', 'سباكة'], ['💡', 'كهرباء'], ['🎨', 'دهن'], ['❄️', 'تكييف'], ['🧱', 'بناء'],
  ['🪚', 'نجارة'], ['🧹', 'تنظيف'], ['🚚', 'نقل الأثاث'], ['🎂', 'حلويات'], ['🧵', 'خياطة'],
];

const quote = (ini, color, name, rating, reviews, missions, price, delay, msg, at, extra = '') => `
  <div class="card" data-in="${at}">
    <div class="row" style="align-items:flex-start;gap:8px">${avatar(ini, color, 38)}
      <div class="col grow" style="min-width:0;gap:1px"><div class="row" style="gap:5px"><span class="b nowrap" style="font-size:12.5px">${name}</span>${verifiedDot()}</div>
        <div class="tiny nowrap">${stars(rating, 9)} ${rating === 5 ? '5,0' : '4,6'} (${reviews} تقييم)</div>
        <div class="tiny nowrap">${missions} مهمة منجزة</div></div>
      <div class="price nowrap" style="flex:none;font-size:15px">${price}</div></div>
    <div class="small" style="margin-top:6px">⏱ التدخل خلال ${delay} · «${msg}»</div>
    ${extra}
  </div>`;

export default {
  output: 'BRICOOL-client-arabe.mp4',
  voice: 'Microsoft Naayf',
  rate: 0,
  theme: { brand: '#E4002B', brand2: '#E4002B', app: '#E4002B', app2: '#E4002B', logoAccent: '#FFFFFF', rtl: true },
  scenes: [
    // 0 ── intro
    {
      title: 'اعثر على المهني المناسب بالقرب منك',
      say: 'مرحباً بكم في بريكول! تسرّب ماء، أو عطل كهربائي، أو جدار تريد دهنه؟ يربطك بريكول بحرفيين موثّقين بالقرب منك. إليك كيف يعمل، خطوة بخطوة.',
      body: `
        <div class="col" style="align-items:center;gap:26px">
          <div class="mega" data-pop="0.2">BRI<span>COOL</span></div>
          <div style="display:flex;flex-wrap:wrap;gap:10px;justify-content:center;width:460px">
            ${services.map(([i, l], k) => `<div class="pill" data-pop="${(1 + k * 0.35).toFixed(2)}">${i} ${l}</div>`).join('')}
          </div>
          <div class="pill" data-in="5.2" style="background:#0A0A0A;color:#fff">✓ حرفيون موثّقون · مجاني للزبائن</div>
        </div>`,
    },

    // 1 ── langue et espace
    {
      tempo: 1.27,
      step: step(1),
      title: 'ثبّت التطبيق واختر «زبون»',
      say: 'حمّل تطبيق بريكول ثم افتحه. اختر لغتك: العربية، أو الفرنسية، أو الإنجليزية. ثم اضغط على «أبحث عن مهني».',
      body: phone(screen(`${statusBar()}
        <div class="body" style="justify-content:center;gap:14px;padding:18px">
          <div style="text-align:center;font-weight:800;font-size:26px;color:#E4002B;font-family:Poppins">BRICOOL</div>
          <div class="row" style="justify-content:center;gap:6px"><span class="tag" style="border:1px solid #0A0A0A;font-size:11px;padding:4px 9px">Français</span><span class="tag" data-tap="4.4" style="background:#0A0A0A;color:#fff;font-size:11px;padding:4px 9px">العربية</span><span class="tag" style="border:1px solid #0A0A0A;font-size:11px;padding:4px 9px">English</span></div>
          <div style="text-align:center;font-weight:600;font-size:15px">مرحباً! ماذا تريد أن تفعل؟</div>
          <div class="hero" data-tap="8.4" style="padding:16px"><div class="row"><span style="font-size:26px">🏠</span>
            <div class="col"><span class="b" style="font-size:15px">أبحث عن مهني</span><span style="font-size:11px">انشر طلباً واستلم عروض الأسعار</span></div></div></div>
          <div class="hero" style="padding:16px;background:#0A0A0A"><div class="row"><span style="font-size:26px">🧰</span>
            <div class="col"><span class="b" style="font-size:15px">أنا مهني (حرفي، مقدّم خدمة)</span><span style="font-size:11px">استلم الطلبات القريبة مني</span></div></div></div>
          <div class="tiny" style="text-align:center">يمكنك التغيير في أي وقت من الملف.</div>
        </div>`)),
    },

    // 2 ── compte
    {
      tempo: 1.16,
      step: step(2),
      title: 'أنشئ حسابك في دقيقة',
      say: 'أدخل رقم هاتفك، ثم اضغط على «متابعة». يصلك رمز في رسالة قصيرة: اكتبه، ثم اكتب اسمك، واختر بلديتك. وافق على سياسة الخصوصية وعلى شروط الاستخدام، ثم أكّد. لا حاجة لكلمة سر! ولا تعطِ هذا الرمز لأي أحد.',
      body: phone(
        screen(`${statusBar(true)}
          <div style="height:200px;background:#E4002B;color:#fff;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:6px;margin-top:-34px;padding-top:34px">
            <div style="font-weight:800;font-size:30px;letter-spacing:-1px">BRICOOL</div><div style="font-size:11px">🔧 💡 🎨 ❄️ 🧱 🪚</div></div>
          <div class="body">
            <div class="h">اعثر على المهني المناسب بالقرب منك</div>
            ${field('رقم الهاتف', typed('0661 23 45 67', 1.0, 2.2), ltr)}
            ${button('متابعة', { 'data-tap': '3.8' })}
          </div>`) +
        screen(`${statusBar()}${appBar('رمز التحقق')}
          <div class="body" style="gap:8px">
            <div class="small">تم إرسال الرمز عبر SMS إلى <span dir="ltr">0661 23 45 67</span></div>
            ${field('رمز من 6 أرقام', typed('482913', 5.6, 1.4), ltr)}
            ${field('الاسم الكامل', typed('أمين بن علي', 7.6, 1.4))}
            ${field('بلديتك', typed('القبة، الجزائر', 9.4, 1.2))}
            <div class="row" style="align-items:flex-start;gap:8px"><span class="check"><span data-pop="12.0" style="background:#E4002B;width:16px;height:16px;display:flex;align-items:center;justify-content:center;flex:none">✓</span></span>
              <span class="tiny" data-tap="11.8">قرأت وأوافق على سياسة الخصوصية وعلى معالجة معطياتي الشخصية (القانون 18-07).</span></div>
            <div class="row" style="align-items:flex-start;gap:8px"><span class="check"><span data-pop="13.8" style="background:#E4002B;width:16px;height:16px;display:flex;align-items:center;justify-content:center;flex:none">✓</span></span>
              <span class="tiny" data-tap="13.6">قرأت وأوافق على شروط الاستخدام الخاصة بالزبائن.</span></div>
            ${button('تأكيد', { 'data-tap': '15.6' })}
            <div class="card" data-in="18.0" style="background:#F2F2F2;padding:9px"><span class="small b" style="color:#0A0A0A">🔒 لا تعطِ هذا الرمز لأي أحد، حتى لـ BRICOOL.</span></div>
          </div>`, { 'data-in': '4.6' }),
      ),
    },

    // 3 ── accueil
    {
      tempo: 1.38,
      step: step(3),
      title: 'اختر خدمة',
      say: 'في الصفحة الرئيسية، اختر الخدمة التي تحتاجها: سباكة، أو كهرباء، أو دهن، أو تكييف، وأكثر من أربعين خدمة أخرى. اضغط على «عرض الكل» لترى القائمة الكاملة. هنا، نضغط على «سباكة».',
      body: phone(screen(`${statusBar()}
        <div class="body" style="gap:7px;padding:8px 14px">
          <div><div class="tiny b" style="">مرحباً أمين</div>
            <div style="font-size:19px;font-weight:800;line-height:1.15;letter-spacing:-.6px">ماذا تحتاج؟</div></div>
          <div class="field" style="padding:6px 12px"><span class="small">🔍 تسرّب ماء، مقبس، دهن…</span></div>
          <div class="hero" data-in="0.5" style="padding:9px 11px"><div class="b" style="font-size:12.5px;line-height:1.3">صف مشكلتك ونحن نتكفّل بالباقي</div>
            <div style="font-size:9px;margin:2px 0 6px">يُرسل طلبك تلقائياً إلى أقرب الحرفيين الموثّقين من منزلك.</div>
            <div class="btn" style="background:#fff;color:#0A0A0A;padding:5px;font-size:11.5px">＋ انشر طلباً</div></div>
          <div class="row between" style="border-top:2px solid #0A0A0A;padding-top:6px"><span class="b" style="font-size:12px">الخدمات</span><span class="small b" data-tap="9.6" style="color:#E4002B">عرض الكل</span></div>
          <div class="grid">${services.slice(0, 6).map(([i, l], k) => `<div class="tile" style="padding:6px 4px" ${k === 0 ? 'data-tap="13.0"' : `data-pop="${(1.2 + k * 0.6).toFixed(2)}"`}><span class="ico">${i}</span>${l}</div>`).join('')}</div>
          <div class="row" style="gap:5px;align-items:stretch">${[['حرفيون موثّقون', 'هوية مُتحقَّق منها'], ['آراء حقيقية', 'بعد المهمة فقط'], ['ادفع في النهاية', 'نقداً بعد انتهاء العمل']]
            .map(([t, s]) => `<div class="card" style="padding:5px;flex:1;line-height:1.3"><div class="b" style="font-size:9.5px">${t}</div><div style="font-size:8.5px;color:#555">${s}</div></div>`).join('')}</div>
        </div>${bottomNav(NAV_CLIENT_AR, 0)}`)),
    },

    // 4 ── décrire (sans IA, comme en français)
    {
      tempo: 1.4,
      step: step(4),
      title: 'صف حاجتك بكلماتك',
      say: 'صف مشكلتك بكلماتك: بالعربية، أو بالفرنسية، أو حتى بالدارجة. اكتب عنواناً قصيراً، واشرح ما يحدث، ثم حدّد إن كان الأمر مستعجلاً. كلما كان الوصف دقيقاً، كانت العروض عادلة.',
      body: phone(screen(`${statusBar()}${appBar('طلب جديد')}
        <div class="body">
          <div class="card row"><span style="font-size:22px">🔧</span><div class="col grow" style="gap:0"><span class="b" style="font-size:13px">سباكة</span><span class="tiny">الصنف</span></div><span class="small">✎</span></div>
          ${field('العنوان', typed("تسرّب ماء تحت المغسلة", 1.2, 2.2))}
          <div class="field" style="min-height:92px"><div class="flabel">الوصف</div><div class="fvalue" style="font-weight:500;font-size:12px">${typed('عندي تسرّب ماء تحت مغسلة المطبخ، والماء يسيل كثيراً.', 4.4, 3.8)}</div></div>
          <div class="b" style="font-size:12px;border-top:2px solid #0A0A0A;padding-top:6px">الاستعجال</div>
          <div class="row" style="gap:6px;flex-wrap:wrap">
            <span data-tap="9.6" style="position:relative"><span class="tag" style="border:1px solid #0A0A0A;font-size:11px;padding:5px 9px">⚡ اليوم</span>
              <span class="tag hot" data-in="9.8" style="position:absolute;right:0;top:0;white-space:nowrap;border:1px solid #E4002B;font-size:11px;padding:5px 9px">⚡ اليوم</span></span>
            <span class="tag" style="border:1px solid #0A0A0A;font-size:11px;padding:5px 9px">هذا الأسبوع</span></div>
        </div>`)),
    },

    // 5 ── photos, position, publier
    {
      tempo: 1.17,
      step: step(5),
      title: 'أضف صوراً وانشر',
      say: 'أضف حتى أربع صور: هكذا يسهل على الحرفي أن يعطيك سعراً عادلاً. التطبيق يحدّد موقعك، ويمكنك أن تحدّد ميزانيتك. ثم اضغط على «نشر الطلب». هذا مجاني.',
      body: phone(screen(`${statusBar()}${appBar('طلب جديد')}
        <div class="body">
          <div class="b" style="font-size:12px">الصور (2/4)</div>
          <div class="row" style="gap:8px">
            <div class="photo" data-pop="1.0" style="width:64px;height:64px">🚰</div>
            <div class="photo" data-pop="1.7" style="width:64px;height:64px;background:#D2DCE3">💧</div>
            <div class="photo" data-tap="0.6" style="width:64px;height:64px;background:#fff;border:1.5px dashed #0A0A0A;color:#0A0A0A;font-size:11px;font-weight:700">＋ إضافة</div></div>
          <div class="card" data-in="5.6"><div class="row"><span style="font-size:20px">📍</span><div class="col">
            <span class="b" style="font-size:12px">موقعك</span><span class="tiny" style="color:#0E7A55;font-weight:600">تم تحديد الموقع (الدقة ± 12 م)</span></div></div></div>
          <div class="row" style="gap:8px"><div class="grow">${field('أدنى ميزانية (دج)', typed('2 500', 7.8, 0.7))}</div><div class="grow">${field('أقصى ميزانية (دج)', typed('4 500', 8.7, 0.7))}</div></div>
          <div class="grow"></div>
          ${button('نشر الطلب', { 'data-tap': '11.6' })}
        </div>
        <div class="toast" data-in="12.2">✓ تم نشر الطلب! أُرسل إلى أقرب الحرفيين منك.</div>`)),
    },

    // 6 ── envoi aux plus proches
    {
      step: step(6),
      title: 'يُرسل طلبك إلى أقرب 5 مهنيين',
      say: 'يُرسل طلبك تلقائياً إلى أقرب خمسة حرفيين موثّقين من منزلك. لا داعي للبحث، ولا للاتصال عشوائياً. وإذا لم يردّ أحد، يُرسل الطلب إلى الحرفيين التالين.',
      body: `
        <div style="position:relative;width:440px;height:440px" dir="ltr">
          ${[420, 300, 180].map((d, k) => `<div data-pop="${0.2 + k * 0.3}" style="position:absolute;left:${220 - d / 2}px;top:${220 - d / 2}px;width:${d}px;height:${d}px;border-radius:50%;border:2px dashed rgba(255,255,255,.45)"></div>`).join('')}
          <div data-pop="0.4" style="position:absolute;left:180px;top:180px;width:80px;height:80px;border-radius:50%;background:#fff;display:flex;flex-direction:column;align-items:center;justify-content:center;font-size:30px;box-shadow:0 8px 24px rgba(0,0,0,.25)">🏠<span style="font-size:12px;font-weight:700;color:#E4002B">أنت</span></div>
          ${[
            ['ك', '#1B6FA8', 70, 60, '1,2 كم', 1.6], ['ي', '#7B3FA0', 320, 40, '1,8 كم', 2.2], ['س', '#0E7A55', 360, 240, '2,4 كم', 2.8],
            ['ن', '#B23C0A', 250, 360, '3,1 كم', 3.4], ['ر', '#3F51B5', 30, 280, '3,9 كم', 4.0],
          ].map(([ini, c, x, y, km, t]) => `
            <div data-pop="${t}" style="position:absolute;left:${x}px;top:${y}px;display:flex;flex-direction:column;align-items:center;gap:4px">
              ${avatar(ini, c, 52)}<span class="pill" style="padding:3px 9px;font-size:11.5px" dir="rtl">✓ ${km}</span></div>`).join('')}
        </div>`,
    },

    // 7 ── comparer les devis
    {
      step: step(7),
      title: 'استلم العروض وقارن بينها',
      say: 'تصلك العروض بسرعة. لكل حرفي، ترى سعره، وأجل تدخله، وتقييمه، وعدد المهام التي أنجزها. قارن بهدوء: القرار لك.',
      body: phone(screen(`${statusBar()}${appBar('تسرّب ماء تحت المغسلة')}
        <div class="body">
          <div class="row between"><span class="b" style="font-size:13.5px">العروض المستلمة (3)</span><span class="tag">عروض مستلمة</span></div>
          ${quote('ك', '#1B6FA8', 'كريم ب.', 5, 32, 120, '3 500 دج', 'يوم', 'أمرّ غداً صباحاً', 0.8,
            `<div class="row" style="gap:6px;margin-top:8px"><div class="btn ghost nowrap" style="flex:1.2;padding:6px 4px;font-size:10.5px">عرض الملف</div><div class="btn ghost" style="flex:1;padding:6px;font-size:10.5px">محادثة</div><div class="btn primary" style="flex:1;padding:6px;font-size:10.5px">قبول</div></div>`)}
          ${quote('ي', '#7B3FA0', 'ياسين م.', 4, 18, 45, '4 000 دج', 'يومين', 'قطع الغيار مشمولة', 2.6)}
          ${quote('س', '#0E7A55', 'سمير ت.', 4, 9, 21, '3 200 دج', '3 أيام', 'متاح يوم الخميس', 4.4)}
        </div>`)),
    },

    // 8 ── profil du professionnel
    {
      tempo: 1.22,
      step: step(8),
      title: 'تعرّف على المهني',
      say: 'اضغط على «عرض الملف» لتعرف كل شيء: هويته الموثّقة من فريق بريكول، وسنوات خبرته، وصور أعماله، وآراء الزبائن الحقيقيين. أعجبك؟ اضغط على القلب لتحتفظ به في المفضلين.',
      body: phone(screen(`${statusBar()}${appBar('ملف الحرفي')}
        <div data-tap="13.4" style="position:absolute;left:16px;top:43px;font-size:20px;line-height:26px;width:24px;height:26px">♡<span data-pop="13.6" style="position:absolute;inset:0;color:#E4002B">♥</span></div>
        <div class="body"><div class="scroller" data-scroll="6.5,2.5,190">
          <div class="col" style="align-items:center;gap:6px">${avatar('ك', '#1B6FA8', 70)}
            <div class="h">كريم بوزيد</div><div class="small">سبّاك · الجزائر · عضو منذ 2025</div>
            <div class="row" style="gap:6px"><span data-pop="1.2">${verified('موثّق من BRICOOL')}</span><span class="tag" data-pop="1.6">مهني مصرّح</span></div></div>
          <div class="row" style="justify-content:space-around" data-in="2.4">
            ${[['4,9', 'التقييم'], ['32', 'الآراء'], ['120', 'المهام'], ['12', 'سنوات الخبرة']].map(([v, l]) => `<div class="col" style="align-items:center;gap:0"><span class="b" style="font-size:15px;color:#E4002B">${v}</span><span class="tiny">${l}</span></div>`).join('')}</div>
          <div class="b" style="font-size:13px">الأعمال المنجزة (6)</div>
          <div class="row" style="gap:6px" data-in="3.6">
            <div class="photo" style="flex:1;height:70px">🛁</div><div class="photo" style="flex:1;height:70px;background:linear-gradient(135deg,#d7ccc8,#8d6e63)">🚿</div><div class="photo" style="flex:1;height:70px;background:linear-gradient(135deg,#c5cae9,#7986cb)">🚰</div></div>
          <div class="b" style="font-size:13px">آراء الزبائن (32)</div>
          <div class="card" data-in="5"><div class="row between"><span class="b" style="font-size:11.5px">سارة ك.</span>${stars(5, 10)}</div>
            <div class="small">عمل نظيف وسريع، وشرح لي كل شيء. أنصح به!</div></div>
          <div class="card"><div class="row between"><span class="b" style="font-size:11.5px">مراد أ.</span>${stars(5, 10)}</div>
            <div class="small">دقيق في الموعد واحترم السعر.</div></div>
          ${button('قبول هذا العرض')}
        </div></div>`)),
    },

    // 9 ── accepter et discuter
    {
      step: step(9),
      title: 'اقبل العرض وتحدّث معه',
      say: 'عندما يناسبك عرض، اضغط على «قبول». تُرفض العروض الأخرى تلقائياً. تحدّث مع الحرفي داخل التطبيق: أرقامكم تبقى مخفية إلى أن تقبل عرضاً.',
      body: phone(
        screen(`${statusBar()}${appBar('تسرّب ماء تحت المغسلة')}
          <div class="body">${quote('ك', '#1B6FA8', 'كريم ب.', 5, 32, 120, '3 500 دج', 'يوم', 'أمرّ غداً صباحاً', 0,
            `<div style="margin-top:8px">${button('قبول', { 'data-tap': '1.2' })}</div>`)}</div>
          <div class="dialog" data-in="1.6"><div class="card">
            <div class="b" style="font-size:13.5px;margin-bottom:6px">قبول هذا العرض بمبلغ 3 500 دج؟</div>
            <div class="small">سيتم رفض العروض الأخرى ومشاركة معلوماتك مع هذا الحرفي.</div>
            <div class="row" style="justify-content:flex-end;gap:14px;margin-top:12px"><span class="small b">إلغاء</span>
              <span class="b" data-tap="4.0" style="color:#E4002B;font-size:12.5px">تأكيد</span></div></div></div>`) +
        screen(`${statusBar()}${appBar('كريم ب.')}
          <div class="body" style="justify-content:flex-end;gap:8px">
            <div class="sys" data-in="5.2">✓ تم قبول العرض · تمت مشاركة معلومات الاتصال</div>
            <div class="bubble them" data-in="6.2">السلام عليكم أمين، يمكنني المرور غداً على الساعة العاشرة. هل يناسبك؟</div>
            <div class="bubble me" data-in="8.0">ممتاز، إلى الغد! العمارة في الطابق الثالث.</div>
            <div class="bubble them" data-in="9.6">حسناً، سأحضر قطع الغيار. 👍</div>
            <div class="field row" style="padding:8px 12px"><span class="small grow">رسالتك…</span><span style="color:#E4002B;display:inline-block;transform:scaleX(-1)">➤</span></div>
          </div>`, { 'data-in': '4.6' }),
      ),
    },

    // 10 ── jour J : arrivée et travail effectué
    {
      tempo: 1.28,
      step: step(10),
      title: 'يوم الموعد: تعرف متى يصل الحرفي',
      say: 'حدّدا الموعد معاً في صفحة المهمة. في اليوم المحدد، يؤكد الحرفي وصوله أمام منزلك، ويصلك إشعار. عندما ينتهي، اضغط على «تم إنجاز العمل». هناك مشكلة، أو لم يأتِ أحد؟ أخبرنا أيضاً: فريق بريكول يتحقق. بدون رد خلال ثمانٍ وأربعين ساعة، يُعتبر العمل منجزاً.',
      body: phone(screen(`${statusBar()}${appBar('المهمة')}
        <div class="body">
          <div class="card"><div class="b" style="font-size:13px">تسرّب ماء تحت المغسلة</div>
            <div class="row" style="gap:8px;margin-top:6px">${avatar('ك', '#1B6FA8', 30)}<span class="small">كريم ب. · <b style="color:#E4002B">3 500 دج</b></span></div></div>
          <div class="card" data-in="0.8"><div class="tiny">الموعد</div><div class="b" style="font-size:13px">📅 غداً · 10:00</div>
            <div class="tiny" style="color:#0E7A55;font-weight:600">✓ الموعد مؤكد من الطرفين</div>
            <div class="tiny" data-in="6.0" style="color:#0E7A55;font-weight:700">📍 وصل الحرفي إلى المكان: 09:58</div></div>
          <div class="card" data-in="8.6"><div class="b" style="font-size:12.5px">هل تم إنجاز العمل؟</div>
            <div class="tiny" style="margin:3px 0 8px">بدون رد خلال 48 ساعة، سيُعتبر العمل منجزاً.</div>
            <div class="col" style="gap:6px">${button('تم إنجاز العمل', { 'data-tap': '10.4', style: 'padding:8px' })}
              ${button('لم يُنجز العمل', { style: 'padding:8px' }, 'ghost')}
              ${button('الحرفي لم يأتِ', { style: 'padding:8px' }, 'ghost')}</div></div>
          <div class="tiny" data-in="11.0" style="color:#0E7A55;font-weight:700">✓ تم إنجاز العمل، بتأكيد من الزبون.</div>
        </div>`)),
    },

    // 11 ── paiement et empreinte
    {
      tempo: 1.28,
      step: step(11),
      title: 'تدفع في النهاية، ببصمتك',
      say: 'تدفع في النهاية فقط، نقداً، بعد انتهاء العمل. لا دفع مسبق. اضغط على «دفعت نقداً»، ثم ضع إصبعك: لا أحد يستطيع أن يؤكد مكانك. ومن حسابك، يمكنك أيضاً قفل التطبيق ببصمتك.',
      body: phone(
        screen(`${statusBar()}${appBar('المهمة')}
          <div class="body">
            <div class="card"><div class="b" style="font-size:13px">تسرّب ماء تحت المغسلة</div>
              <div class="row" style="gap:8px;margin-top:6px">${avatar('ك', '#1B6FA8', 30)}<span class="small">كريم ب.</span></div></div>
            <div class="card"><div class="tiny">المبلغ</div><div class="price" style="font-size:22px">3 500 دج</div>
              <div class="tiny" style="color:#0E7A55;font-weight:700">✓ تم إنجاز العمل</div></div>
            ${button('💵 دفعت نقداً', { 'data-tap': '6.4' })}
            <div class="tiny" data-in="10.8" style="text-align:center;font-weight:700">تم التصريح بالدفع، في انتظار تأكيد مقدّم الخدمة.</div>
          </div>
          ${fingerSheet('أكّد الدفع ببصمتك', 'تم التعرّف', 7.0, 8.8)}`) +
        screen(`${statusBar()}${appBar('حسابي', { back: false })}
          <div class="body">
            <div class="b" style="font-size:12px;border-top:2px solid #0A0A0A;padding-top:6px">الإعدادات</div>
            <div class="row"><span>🌐</span><span class="b grow" style="font-size:12.5px">اللغة</span><span class="tag" style="border:1px solid #0A0A0A">FR · ع · EN</span></div>
            <div class="card row" data-tap="16.0">${fingerprint(30, '#0A0A0A')}<div class="col grow" style="gap:1px"><span class="b" style="font-size:12.5px">القفل بالبصمة</span><span class="tiny">تبقى البصمة في هاتفك: لا يستلمها BRICOOL أبداً.</span></div>
              <span style="position:relative;width:34px;height:20px;border-radius:12px;background:#CFCFCF;flex:none"><span style="position:absolute;left:2px;top:2px;width:16px;height:16px;border-radius:50%;background:#fff"></span>
                <span data-in="16.3" style="position:absolute;inset:0;border-radius:12px;background:#E4002B"><span style="position:absolute;right:2px;top:2px;width:16px;height:16px;border-radius:50%;background:#fff"></span></span></span></div>
          </div>${bottomNav(NAV_CLIENT_AR, 4)}`, { 'data-in': '14.0' }),
      ),
    },

    // 12 ── avis
    {
      step: step(12),
      title: 'قيّم المهني',
      say: 'وأخيراً، قيّم الحرفي واترك تعليقاً. رأيك يساعد الزبائن الآخرين على حسن الاختيار. لا يمكن ترك رأي إلا للزبائن الذين تعاملوا معه فعلاً.',
      body: phone(screen(`${statusBar()}${appBar('تقييم الحرفي')}
        <div class="body" style="gap:14px">
          <div class="col" style="align-items:center;gap:6px">${avatar('ك', '#1B6FA8', 60)}<div class="h">كريم ب.</div></div>
          <div class="row" style="justify-content:center;gap:6px;font-size:34px" dir="ltr">
            ${[0, 1, 2, 3, 4].map((k) => `<span style="position:relative;color:#DDD">★<span data-pop="${(1.0 + k * 0.35).toFixed(2)}" style="position:absolute;left:0;top:0;color:#F2A516">★</span></span>`).join('')}</div>
          ${field('تعليق', typed('عمل نظيف وسريع، شكراً جزيلاً!', 3.2, 2.6))}
          ${button('إرسال', { 'data-tap': '6.6' })}
        </div>
        <div class="toast" data-in="7.2">✓ شكراً على تقييمك!</div>`)),
    },

    // 13 ── conclusion
    {
      title: 'BRICOOL باختصار',
      say: 'مع بريكول، الأمر بسيط: حرفيون موثّقون، وعروض أسعار مجانية، وآراء حقيقية، والدفع في النهاية. حمّل بريكول اليوم، فهو مجاني للزبائن!',
      pause: 1.8,
      body: `
        <div class="col" style="align-items:center;gap:22px">
          <div class="list">
            ${[['✅', 'حرفيون موثّقون', 'يتحقق منهم فريق BRICOOL'], ['🧾', 'عروض أسعار مجانية', 'قارن الأسعار والآجال والآراء'],
              ['⭐', 'آراء حقيقية', 'بعد مهمة حقيقية فقط'], ['💵', 'ادفع في النهاية', 'نقداً بعد انتهاء العمل']]
              .map(([i, t, s], k) => `<div class="li" data-in="${0.4 + k * 0.9}"><span class="ico">${i}</span><div>${t}<small>${s}</small></div></div>`).join('')}
          </div>
          <div class="pill" data-pop="5.2" style="font-size:19px;padding:13px 24px;background:#0A0A0A;color:#fff">📲 حمّل BRICOOL</div>
          <div style="color:#fff;font-weight:700;font-size:16px" data-in="6">مجاني للزبائن</div>
        </div>`,
    },
  ],
};
