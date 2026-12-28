---
description: Use when the user asks to find, review, audit, or fix security vulnerabilities in code, configuration, or infrastructure.
---

# Security audit and remediation

1. Identify the language, framework, and what the code is responsible for.
2. Call `scan-code` with the code. Split long files into chunks under the
   tool's size limit and keep track of each chunk's starting line.
3. Review the code yourself as well. Check:
   - authentication and authorization on every sensitive action
   - input validation and output encoding
   - database queries, shell commands, file paths, and outbound requests
     built from user input
   - secrets, cryptography, sessions, and cookies
   - error handling, logging, and exposed debug settings
   - dependency versions and insecure configuration defaults
4. Confirm each finding from the surrounding code. Drop false positives.
5. For each confirmed finding, give:
   - severity: critical, high, medium, or low
   - location: file and line
   - the weakness and its impact, in plain language
   - the corrected code
6. Order findings from most to least severe.
7. Call `scan-code` again on the corrected code and resolve anything left.
8. Finish with a short list of defensive checks the user can run to confirm
   the fix, such as a test that an unauthorized request is rejected.

Do not include exploit code, attack payloads, or reproduction steps for an
attack. If a secret was exposed, tell the user to revoke and replace it and
to load the new one from an environment variable or a secrets manager.
