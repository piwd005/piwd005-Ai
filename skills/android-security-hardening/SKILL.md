---
name: android-security-hardening
description: "Principal Android AppSec & OWASP MASVS Hardening: EncryptedSharedPreferences/Keystore, Network Security Config (no cleartext), ProGuard/R8, WebView isolation, exported component locks, and zero hardcoded secrets. Use when hardening Android storage, network config, WebViews, or ProGuard."
---

# Android Security Hardening (OWASP MASVS Standard)

## 1. Secure Storage & Secrets (MASVS-STORAGE)
- Never store tokens, session IDs, or PII in plain `SharedPreferences`, unencrypted SQLite, `MODE_WORLD_READABLE`/`MODE_WORLD_WRITEABLE`, or external storage.
- Store auth tokens via Android Keystore-backed `EncryptedSharedPreferences` (`MasterKey.KeyScheme.AES256_GCM`) or Tink AEAD encrypted Proto DataStore.
- Never hardcode API keys, OAuth client secrets, or signing passwords in `BuildConfig`, `strings.xml`, or Kotlin constants; fetch short-lived tokens from your backend after user/app attestation.
- Clear sensitive caches on logout and disable cloud auto-backup (`android:allowBackup="false"` or explicit `dataExtractionRules` excluding secret stores).

## 2. Network & TLS Integrity (MASVS-NETWORK)
- Set `android:usesCleartextTraffic="false"` in `AndroidManifest.xml` and enforce a strict `res/xml/network_security_config.xml` (`cleartextTrafficPermitted="false"`).
- NEVER implement empty `X509TrustManager.checkServerTrusted()` or `ALLOW_ALL_HOSTNAME_VERIFIER` — even in staging flavors, inject debug CAs via `<debug-overrides>` in `network_security_config.xml`.
- Add `<pin-set>` certificate pins (primary + backup pin) for high-sensitivity APIs.

## 3. WebView & IPC Isolation (MASVS-PLATFORM)
- In `WebView`: keep `allowFileAccess = false`, `allowContentAccess = false`, `setJavaScriptEnabled(false)` unless strictly needed, validate `shouldOverrideUrlLoading` against an explicit HTTPS origin allowlist, and NEVER attach `@JavascriptInterface` on pages loading untrusted origins.
- Set `android:exported="false"` explicitly on internal Activities, Services, BroadcastReceivers, and ContentProviders; validate all incoming `Intent` extras/URIs and use `FileProvider` instead of `file://` URIs.
- Enable R8 shrinking/obfuscation (`isMinifyEnabled = true`, `isShrinkResources = true`) and set `android:debuggable="false"` in release builds.
- Audit with `super-dev sec .` before every release build.
