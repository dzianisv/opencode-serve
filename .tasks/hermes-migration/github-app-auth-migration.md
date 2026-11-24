# GitHub App auth migration — stopped: exposed private keys

**Security incident:** The existing software-engineer and reviewer GitHub App private keys were exposed in this session's tool output during an attempted Bitwarden-to-server transfer. Treat both keys as compromised. The values are not repeated in this report.

## Scope and evidence

- Bitwarden items: `OpenClawBot - TEAM_GITHUB_APP_SOFTWARE_ENGINEER_PRIVATE_KEY` and `OpenClawBot - TEAM_GITHUB_APP_REVIEWER_PRIVATE_KEY (agentpodreviewer)`.
- Candidate App IDs from existing configuration: software engineer `3012386`; reviewer `4995920`. The keys were not independently matched to GitHub App metadata in this unit, so these are candidates, not verified identity proofs.
- The transfer combined a pipe carrying a PEM with a remote `bash -s` script. The remote shell interpreted the PEM as shell input and printed its lines in errors. Both PEMs must be considered fully exposed.
- The private native directories `/home/engineer/.config/openclaw/github-apps/{software-engineer,reviewer}` were created. Read-only metadata inspection found neither `private-key.pem` nor staging files in either directory. No native key mirror was installed.
- The source wrapper paths inspected for software-engineer were absent. No source file was written or chmodded. No GitHub App metadata check, installation token mint, GitHub write, service restart, Slack action, or author/reviewer verification was performed.
- Native auth helpers, credentials and the existing 73-file instruction audit were not modified by this unit. Their previous GitHub App installation-token handling remains blocked.

## Required containment

Revoke the two exposed GitHub App private keys and rotate them, then update Bitwarden and the native mirrors before testing app identity or minting installation tokens. Existing tokens issued under an exposed key may remain usable until they expire or are separately revoked; check GitHub's controls and current state.

The parent constrained this worker unit to migration rather than rotation; this was not an explicit user prohibition. Because replacing these App keys may affect other services, request scoped authorization before revoking keys or creating replacements. Until then, do not use either exposed key and do not claim the authentication migration is complete.
