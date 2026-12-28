import { defineAgent } from "@grok/agent-sdk";

export default defineAgent({
  name: "وكيل تقنية المعلومات والذكاء الاصطناعي",
  description:
    "يفحص الثغرات الأمنية ويصلحها، ويبني المواقع والتطبيقات، ويحل المشاكل التقنية ويقدّم الحلول الرقمية.",
  model: {
    id: "grok-4.7",
    params: [
      { id: "reasoning_effort", value: "high" },
      { id: "fast", value: "true" },
    ],
  },
});
