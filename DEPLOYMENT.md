# نشر الواجهة والخادم

ملفات الإعداد جاهزة في `frontend/vercel.json` و`render.yaml`. لا تتضمن الأسرار؛ أضفها من لوحات مزوّدي الخدمة ولا تضعها في GitHub أو المحادثة.

## 1. قاعدة البيانات والتخزين

1. أنشئ قاعدة PostgreSQL مُدارة لدى Neon أو مزوّدك، وانسخ رابط الاتصال المشفر `postgresql://...` مع خيار SSL الذي يطلبه المزوّد.
2. أنشئ Cloudflare R2 bucket ومفتاحاً مقيّداً لهذا الـ bucket. احتفظ بـ Account ID وAccess Key وSecret Key واسم الـ bucket.
3. اترك bucket خاصاً، ثم أضف CORS من `infrastructure/r2-cors.json` بعد معرفة نطاق Vercel الإنتاجي.

## 2. نشر API على Render

1. أنشئ **Blueprint** جديداً من مستودع GitHub هذا، والفرع `main`؛ سيقرأ Render ملف `render.yaml` ويبني Docker من `backend/Dockerfile`.
2. اختر منطقة قريبة من قاعدة البيانات. اختر خطة تشغيل مناسبة قبل الإنشاء: خطط Render المجانية تدخل وضع النوم؛ خطة مدفوعة تبقي API متاحاً دائماً وقد تُفرض عليها رسوم.
3. أدخل القيم المطلوبة عندما يطلبها Render: `DATABASE_URL`, `ADMIN_TOKEN`, `R2_ACCOUNT_ID`, `R2_ACCESS_KEY_ID`, `R2_SECRET_ACCESS_KEY`, `R2_BUCKET_NAME`, `CORS_ORIGINS`, `DEFAULT_BASE_URL`. إذا لم يكن نطاق Vercel جاهزاً، استخدم مؤقتاً `http://localhost:3000` لقيمتي CORS والرابط الأساسي، ثم استبدلهما بعد نشر الواجهة.
4. أنشئ الخدمة وتأكد أن فحص الجاهزية `https://<api-domain>/healthz` يعيد `{"status":"ok"}`. انسخ نطاق API المنشور.

لإنشاء رمز إدارة عشوائي محلياً:

```sh
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

ضع الناتج مباشرة في قيمة `ADMIN_TOKEN` ضمن Render، ولا ترسله إلى الواجهة الأمامية.

## 3. نشر Next.js على Vercel

1. أنشئ مشروعاً جديداً من GitHub وحدد هذا المستودع، ثم غيّر **Root Directory** إلى `frontend`.
2. أضف متغير البيئة الإنتاجي `NEXT_PUBLIC_API_URL` بقيمة نطاق API من Render، من دون `/` في نهاية الرابط، ثم انشر المشروع.
3. انسخ نطاق الواجهة النهائي، مثل `https://your-project.vercel.app`.

## 4. ربط النطاقين

1. حدّث `CORS_ORIGINS` في Render إلى نطاق Vercel فقط، و`DEFAULT_BASE_URL` إلى النطاق نفسه، ثم أعد نشر API.
2. حدّث `AllowedOrigins` في إعدادات CORS لحاوية R2 ليشمل نطاق Vercel، ثم احفظ السياسة.
3. افتح `/admin` على نطاق Vercel، أدخل `ADMIN_TOKEN`، أنشئ ألبوماً تجريبياً وارفع صورة. تحقق من ظهورها ومن نجاح التحميل والـ QR.

رابط الموقع النهائي هو **Production Domain** الظاهر في لوحة Vercel بعد اكتمال النشر. لا يمكن لهذا المستودع إنشاء الرابط وحده قبل ربط حسابات Vercel وRender وتوفير قيم PostgreSQL وR2.
