import { prompt } from "@grok/agent-sdk";
import { defineTool } from "@grok/agent-sdk/tools";
import * as z from "zod/v4";

const MAX_CHARS = 100_000;
const MAX_LINE_CHARS = 2_000;
const MAX_FINDINGS = 50;

type Severity = "critical" | "high" | "medium" | "low";

type Rule = {
  id: string;
  severity: Severity;
  cwe: string;
  title: string;
  fix: string;
  pattern: RegExp;
  redact?: boolean;
};

type Finding = {
  rule: string;
  severity: Severity;
  cwe: string;
  title: string;
  line: number;
  snippet: string;
  fix: string;
};

const RULES: Rule[] = [
  {
    id: "private-key",
    severity: "critical",
    cwe: "CWE-798",
    title: "Private key embedded in source",
    fix: "Remove the key, revoke it, and load its replacement from a secrets manager.",
    pattern: /-----BEGIN (?:[A-Z]+ )?PRIVATE KEY-----/,
    redact: true,
  },
  {
    id: "provider-token",
    severity: "critical",
    cwe: "CWE-798",
    title: "Provider credential embedded in source",
    fix: "Revoke the credential and read its replacement from an environment variable.",
    pattern: /\b(?:AKIA[0-9A-Z]{16}|gh[pousr]_[A-Za-z0-9]{30,}|xox[abprs]-[A-Za-z0-9-]{10,}|sk-[A-Za-z0-9_-]{20,}|AIza[0-9A-Za-z_-]{35})/,
    redact: true,
  },
  {
    id: "hardcoded-secret",
    severity: "high",
    cwe: "CWE-798",
    title: "Hardcoded password or secret",
    fix: "Move the value to an environment variable or secrets manager and rotate it.",
    pattern: /(?:password|passwd|pwd|secret|api[_-]?key|access[_-]?token|auth[_-]?token|client[_-]?secret)["']?\s*[:=]\s*["'][^"'\s$<{]{6,}["']/i,
    redact: true,
  },
  {
    id: "sql-injection",
    severity: "critical",
    cwe: "CWE-89",
    title: "SQL query built from dynamic strings",
    fix: "Use a parameterized query or prepared statement and pass values as parameters.",
    pattern: /(?:\b(?:SELECT|INSERT\s+INTO|UPDATE|DELETE\s+FROM)\b[^\n]*?(?:["'`]\s*\+|\+\s*["'`]|\$\{|\{[A-Za-z_][\w.]*\}|["']\s*%\s*[\w(]|["']\s*\.format\())/i,
  },
  {
    id: "command-injection",
    severity: "critical",
    cwe: "CWE-78",
    title: "Shell command built from dynamic input",
    fix: "Call the program directly with an argument array and no shell, and validate each argument.",
    pattern: /(?:\bos\.system\s*\(\s*(?:f["']|[^)]*\+)|\b(?:exec|execSync|system|shell_exec|popen)\s*\(\s*(?:`[^`]*\$\{|["'][^"']*["']\s*[+.]|f["'])|\bshell\s*=\s*True\b)/,
  },
  {
    id: "code-execution",
    severity: "high",
    cwe: "CWE-95",
    title: "Dynamic code evaluation",
    fix: "Replace dynamic evaluation with explicit parsing, such as JSON.parse, or a lookup table.",
    pattern: /(?:(?<![\w.$])eval\s*\(|\bnew\s+Function\s*\(|(?<![\w.$])exec\s*\(\s*[A-Za-z_]\w*\s*\))/,
  },
  {
    id: "xss",
    severity: "high",
    cwe: "CWE-79",
    title: "Unescaped HTML insertion",
    fix: "Insert text with textContent or framework escaping, or sanitize the HTML with a trusted library.",
    pattern: /(?:\.(?:innerHTML|outerHTML)\s*\+?=(?!=)(?!\s*(?:["'][^"']*["']|`[^`$]*`)\s*;?\s*$)|dangerouslySetInnerHTML|document\.write\s*\(|insertAdjacentHTML\s*\(|\|\s*safe\b|mark_safe\s*\(|v-html\s*=)/,
  },
  {
    id: "insecure-deserialization",
    severity: "high",
    cwe: "CWE-502",
    title: "Unsafe deserialization",
    fix: "Use a data-only format such as JSON, or a safe loader such as yaml.safe_load.",
    pattern: /(?:\bpickle\.loads?\s*\(|\byaml\.load\s*\((?![^)]*SafeLoader)|\bunserialize\s*\(|\bObjectInputStream\s*\()/,
  },
  {
    id: "tls-verification-disabled",
    severity: "high",
    cwe: "CWE-295",
    title: "TLS certificate verification disabled",
    fix: "Keep certificate verification on and configure the trusted CA if needed.",
    pattern: /(?:\bverify\s*=\s*False\b|rejectUnauthorized\s*:\s*false|NODE_TLS_REJECT_UNAUTHORIZED["']?\]?\s*=\s*["']?0|InsecureSkipVerify\s*:\s*true|CURLOPT_SSL_VERIFYPEER\s*,\s*(?:false|0))/,
  },
  {
    id: "jwt-unverified",
    severity: "high",
    cwe: "CWE-347",
    title: "Token signature verification weakened",
    fix: "Verify the signature with a pinned algorithm and the expected key.",
    pattern: /(?:verify_signature["']?\s*:\s*False|algorithms?\s*[:=]\s*\[?\s*["']none["'])/i,
  },
  {
    id: "weak-hash",
    severity: "medium",
    cwe: "CWE-328",
    title: "Weak hash algorithm",
    fix: "Use SHA-256 or stronger for integrity, and Argon2id or bcrypt for passwords.",
    pattern: /(?:createHash\s*\(\s*["'](?:md5|sha1)["']|hashlib\.(?:md5|sha1)\s*\(|\bmd5\s*\(|MessageDigest\.getInstance\s*\(\s*["'](?:MD5|SHA-?1)["'])/i,
  },
  {
    id: "weak-cipher",
    severity: "medium",
    cwe: "CWE-327",
    title: "Weak or outdated encryption",
    fix: "Use an authenticated cipher such as AES-256-GCM or ChaCha20-Poly1305.",
    pattern: /(?:createCipher\s*\(|["'](?:des|des-ede3|rc4|aes-\d+-ecb)(?:-cbc)?["']|MODE_ECB|["']AES\/ECB)/i,
  },
  {
    id: "permissive-cors",
    severity: "medium",
    cwe: "CWE-942",
    title: "CORS allows any origin",
    fix: "Allow only the specific origins that need access.",
    pattern: /(?:Access-Control-Allow-Origin["']?\s*[,:]\s*["']\*["']|\borigin\s*:\s*["']\*["']|allow_origins\s*=\s*\[\s*["']\*["']|CORS_ALLOW_ALL_ORIGINS\s*=\s*True)/i,
  },
  {
    id: "debug-enabled",
    severity: "medium",
    cwe: "CWE-489",
    title: "Debug mode enabled",
    fix: "Turn debug mode off in production and control it with an environment variable.",
    pattern: /(?:^\s*DEBUG\s*=\s*True\b|\bdebug\s*=\s*True\b|^\s*APP_DEBUG\s*=\s*true\b)/,
  },
  {
    id: "insecure-cookie",
    severity: "medium",
    cwe: "CWE-614",
    title: "Cookie security flag disabled",
    fix: "Set HttpOnly, Secure, and SameSite on session cookies.",
    pattern: /(?:\b(?:httpOnly|httponly|secure)\s*[:=]\s*(?:false|False)\b|SESSION_COOKIE_(?:SECURE|HTTPONLY)\s*=\s*False)/,
  },
  {
    id: "csrf-disabled",
    severity: "medium",
    cwe: "CWE-352",
    title: "CSRF protection disabled",
    fix: "Keep CSRF protection on for cookie-authenticated state-changing requests.",
    pattern: /(?:@csrf_exempt|csrf\(\)\s*\.disable\(\)|csrf\s*:\s*false)/,
  },
  {
    id: "path-traversal",
    severity: "medium",
    cwe: "CWE-22",
    title: "File path taken from request input",
    fix: "Resolve the path and confirm it stays inside an allowed base directory.",
    pattern: /(?:open|readFile(?:Sync)?|createReadStream|sendFile|path\.join|os\.path\.join)\s*\([^)]*\b(?:req\.(?:query|params|body)|request\.(?:args|form|GET|POST|query_params))\b/,
  },
  {
    id: "ssrf",
    severity: "medium",
    cwe: "CWE-918",
    title: "Outbound request to a user-supplied address",
    fix: "Allow only known hosts and block private and internal addresses.",
    pattern: /(?:fetch|axios(?:\.get|\.post)?|requests\.(?:get|post)|urlopen)\s*\(\s*(?:req\.(?:query|params|body)|request\.(?:args|form|GET|POST|query_params))\b/,
  },
  {
    id: "open-redirect",
    severity: "low",
    cwe: "CWE-601",
    title: "Redirect target taken from request input",
    fix: "Redirect only to relative paths or an allowlist of destinations.",
    pattern: /redirect\s*\(\s*(?:req\.(?:query|params|body)|request\.(?:args|form|GET|POST|query_params))\b/,
  },
  {
    id: "weak-random",
    severity: "low",
    cwe: "CWE-338",
    title: "Predictable random value used for a secret",
    fix: "Use a cryptographically secure generator such as crypto.randomBytes or the secrets module.",
    pattern: /(?:token|secret|password|otp|nonce|session|salt)[^\n]*(?:Math\.random\s*\(|\brandom\.(?:random|randint|choice|choices)\s*\()/i,
  },
];

const ORDER: Record<Severity, number> = { critical: 0, high: 1, medium: 2, low: 3 };

function snippetFor(line: string, rule: Rule): string {
  if (rule.redact) return "[redacted]";
  let text = line.trim();
  for (const other of RULES) {
    if (other.redact && other.pattern.test(text)) return "[redacted]";
  }
  if (text.length > 160) text = `${text.slice(0, 160)}…`;
  return text;
}

export default defineTool({
  description: prompt`
    Scan source code or configuration for common security weaknesses such as
    hardcoded secrets, injection, XSS, weak cryptography, and insecure settings.
    Returns each match with its line, severity, and a suggested fix.
    Matches are leads to confirm in context.
  `,
  effect: "read",
  inputSchema: z.object({
    code: z.string().min(1).max(MAX_CHARS).describe("The source code or configuration to scan."),
    filename: z.string().max(300).optional().describe("Optional file name for reference."),
    startLine: z.number().int().min(1).optional().describe("Line number of the first line when scanning a chunk."),
  }),
  async execute({ code, filename, startLine }) {
    const offset = (startLine ?? 1) - 1;
    const lines = code.split(/\r?\n/);
    const findings: Finding[] = [];
    let total = 0;

    lines.forEach((raw, index) => {
      const line = raw.slice(0, MAX_LINE_CHARS);
      if (!line.trim()) return;
      for (const rule of RULES) {
        if (!rule.pattern.test(line)) continue;
        total += 1;
        findings.push({
          rule: rule.id,
          severity: rule.severity,
          cwe: rule.cwe,
          title: rule.title,
          line: offset + index + 1,
          snippet: snippetFor(line, rule),
          fix: rule.fix,
        });
      }
    });

    findings.sort((a, b) => ORDER[a.severity] - ORDER[b.severity] || a.line - b.line);

    const summary: Record<Severity, number> = { critical: 0, high: 0, medium: 0, low: 0 };
    for (const finding of findings) summary[finding.severity] += 1;

    return {
      filename: filename ?? null,
      linesScanned: lines.length,
      total,
      truncated: total > MAX_FINDINGS,
      summary,
      findings: findings.slice(0, MAX_FINDINGS),
    };
  },
});
