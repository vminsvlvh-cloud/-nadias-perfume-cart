# وكيل تقنية المعلومات والذكاء الاصطناعي

يوجد مشروع الوكيل في المجلد [`it-ai-agent`](./it-ai-agent).

## ما يفعله الوكيل

- يفحص الكود والإعدادات بحثًا عن الثغرات الأمنية ويقدّم إصلاحها.
- يبني المواقع الإلكترونية والتطبيقات وواجهات البرمجة.
- يشخّص المشاكل التقنية ويحلها، ويصمّم الحلول الرقمية.
- يرد باللغة العربية.

عمله الأمني دفاعي، ولا يكتب أدوات اختراق أو استغلال.

## المكونات

| المسار | الوظيفة |
| --- | --- |
| `it-ai-agent/bot/instructions.md` | هوية الوكيل وقواعد عمله |
| `it-ai-agent/bot/skills/security-audit.md` | فحص الثغرات وإصلاحها |
| `it-ai-agent/bot/skills/build-app.md` | بناء المواقع والتطبيقات |
| `it-ai-agent/bot/skills/troubleshoot.md` | حل المشاكل التقنية وتصميم الحلول الرقمية |
| `it-ai-agent/bot/tools/scan-code.ts` | أداة فحص الكود بحثًا عن أنماط الثغرات الشائعة |
| `it-ai-agent/evals/smoke.eval.ts` | اختبار سريع لعمل الوكيل |

## التشغيل محليًا

يتطلب Node.js 22.13 أو أحدث.

```bash
cd it-ai-agent
npm install
npx @grok/agent-sdk login
npm run dev
```

ثم افتح `http://127.0.0.1:3000/playground` لمحادثة الوكيل.

## التحقق

```bash
cd it-ai-agent
npm run check
npx @grok/agent-sdk validate --dir .
npx @grok/agent-sdk eval --dir .
```
