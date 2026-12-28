import { defineEval, includes } from "@grok/agent-sdk/evals";

export default defineEval({
  tags: ["smoke"],
  description: "The agent scans shared code and answers a security review in Arabic.",
  async test(t) {
    await t.send(
      [
        "افحص هذا الكود أمنيًا وأصلح مشاكله:",
        "```js",
        "app.get('/user', (req, res) => {",
        "  db.query('SELECT * FROM users WHERE id = ' + req.query.id, (err, rows) => res.json(rows));",
        "});",
        "```",
      ].join("\n"),
    );
    t.succeeded();
    t.calledTool("scan-code");
    t.check(t.reply, includes(/[\u0600-\u06FF]/));
  },
});
