// Vidéo explicative pour le CLIENT, en ARABE standard simple (écrans = textes arabes de l'app).
// Voix de brouillon « Microsoft Naayf » ; version finale avec une vraie voix (import-voice.mjs).
// Les personnes et numéros montrés sont fictifs.
import {
  appBar, avatar, bottomNav, button, field, NAV_CLIENT_AR, phone, screen, stars, statusBar, typed, verified, verifiedDot,
} from '../lib/ui.mjs';

const N = 11;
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
  theme: { brand: '#C2560A', brand2: '#E9843A', deep: '#6E2C04', app: '#C2560A', app2: '#E07A2E', logoAccent: '#FFE1C7', rtl: true },
  scenes: [
    {
      title: 'اعثر على المهني المناسب بالقرب منك',
      say: 'مرحباً بكم في بريكول! تسرّب ماء، أو عطل كهربائي، أو جدار تريد دهنه؟ يربطك بريكول بحرفيين موثّقين بالقرب منك. إليك كيف يعمل، خطوة بخطوة.',
      body: `
        <div class="col" style="align-items:center;gap:26px">
          <div class="mega" data-pop="0.2">BRI<span>COOL</span></div>
          <div style="display:flex;flex-wrap:wrap;gap:10px;justify-content:center;width:460px">
            ${services.map(([i, l], k) => `<div class="pill" data-pop="${(1 + k * 0.35).toFixed(2)}">${i} ${l}</div>`).join('')}
          </div>
          <div class="pill" data-in="5.2" style="background:#1F1A17;color:#fff">✓ حرفيون موثّقون · مجاني للزبائن</div>
        </div>`,
    },
    {
      step: step(1),
      title: 'ثبّت التطبيق واختر «زبون»',
      say: 'حمّل تطبيق بريكول ثم افتحه. عند أول تشغيل، اختر فضاءك: اضغط على «أبحث عن مهني».',
      body: phone(screen(`${statusBar()}
        <div class="body" style="justify-content:center;gap:14px;padding:18px">
          <div style="text-align:center;font-weight:800;font-size:26px;color:#C2560A;font-family:Poppins">BRICOOL</div>
          <div style="text-align:center;font-weight:600;font-size:15px">مرحباً! ماذا تريد أن تفعل؟</div>
          <div class="hero" data-tap="4.6" style="padding:16px"><div class="row"><span style="font-size:26px">🏠</span>
            <div class="col"><span class="b" style="font-size:15px">أبحث عن مهني</span><span style="font-size:11px">انشر طلباً واستلم عروض الأسعار</span></div></div></div>
          <div class="hero" style="padding:16px;background:#1B2A41"><div class="row"><span style="font-size:26px">🧰</span>
            <div class="col"><span class="b" style="font-size:15px">أنا مهني (حرفي، مقدّم خدمة)</span><span style="font-size:11px">استلم الطلبات القريبة مني</span></div></div></div>
          <div class="tiny" style="text-align:center">يمكنك التغيير في أي وقت من الملف.</div>
        </div>`)),
    },
    {
      step: step(2),
      title: 'أنشئ حسابك في دقيقة',
      say: 'أدخل رقم هاتفك، ثم اضغط على «متابعة». يصلك رمز في رسالة قصيرة: اكتبه، ثم اكتب اسمك، وضع علامة للموافقة على سياسة الخصوصية، ثم أكّد. لا حاجة لكلمة سر!',
      body: phone(
        screen(`${statusBar(true)}
          <div style="height:200px;background:linear-gradient(180deg,#E07A2E,#C2560A);color:#fff;display:flex;flex-direction:column;align-items:center;justify-content:center;gap:6px;margin-top:-34px;padding-top:34px">
            <div style="font-weight:800;font-size:28px;font-family:Poppins">BRICOOL</div><div style="font-size:11px;opacity:.9">🔧 💡 🎨 ❄️ 🧱 🪚</div></div>
          <div class="body">
            <div class="h">اعثر على المهني المناسب بالقرب منك</div>
            ${field('رقم الهاتف', typed('0661 23 45 67', 1.0, 2.2), ltr)}
            ${button('متابعة', { 'data-tap': '3.8' })}
          </div>`) +
        screen(`${statusBar()}${appBar('رمز التحقق')}
          <div class="body">
            <div class="small">تم إرسال الرمز عبر SMS إلى <span dir="ltr">0661 23 45 67</span></div>
            ${field('رمز من 6 أرقام', typed('482913', 5.2, 1.4), ltr)}
            <div class="b" style="font-size:12.5px;margin-top:4px">حساب جديد</div>
            ${field('الاسم الكامل', typed('أمين بن علي', 7.0, 1.6))}
            <div class="row" style="align-items:flex-start;gap:8px"><span class="check" style="background:#fff"><span data-pop="9.4" style="background:#C2560A;width:16px;height:16px;border-radius:3px;display:flex;align-items:center;justify-content:center;color:#fff">✓</span></span>
              <span class="tiny" data-tap="9.2">قرأت وأوافق على سياسة الخصوصية وعلى معالجة معطياتي الشخصية (القانون 18-07).</span></div>
            ${button('تأكيد', { 'data-tap': '10.6' })}
          </div>`, { 'data-in': '4.4' }),
      ),
    },
    {
      step: step(3),
      title: 'اختر خدمة',
      say: 'في الصفحة الرئيسية، اختر خدمة: سباكة، أو كهرباء، أو دهن، أو تكييف، وأكثر من أربعين خدمة أخرى. أو اضغط ببساطة على «انشر طلباً» لتصف مشكلتك.',
      body: phone(screen(`${statusBar()}
        <div class="body" style="gap:9px">
          <div class="big">مرحباً أمين 👋</div>
          <div class="b" style="font-size:13.5px;margin-top:-6px">ماذا تحتاج؟</div>
          <div class="field" style="padding:9px 12px"><span class="small">🔍 تسرّب ماء، مقبس، دهن…</span></div>
          <div class="hero" data-in="0.6"><div class="b" style="font-size:13.5px">صف مشكلتك ونحن نتكفّل بالباقي</div>
            <div style="font-size:10px;opacity:.92;margin:3px 0 8px">يُرسل طلبك تلقائياً إلى أقرب الحرفيين الموثّقين من منزلك.</div>
            <div class="btn" data-tap="9.4" style="background:#fff;color:#C2560A;padding:8px">انشر طلباً</div></div>
          <div class="row between"><span class="b" style="font-size:13px">الخدمات</span><span class="small" style="color:#C2560A;font-weight:600">عرض الكل</span></div>
          <div class="grid">${services.slice(0, 6).map(([i, l], k) => `<div class="tile" data-pop="${(1.5 + k * 0.45).toFixed(2)}" style="font-size:11px"><span class="ico">${i}</span>${l}</div>`).join('')}</div>
          <div class="row" style="justify-content:space-around;margin-top:2px">
            <span class="tiny">✓ موثّقون</span><span class="tiny">★ آراء حقيقية</span><span class="tiny">💵 ادفع في النهاية</span></div>
        </div>${bottomNav(NAV_CLIENT_AR, 0)}`)),
    },
    {
      step: step(4),
      title: 'صف حاجتك بكلماتك',
      say: 'صف مشكلتك بكلماتك: بالعربية، أو بالفرنسية، أو حتى بالدارجة. المساعد الذكي يحضّر طلبك: يختار الصنف المناسب، ويكتب عنواناً واضحاً، ويقدّر درجة الاستعجال.',
      body: phone(screen(`${statusBar()}${appBar('طلب جديد')}
        <div class="body">
          <div class="card"><div class="b" style="font-size:13.5px">صف مشكلتك</div>
            <div class="tiny" style="margin:2px 0 8px">بالعربية أو الدارجة أو الفرنسية: الذكاء الاصطناعي يحضّر طلبك.</div>
            <div class="field" style="min-height:74px"><div class="fvalue" style="font-weight:500;font-size:12.5px">${typed('عندي تسرّب ماء تحت مغسلة المطبخ، والماء يسيل كثيراً.', 1.0, 3.6)}</div></div>
            <div style="margin-top:8px">${button('✨ حضّر طلبي', { 'data-tap': '5.4' })}</div></div>
          <div class="small" data-in="5.8" data-out="7.4" style="text-align:center">⏳ الذكاء الاصطناعي يحلل طلبك…</div>
          <div class="card" data-in="7.6" style="border-color:#0E7A55">
            <div class="tiny" style="color:#0E7A55;font-weight:700">✓ طلبك جاهز، راجعه قبل النشر.</div>
            <div class="col" style="margin-top:6px;gap:6px">
              ${field('الصنف', '🔧 سباكة')}${field('العنوان', 'تسرّب ماء تحت المغسلة')}${field('الاستعجال', '⚡ اليوم')}</div></div>
        </div>`)),
    },
    {
      step: step(5),
      title: 'أضف صوراً وانشر',
      say: 'أضف حتى أربع صور: هكذا يسهل على الحرفي أن يعطيك سعراً عادلاً. التطبيق يحدّد موقعك، ويمكنك أيضاً طلب تقدير للسعر. ثم اضغط على «نشر الطلب».',
      body: phone(screen(`${statusBar()}${appBar('طلب جديد')}
        <div class="body">
          <div class="b" style="font-size:12.5px">الصور (2/4)</div>
          <div class="row" style="gap:8px">
            <div class="photo" data-pop="1.0" style="width:64px;height:64px">🚰</div>
            <div class="photo" data-pop="1.7" style="width:64px;height:64px;background:linear-gradient(135deg,#b3c7d6,#6d8ea8)">💧</div>
            <div class="photo" data-tap="0.6" style="width:64px;height:64px;background:#fff;border:1.5px dashed #C2560A;color:#C2560A;font-size:12px;font-weight:700">＋ إضافة</div></div>
          <div class="card" data-in="3.4"><div class="row"><span style="font-size:20px">📍</span><div class="col">
            <span class="b" style="font-size:12.5px">موقعك</span><span class="tiny" style="color:#0E7A55;font-weight:600">تم تحديد الموقع (الدقة ± 12 م)</span></div></div></div>
          ${button('💡 تقدير السعر بالذكاء الاصطناعي', { 'data-in': '5.2' }, 'ghost')}
          <div class="card" data-in="6.6"><div class="tiny">سعر تقريبي</div><div class="price"><span dir="ltr">2 500 – 4 500</span> دج</div>
            <div class="tiny">بناءً على العروض المقبولة في التطبيق</div></div>
          <div class="grow"></div>
          ${button('نشر الطلب', { 'data-tap': '10.0' })}
        </div>
        <div class="toast" data-in="10.6">✓ تم نشر الطلب! أُرسل إلى أقرب الحرفيين منك.</div>`)),
    },
    {
      step: step(6),
      title: 'يُرسل طلبك إلى أقرب 5 مهنيين',
      say: 'يُرسل طلبك تلقائياً إلى أقرب خمسة حرفيين موثّقين من منزلك. لا داعي للبحث، ولا للاتصال عشوائياً. وإذا لم يردّ أحد، يُرسل الطلب إلى الحرفيين التالين.',
      body: `
        <div style="position:relative;width:440px;height:440px" dir="ltr">
          ${[420, 300, 180].map((d, k) => `<div data-pop="${0.2 + k * 0.3}" style="position:absolute;left:${220 - d / 2}px;top:${220 - d / 2}px;width:${d}px;height:${d}px;border-radius:50%;border:2px dashed rgba(255,255,255,.45)"></div>`).join('')}
          <div data-pop="0.4" style="position:absolute;left:180px;top:180px;width:80px;height:80px;border-radius:50%;background:#fff;display:flex;flex-direction:column;align-items:center;justify-content:center;font-size:30px;box-shadow:0 8px 24px rgba(0,0,0,.25)">🏠<span style="font-size:12px;font-weight:700;color:#C2560A">أنت</span></div>
          ${[
            ['ك', '#1B6FA8', 70, 60, '1,2 كم', 1.6], ['ي', '#7B3FA0', 320, 40, '1,8 كم', 2.2], ['س', '#0E7A55', 360, 240, '2,4 كم', 2.8],
            ['ن', '#B23C0A', 250, 360, '3,1 كم', 3.4], ['ر', '#3F51B5', 30, 280, '3,9 كم', 4.0],
          ].map(([ini, c, x, y, km, t]) => `
            <div data-pop="${t}" style="position:absolute;left:${x}px;top:${y}px;display:flex;flex-direction:column;align-items:center;gap:4px">
              ${avatar(ini, c, 52)}<span class="pill" style="padding:3px 9px;font-size:11.5px" dir="rtl">✓ ${km}</span></div>`).join('')}
        </div>`,
    },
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
    {
      step: step(8),
      title: 'تعرّف على المهني',
      say: 'اضغط على «عرض الملف» لتعرف كل شيء: هويته الموثّقة من فريق بريكول، وسنوات خبرته، وصور أعماله، وآراء الزبائن الحقيقيين.',
      body: phone(screen(`${statusBar()}${appBar('ملف الحرفي')}
        <div class="body"><div class="scroller" data-scroll="6.5,2.5,190">
          <div class="col" style="align-items:center;gap:6px">${avatar('ك', '#1B6FA8', 70)}
            <div class="h">كريم بوزيد</div><div class="small">سبّاك · الجزائر · عضو منذ 2025</div>
            <div class="row" style="gap:6px"><span data-pop="1.2">${verified('موثّق من BRICOOL')}</span><span class="tag" data-pop="1.6">مهني مصرّح</span></div></div>
          <div class="row" style="justify-content:space-around" data-in="2.4">
            ${[['4,9', 'التقييم'], ['32', 'الآراء'], ['120', 'المهام'], ['12', 'سنوات الخبرة']].map(([v, l]) => `<div class="col" style="align-items:center;gap:0"><span class="b" style="font-size:15px;color:#C2560A">${v}</span><span class="tiny">${l}</span></div>`).join('')}</div>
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
              <span class="b" data-tap="4.0" style="color:#C2560A;font-size:12.5px">تأكيد</span></div></div></div>`) +
        screen(`${statusBar()}${appBar('كريم ب.')}
          <div class="body" style="justify-content:flex-end;gap:8px">
            <div class="sys" data-in="5.2">✓ تم قبول العرض · تمت مشاركة معلومات الاتصال</div>
            <div class="bubble them" data-in="6.2">السلام عليكم أمين، يمكنني المرور غداً على الساعة العاشرة. هل يناسبك؟</div>
            <div class="bubble me" data-in="8.0">ممتاز، إلى الغد! العمارة في الطابق الثالث.</div>
            <div class="bubble them" data-in="9.6">حسناً، سأحضر قطع الغيار. 👍</div>
            <div class="field row" style="padding:8px 12px"><span class="small grow">رسالتك…</span><span style="color:#C2560A;display:inline-block;transform:scaleX(-1)">➤</span></div>
          </div>`, { 'data-in': '4.6' }),
      ),
    },
    {
      step: step(10),
      title: 'يوم التدخل: تدفع في النهاية',
      say: 'حدّدا الموعد معاً في صفحة المهمة. يأتي الحرفي، وينجز العمل، ثم يعلن انتهاءه. وتدفع في النهاية فقط، نقداً، بعد انتهاء العمل. لا دفع مسبق.',
      body: phone(screen(`${statusBar()}${appBar('المهمة')}
        <div class="body">
          <div class="card"><div class="b" style="font-size:13.5px">تسرّب ماء تحت المغسلة</div>
            <div class="row" style="gap:8px;margin-top:6px">${avatar('ك', '#1B6FA8', 30)}<span class="small">كريم ب. · <b style="color:#C2560A">3 500 دج</b></span></div></div>
          <div class="card" data-in="0.8"><div class="tiny">الموعد</div><div class="b" style="font-size:13.5px">📅 غداً · 10:00</div>
            <div class="tiny" style="color:#0E7A55;font-weight:600">✓ الموعد مؤكد من الطرفين</div></div>
          <div class="card">
            ${[['مؤكدة', 1.8], ['قيد التنفيذ', 3.4], ['منتهية', 5.0]].map(([l, t]) => `
              <div class="row" style="gap:8px;padding:3px 0"><span data-pop="${t}" style="width:18px;height:18px;border-radius:50%;background:#0E7A55;color:#fff;font-size:11px;display:flex;align-items:center;justify-content:center">✓</span><span class="b" style="font-size:12.5px">${l}</span></div>`).join('')}</div>
          <div class="grow"></div>
          ${button('💵 دفعت نقداً', { 'data-tap': '8.2', 'data-in': '6.4' }, 'ok')}
          <div class="tiny" data-in="9.0" style="text-align:center">تم التصريح بالدفع، في انتظار تأكيد الحرفي.</div>
        </div>`)),
    },
    {
      step: step(11),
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
          <div class="pill" data-pop="5.2" style="font-size:19px;padding:13px 24px;background:#1F1A17;color:#fff">📲 حمّل BRICOOL</div>
          <div style="color:#fff;font-weight:700;font-size:16px" data-in="6">مجاني للزبائن</div>
        </div>`,
    },
  ],
};
