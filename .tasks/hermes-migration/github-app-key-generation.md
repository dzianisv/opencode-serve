# GitHub App replacements generated and verified — 2026-11-16

**Generation scope complete. Rotation is not complete: the parent must update Bitwarden and consumers, verify authentication, then revoke the old keys. No keys were revoked here.**

## Identity and public fingerprint evidence

Both App IDs, slugs, and old-card fingerprints were verified in live GitHub settings before either generation. Each App went from exactly one key to exactly two, with exactly one UI generation action per App. Both downloaded keys passed local OpenSSL validation; each derived public fingerprint matches its new GitHub key card.

| Role | Verified App ID / slug | New public SHA-256 fingerprint | Old card retained | New card |
|---|---|---|---|---|
| Engineer | `3012386` / `vibesoftwareengineer` | `rU/JlLHgS/kV7Ff+3Nf6HrTY4YUe5dqFqycDPbRrwms=` | `#integration-key-2483569` | `#integration-key-5370738` |
| Reviewer | `4995920` / `agentpodreviewer` | `YC4WHLl4pOG86Dlj5RkoRy19OtjHLJSLd7J6+B7La0s=` | `#integration-key-4610717` | `#integration-key-5370727` |

Settings URLs:

- `https://github.com/organizations/VibeTechnologies/settings/apps/vibesoftwareengineer/key_pairs`
- `https://github.com/organizations/VibeTechnologies/settings/apps/agentpodreviewer/key_pairs`

The exact old-card delete form paths and both old/new public fingerprints are retained in private metadata. Re-check card fingerprints before any later revocation.

## Secure local handoff

Private directory: `/Users/engineer/.local/state/hermes-migration-app-key-rotation-20261116/` (mode `0700`).

| File | Mode | Validation |
|---|---|---|
| `software-engineer-new-key.pem` | `0600` | Nonempty, OpenSSL valid, UI fingerprint matched |
| `reviewer-new-key.pem` | `0600` | Nonempty, OpenSSL valid, UI fingerprint matched |
| `new-key-metadata.json` | `0600` | Status, paths, verified identities, public fingerprints, exact card locators |

The download watcher moved each completed browser download immediately into the private directory, refused overwrite, captured all browser-click and OpenSSL output internally, and emitted only sanitized status/public fingerprints. PEM contents were never fetched or evaluated through the browser, printed, transported, or written into this report.

Commands run:

```text
VibeBrowser CLI status: relayConnected=true, extensionConnected=true, extensionResponsive=true
python3 .tasks/hermes-migration/secure-app-key-download.py reviewer A34
  download_secured=true; generation_must_not_be_repeated=true
python3 .tasks/hermes-migration/secure-app-key-download.py software-engineer A34
  download_secured=true; generation_must_not_be_repeated=true
openssl pkey -in <private-path> -check -noout
openssl pkey -in <private-path> -pubout -outform DER
  Captured internally; SHA-256 of public DER matched the corresponding live GitHub card.
```

No vault edits, deployment, SSH, key transport, account changes, App creation, permission changes, or old-key deletion were performed. Replacement consumer authentication remains **NOT VERIFIED** in this subagent's scope.

## Browser/authentication evidence

- One background task tab: `1033244865`. No pre-existing user tab was navigated or closed by this subagent; all subsequent browser commands explicitly targeted the task tab. The final read-only inventory listed six of the original seven user tabs; one was no longer listed without any close command from this subagent. Task tab remains available for the parent's later revocation.
- An initial GitHub **Confirm access** / sudo-mode challenge blocked settings. On resumption, a fresh snapshot showed authenticated settings; this subagent submitted no password or MFA code. A single-field vault username lookup was captured internally and confirmed a match to the logged-in account.
- Earlier chrome-use failure (proxy PID `27442`) is retained as historical evidence only. VibeBrowser worked without restarting a proxy, browser, or profile.

## Additional credential exposure requiring parent action

A general-settings snapshot exposed a token embedded in the engineer App's webhook URL to this session transcript. Its value is intentionally not repeated or retained in metadata. The parent must rotate/invalidate that token and update its consumer as part of the credential remediation. Later reads were restricted to App identity and public key-card metadata.
