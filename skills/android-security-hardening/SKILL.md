---
name: android-security-hardening
description: "Principal Android AppSec & OWASP MASVS Hardening: EncryptedSharedPreferences/Keystore, Network Security Config (no cleartext), ProGuard/R8, WebView isolation, exported component locks, and zero hardcoded secrets."
---

# Android Security Hardening (OWASP MASVS)

1. **Data at Rest**: Never store tokens/PII in plain `SharedPreferences` or SQLite; use Android Keystore-backed `EncryptedSharedPreferences` / DataStore encryption.
2. **Network & WebView**: Enforce HTTPS (`usesCleartextTraffic="false"`), certificate pinning via `network_security_config.xml`, disable `setJavaScriptEnabled` unless required, and never expose `@JavascriptInterface` on untrusted origins.
3. **Components & Manifest**: Explicitly set `android:exported="false"` on internal Activities, Services, and Receivers; validate `Intent` extras defensively.
4. **Build & Audit**: Enable R8 minification/obfuscation (`isMinifyEnabled = true`) in release builds and scan with `super-dev sec`.
