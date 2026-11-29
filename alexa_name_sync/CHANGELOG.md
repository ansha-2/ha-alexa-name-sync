# Changelog

## 0.1.1

- Fix login when browser/WebView omits Origin or sends an opaque origin.
- Keep mandatory CSRF and administrator/peer checks; reject conflicting origins.
- Validate browser-provided callback origin; preserve same-origin native form checks.
- Prepare repository installation and HA Store version updates.

## 0.1.0

- First local-install pilot: Ingress UI, dedicated Amazon login, ordered HA aliases.
- Explicit stable bindings, preview, automatic event reconciliation and drift guard.
- Private durable mutation journal, identity/group read-back and guarded rollback.
- Fixed amd64 dependency hashes and base digest; no published host ports.
