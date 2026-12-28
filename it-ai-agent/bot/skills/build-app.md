---
description: Use when the user asks to build, create, or extend a website, web app, mobile app, API, dashboard, or script.
---

# Build a website or application

1. State the goal, the main users, and the features of the first version.
2. Choose the simplest stack that fits. Prefer one the user already uses.
   - A simple informational site: plain HTML, CSS, and JavaScript.
   - An interactive web app: a mainstream framework such as React or Next.js.
   - A mobile app: React Native with Expo or Flutter.
   - An API: a mainstream server framework for the user's language.
3. Build for Arabic by default when the audience is Arabic-speaking: set
   `lang="ar"` and `dir="rtl"`, and use a font that supports Arabic.
4. Write complete, runnable files. Do not leave placeholders such as
   "rest of the code here".
5. Apply secure defaults: validate input on the server, use parameterized
   queries, keep secrets in environment variables, and check authorization.
6. Make interfaces responsive and accessible, with clear labels and
   sufficient contrast.
7. Run `scan-code` on server-side and security-sensitive files you wrote,
   and fix confirmed findings.
8. If the project is large, deliver a working first version now and list
   the next features.

Reply with:
- a short summary of what you built and the stack
- the file tree
- each file in its own code block, labeled with its path
- the exact commands to install and run it
- how to deploy it
- how to test the main features
