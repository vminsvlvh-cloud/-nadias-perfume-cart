# my_first_flow: اقتراح العطور

تدفق CrewAI يقترح على العميل عطورًا من كتالوج المتجر تناسب ذوقه ومناسبته وميزانيته، ثم يسجّل الاقتراحات في تبويب اختبار على Google Sheets.

## المواصفات المعتمدة

تُركت أسئلة المواصفات دون إجابة، فاعتُمدت الخيارات الموصى بها:

- **الغرض:** اقتراح عطور للعميل حسب ذوقه وميزانيته.
- **المدخلات:** `preferences` و`budget` إلزاميان، و`occasion` و`max_results` و`language` اختيارية.
- **النموذج:** OpenAI `openai/gpt-5.6-terra`.
- **التطبيقات:** Google Sheets لقراءة الكتالوج وتسجيل الاقتراحات.
- **مكان الكتابة أثناء الاختبار:** التبويب المخصص `Test_Recommendations` فقط.

## المدخلات

| المدخل | النوع | إلزامي | القيمة الافتراضية | الوصف |
| --- | --- | --- | --- | --- |
| `preferences` | نص | نعم | — | ذوق العميل وما يحبه وما يتجنبه |
| `budget` | رقم | نعم | — | أقصى سعر للعطر الواحد بعملة الكتالوج |
| `occasion` | نص | لا | `daily` | المناسبة |
| `max_results` | رقم صحيح | لا | `3` | عدد الاقتراحات من 1 إلى 10 |
| `language` | نص | لا | `ar` | لغة نص الاقتراحات |

قيم الاختبار موجودة في `TEST_INPUTS` داخل `src/my_first_flow/main.py`.

## طريقة العمل

1. `validate_inputs` يتحقق من المدخلات ومن توفر إجراءات Google Sheets.
2. `profile_customer` يشغّل وكيل Catalog Analyst الذي يقرأ الكتالوج ويصف ذوق العميل.
3. `select_candidates` يستبعد برمجيًا العطور غير المتوفرة أو الأعلى من الميزانية.
4. `rate_candidates` يشغّل وكيلين: Perfume Advisor يقيّم كل عطر، وRecommendation Reviewer يراجع التقييم.
5. `rank_recommendations` يحسب الدرجة النهائية (70% لتوافق الرائحة و30% للمناسبة) والمتبقي من الميزانية.
6. `log_recommendations` يضيف الصفوف إلى `Test_Recommendations` ويعيد معرّف النطاق المكتوب.
7. `build_result` يتأكد من وجود معرّف الكتابة ويعيد النتيجة.

## النماذج

كل الوكلاء يستخدمون `MODEL=openai/gpt-5.6-terra` مع مهلة طلب 120 ثانية. يمكن تخصيص نموذج لوكيل معيّن عبر `CATALOG_ANALYST_MODEL` أو `PERFUME_ADVISOR_MODEL` أو `RECOMMENDATION_REVIEWER_MODEL`.

## التكاملات

يتم الاتصال بـ Google Sheets عبر تكاملات CrewAI AMP:

| الإجراء | الاستخدام |
| --- | --- |
| `google_sheets/get_values` | قراءة الكتالوج من `Catalog!A1:G500` بواسطة وكيل Catalog Analyst |
| `google_sheets/append_values` | إضافة الاقتراحات إلى `Test_Recommendations` من داخل التدفق |

جهّز جدول Google Sheets فيه تبويبان:

- `Catalog` بعناوين الأعمدة: `sku`, `name`, `brand`, `family`, `notes`, `price`, `stock`.
- `Test_Recommendations` بعناوين الأعمدة: `run_id`, `preferences`, `budget`, `sku`, `name`, `price`, `score`, `reason`.

اربط Google Sheets من [صفحة التكاملات](https://app.crewai.com/crewai_plus/connectors)، وانسخ رمز Enterprise من [إعدادات الحساب](https://app.crewai.com/crewai_plus/settings/account).

## التشغيل

```bash
uv tool install crewai
crewai install
cp .env.example .env   # ثم املأ القيم
uv run check_connection
crewai run
```

يشغّل `crewai run` التدفق بقيم `TEST_INPUTS`. لتمرير مدخلات أخرى:

```bash
crewai run --inputs '{"preferences": "ورد ومسك", "budget": 300}'
```

للاختبارات التي لا تحتاج مفاتيح: `uv run pytest`.

## التقييم

```bash
crewai eval
```

معايير التقييم في `eval.jsonc`. لمقارنة النماذج بعد النشر:

```bash
crewai eval --models "<cheaper>,<stronger>"
```

## النشر

```bash
crewai login
uv run check_connection
crewai deploy validate
crewai deploy create -y --zip
crewai deploy status
```

يُستخدم `--zip` لأن المشروع في مجلد فرعي داخل المستودع. يرفع النشر متغيرات `.env` إلى CrewAI AMP.

لتشغيل النسخة المنشورة، أرسل `POST /kickoff` مع `{"inputs": {...}}` ثم تابع `GET /status/{kickoff_id}`. رابط النشر ورمزه موجودان في تبويب Status على AMP.
