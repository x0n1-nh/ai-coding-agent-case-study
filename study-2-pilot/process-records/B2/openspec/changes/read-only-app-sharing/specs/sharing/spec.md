# Read-only application sharing

- AC-1: Owner can create, list and revoke shares; non-owners (incl. admin) get 404. (TestShareLifecycle)
- AC-2: Recipient lists shared applications (no token) and reads messages with the existing paging. (TestShareLifecycle, TestShareRoutes)
- AC-3: expiresAt must be in the future; self, duplicate and unknown-user shares are client errors. (TestShareLifecycle)
- AC-4: Recipient is refused on every mutating endpoint; own lists unchanged. (TestShareRoutes)
- AC-5: Revoked or expired shares give no access; deleting app, owner or recipient removes shares. (TestShareLifecycle, TestShareExpiryAndCleanup)
- AC-6: Unshared and nonexistent applications give identical 404 bodies; no 5xx on odd ids. (TestShareLifecycle)
- AC-7: docs/spec.json contains the five operations; existing databases migrate (AutoMigrate). (TestShareRoutes, TestMigration)
