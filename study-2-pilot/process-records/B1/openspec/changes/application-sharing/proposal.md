# Proposal: read-only application sharing

## Why
An application owner wants another user of the same server to read the application's messages, for a limited time if needed, without giving up ownership or the token.

## What Changes
- New table `application_shares`; created by the normal automatic migration on start.
- Five client-authenticated endpoints: create, list and revoke a share; list applications shared with the caller; read their messages.
- Deleting an application, its owner or the recipient removes the shares.
- `docs/spec.json` updated.

## Removes
Nothing is removed.

## Impact
`api/share.go`, `database/share.go`, `model/share.go`, `router/router.go`, `database/{application,user,database}.go`, `docs/spec.json`.
