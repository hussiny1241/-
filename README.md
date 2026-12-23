# معرض معامل تشرين للتصوير الرقمي

منصة عربية باتجاه RTL لإدارة ألبومات التصوير ومشاركتها مع العملاء. تحفظ الصور الأصلية والمصغّرات في Cloudflare R2، وتخزن بيانات الألبومات وبصمات الوجه في PostgreSQL. تتضمن لوحة مصور محمية، روابط تنزيل، QR للألبوم، بحثاً اختيارياً بالسيلفي، وسكربت مراقبة مجلد الكاميرا.

## مكونات المشروع

```text
backend/
  app/                 FastAPI، النماذج، قاعدة البيانات وخدمات R2/QR/الوجوه
  scripts/             سكربت مراقبة مجلد الكاميرا
  .env.example         إعدادات الخادم
frontend/
  app/                 الصفحات الرئيسية ولوحة المصور ومعرض العميل
  components/          مكونات الواجهة
  public/logo.png      شعار معامل تشرين
infrastructure/
  r2-cors.json         سياسة CORS المقترحة لحاوية R2
docker-compose.yml     تشغيل محلي مع PostgreSQL
```

راجع [DEPLOYMENT.md](DEPLOYMENT.md) لنشر الواجهة على Vercel والـAPI على Render.

## التشغيل المحلي باستخدام Docker

1. انسخ `backend/.env.example` إلى `backend/.env`، ثم غيّر `ADMIN_TOKEN` إلى قيمة طويلة وعشوائية، وأدخل بيانات Cloudflare R2.
2. عدّل `CORS_ORIGINS` و`DEFAULT_BASE_URL` لتطابق عنوان الواجهة. لا تضع `ADMIN_TOKEN` في أي متغير `NEXT_PUBLIC_*`.
3. من جذر المشروع شغّل:

   ```sh
   docker compose up --build
   ```

تتوفر الواجهة على `http://localhost:3000` وواجهة API على `http://localhost:8000`. يتحقق `GET /healthz` من اتصال قاعدة البيانات. يحتفظ Docker ببيانات PostgreSQL في volume باسم `postgres_data`.

## تشغيل الخدمات من دون Docker

### الخادم

```sh
cd backend
python -m venv .venv
# فعّل البيئة الافتراضية بالطريقة المناسبة لنظامك
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

يستخدم الخادم SQLite محلياً افتراضياً إذا لم تغيّر `DATABASE_URL`. في النشر اضبطه على PostgreSQL مُدار بعنوان اتصال آمن. يتطلب بحث الوجوه مكتبة `face-recognition` وملحق `dlib`؛ تثبيتهما محلياً قد يحتاج أدوات بناء C++ وCMake.

### الواجهة

```sh
cd frontend
npm install
cp .env.example .env.local
npm run dev
```

اضبط `NEXT_PUBLIC_API_URL` على عنوان الخادم الذي يستطيع المتصفح الوصول إليه. اسمح لهذا الأصل في `CORS_ORIGINS`.

## إعداد Cloudflare R2

1. أنشئ bucket ومفاتيح API بصلاحيات الحد الأدنى اللازمة، ثم املأ `R2_ACCOUNT_ID` و`R2_ACCESS_KEY_ID` و`R2_SECRET_ACCESS_KEY` و`R2_BUCKET_NAME`.
2. من إعدادات bucket أضف سياسة CORS الواردة في `infrastructure/r2-cors.json`، واستبدل `https://your-frontend-domain.com` بنطاق الواجهة الفعلي. تسمح السياسة للمتصفح بقراءة روابط الصور الموقعة.
3. من **Object lifecycle rules** أنشئ قاعدة بالبادئة `albums/` ومدة الاحتفاظ المتفق عليها (مثلاً 60 يوماً). القاعدة تحذف كائنات R2 فقط؛ يجب أيضاً حذف سجلات الألبومات والصور وبصمات الوجه من PostgreSQL عند انتهاء الاحتفاظ.
4. اترك `R2_PUBLIC_BASE_URL` فارغاً لاستخدام روابط موقعة خاصة. اضبطه فقط إذا كان نطاق الصور العام مفعّلاً وتريد جعل مصغّرات المعرض عامة. تنزيل الصور الأصلية يبقى برابط موقّع.

