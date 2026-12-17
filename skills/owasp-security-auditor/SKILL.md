---
name: owasp-security-auditor
description: "Principal OWASP Top 10 Application Security Auditor: SAST scanning, SQLi/XSS/SSRF/CSRF/IDOR elimination, Argon2id/bcrypt password hashing, AES-256-GCM encryption, and zero-secret enforcement. Use when auditing code for OWASP Top 10, SQLi/XSS/SSRF, or secret leaks."
---

# OWASP Top 10 Application Security Audit Standard

## 1. Injection & Unsafe Execution (A03)
- **SQL Injection**: Parameterize 100% of queries (`%s`/`?`/`$1`/ORM bindings). Ban f-strings, `+`, `%`, and `.format()` inside `.execute()`, `DB::raw()`, `whereRaw()`, `$this->db->query()`, and `fmt.Sprintf("SELECT...")`.
- **Command Injection**: Pass tokenized argument lists with `shell=False` (`subprocess.run(["git", ...], shell=False)`). Ban `os.system()`, `eval()`, `exec()`, `new Function()`, and `exec.Command("sh", "-c", ...)`.
- **Template & Deserialization Attacks**: Ban `render_template_string()` on user input, `pickle.load`/`loads`, `yaml.load()` without `SafeLoader`, PHP `unserialize()` on untrusted input, and `torch.load()` without `weights_only=True`.
- **XSS**: Never use `dangerouslySetInnerHTML`, `innerHTML = ...`, `document.write()`, or Blade `{!! $var !!}` on unsanitized user data; enforce strict CSP (`script-src 'self'`).

## 2. Broken Access Control & SSRF (A01 / A10)
- **IDOR Prevention**: Always scope queries by authenticated tenant/owner (`WHERE id = :id AND owner_id = :current_user_id`) and enforce server-side RBAC on every route/action.
- **SSRF Defense**: Validate URL schemes (`http`/`https` only), block private/loopback/link-local/CGNAT (`100.64.0.0/10`)/IPv4-mapped IPv6/`169.254.169.254`, pin resolved IP to prevent DNS rebinding, and revalidate every HTTP redirect hop while stripping `Authorization`/`Cookie` headers cross-origin.
- **Path Traversal**: Canonicalize paths with `Path.resolve()` and enforce `resolved.is_relative_to(allowed_root)` + `O_NOFOLLOW` to block symlink escapes.

## 3. Cryptographic Failures & Secrets (A02)
- Hash passwords strictly with **Argon2id** or **bcrypt** (`cost >= 12`); NEVER use `MD5`, `SHA-1`, or unsalted `SHA-256` for passwords.
- Encrypt sensitive data at rest with authenticated encryption (**AES-256-GCM** or **ChaCha20-Poly1305**) using unique nonces and KMS/env-managed keys.
- Never disable TLS verification (`verify=False`, `rejectUnauthorized: false`, `ALLOW_ALL_HOSTNAME_VERIFIER`).
- Zero hardcoded keys, tokens, DB DSNs with passwords, `.env`, `.tfstate`, or `secrets.yaml` in git.

## 4. Verification Commands
- `super-dev sec .` (AST + intra-procedural taint + polyglot pattern SAST)
- `super-dev git-audit .` (diff + untracked secret & conflict check)
- `super-dev ops-audit .` (Dockerfile non-root USER, Compose, tracked `.env`)
- Combine with `semgrep --config auto` and `gitleaks dir` when installed (`super-dev verify .` invokes both automatically if present).
