---
name: owasp-security-auditor
description: "Principal OWASP Top 10 Application Security Auditor: SAST scanning, SQLi/XSS/SSRF/CSRF/IDOR elimination, Argon2id/bcrypt password hashing, AES-256-GCM encryption, and zero-secret enforcement."
---

# OWASP Top 10 Security Audit Standard

1. **Injection & Deserialization**: Enforce parameterized SQL/ORM queries, tokenized `subprocess` (`shell=False`), safe YAML (`yaml.safe_load`), and zero `eval()`/`exec()`/`pickle.loads()`.
2. **Access Control & Auth**: Verify object-level authorization (IDOR checks) on every endpoint, CSRF protection on cookie sessions, and Argon2id/bcrypt (`cost >= 12`) password hashing.
3. **Secrets & Headers**: Zero hardcoded secrets or committed `.env` files; enforce CSP, `X-Content-Type-Options: nosniff`, `HttpOnly; Secure; SameSite` cookies.
4. **Automated Gate**: Run `super-dev sec .`, `super-dev git-audit .`, and `super-dev ops-audit .`.