## دخول المصور ومسارات الإدارة

يضبط `ADMIN_TOKEN` على الخادم فقط. أدخله في صفحة `/admin`؛ يحتفظ به المتصفح في `sessionStorage` ويرسله ضمن `X-Admin-Token`. لا تضمّن الرمز في الشيفرة أو مستودع Git أو متغيرات `NEXT_PUBLIC_*`. جميع عمليات إنشاء الألبومات والرفع والحذف وQR محمية. أنشئ رمزاً قوياً وفريداً، واستخدم HTTPS في النشر.

يمكن إنشاء الألبومات والرفع عبر لوحة المصور، أو عبر API:

```sh
curl -X POST "$API_URL/api/albums" \
  -H "X-Admin-Token: $ADMIN_TOKEN" \
  -H "Content-Type: application/json" \
  -d '{"code":"aden-event-01","title":"مناسبة عدن"}'
```

## مراقبة مجلد الكاميرا

ثبّت متطلبات الخادم ثم عرّف المتغيرات في الجهاز الذي يستقبل ملفات الكاميرا:

```text
CAMERA_WATCH_DIR=/path/to/camera-inbox
ALBUM_CODE=aden-event-01
API_BASE_URL=https://api.yourdomain.com
ADMIN_TOKEN=your-admin-token
UPLOADED_LOG_FILE=uploaded_log.json
```

وشغّل:

```sh
cd backend
python scripts/camera_watcher.py
```

ينتظر السكربت استقرار حجم الملف، ثم يرفعه مع إعادة محاولة تصاعدية. يسجل بصمة المسار والحجم وتاريخ التعديل في ملف JSON محلي لمنع الرفع المكرر. احتفظ بنسخة احتياطية من هذا السجل إذا كان منع التكرار مطلوباً بعد نقل الجهاز.

لمعاينة سجلات الصور التي تجاوزت مدة الاحتفاظ (60 يوماً افتراضياً)، شغّل من مجلد `backend`:

```sh
python scripts/cleanup_expired_photos.py --days 60
```

لا يحذف الأمر شيئاً ما لم تمرّر `--execute`. عند تفعيله، يحذف الملفات القديمة من R2 وسجلاتها وبصمات الوجه من قاعدة البيانات، ثم يحذف الألبومات القديمة الفارغة. اجعل مدة هذه المهمة متوافقة مع مدة قاعدة Lifecycle في R2، وجدولها دورياً بعد اختبار المعاينة.

## واجهات API

- `POST /api/albums` — إنشاء ألبوم (يتطلب رمز الإدارة).
- `GET /api/albums/{code}/photos` — قائمة صور وروابط عرض وتنزيل موقعة.
- `POST /api/albums/{code}/upload` — رفع صورة أصلية ومصغّرة (يتطلب رمز الإدارة).
- `DELETE /api/albums/{code}/photos/{photo_id}` — حذف صورة وبياناتها (يتطلب رمز الإدارة).
- `POST /api/albums/{code}/search-selfie` — مطابقة سيلفي مع الصور المسجلة في الألبوم.
- `GET /api/albums/{code}/qr` — رمز QR للألبوم (يتطلب رمز الإدارة).
- `GET /healthz` — فحص جاهزية قاعدة البيانات.

## تنبيه الخصوصية والنشر

البحث بالسيلفي يعالج بيانات وجه حساسة: احصل على موافقة مناسبة، وضّح مدة الاحتفاظ، وقيّد الوصول إلى قاعدة البيانات، ولا تستخدم صور البحث لأي غرض آخر. بصمات الوجه تُحذف مع حذف الصورة. ضع سياسة الاحتفاظ في R2 وقاعدة البيانات متوافقة، واستخدم PostgreSQL مُداراً ونسخاً احتياطية دورية وHTTPS في بيئة الإنتاج.
