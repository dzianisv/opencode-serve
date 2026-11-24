# GitHub App key consumers — read-only inventory

Scope: dev-1 (`109.123.252.30`), the laptop's `~/.env.d`, and the AgentPod scripts/docs and infra docs/config. No PEM/key files were opened, no secret values were printed or written to files, and no tokens were minted or keys rotated; no Hermes CLI was run. Paths below are observations, not instructions to move the archived workspace.

Scope error: the first filtered profile scan traversed a token-cache JSON and profile cron output/pending-message files before timing out. It printed only matching pathnames and allowlisted identifiers, not their contents. Subsequent scans excluded those locations. The cache and message files should not have been opened.

## Identity warning

| Identity | App ID | Installation ID | Evidence |
|---|---:|---:|---|
| `vibesoftwareengineer` | 3012386 | Unknown | AgentPod `scripts/gh-pr-create-as-app.sh` and `scripts/gh-pr-review-as-app.sh` refer to this ID and `TEAM_GITHUB_APP_SOFTWARE_ENGINEER_PRIVATE_KEY`. |
| `agentpodsoftwareengineer` | 4995903 | 162888241 | dev-1 `.hermes/profiles/software-engineer/.env` and `AgentPod/scripts/github-app-token/config.mjs`. This is a **different App**. |
| `agentpodreviewer` | 4995920 | 162888493 | dev-1 `.hermes/profiles/reviewer/.env` and `AgentPod/scripts/github-app-token/config.mjs`. |

Do not put the 3012386 replacement into the 4995903 profile. The user-designated Bitwarden items are `OpenClawBot - TEAM_GITHUB_APP_SOFTWARE_ENGINEER_PRIVATE_KEY` and `OpenClawBot - TEAM_GITHUB_APP_REVIEWER_PRIVATE_KEY (agentpodreviewer)`; their contents and App-to-key bindings were not inspected.

## Confirmed configuration and consumers

| Location | Role / impact | Rotation action for parent |
|---|---|---|
| AgentPod `.github/workflows/deploy.yml`, deploy job | References GitHub Actions secrets `TEAM_GITHUB_APP_SOFTWARE_ENGINEER_APP_ID` and `TEAM_GITHUB_APP_SOFTWARE_ENGINEER_PRIVATE_KEY`. Both secret **names exist** in `VibeTechnologies/AgentPod`; values and downstream live state were not inspected. | Update the private-key secret if it holds the exposed 3012386 key; check the deployed destination and roll out through the existing deployment process. |
| AgentPod `scripts/gh-pr-create-as-app.sh`, `scripts/gh-pr-review-as-app.sh` | 3012386 role wrappers reference the named software-engineer key item and `scripts/github-app-token/installation-token.mjs`. | Ensure their existing key source has the replacement. Verify App identity and installation before testing the actual wrapper. |
| dev-1 `/home/engineer/.env.d/gh-app-review.env` | `GH_APP_ID=4995920`; `GH_APP_PRIVATE_KEY_PATH=/Users/engineer/.hermes/profiles/reviewer/secrets/agentpodreviewer.pem`. On dev-1 `/Users/engineer` resolves to `/home/engineer`; target exists. | Point this configuration and its actual consumers at the replacement reviewer key in the approved native location, without changing the archived workspace. |
| dev-1 `/home/engineer/.hermes/profiles/reviewer/.env`, `.hermes/github-app/reviewer.json` | Reviewer App 4995920; the profile points to `/home/engineer/.hermes/profiles/reviewer/secrets/agentpodreviewer.pem`. Old source configuration, not proof of an active service. | Do not edit the archived source. Account for this path when replacing any still-active consumer; verify the native configuration is independent of it. |
| Laptop `/Users/engineer/.env.d/gh-app-review.env` | Reviewer 4995920 points to `/Users/engineer/.hermes/profiles/reviewer/secrets/agentpodreviewer.pem`, which does **not** exist on the laptop. | Update only if the laptop reviewer tooling is intended to remain a consumer; verify its resolved path and App identity. |
| dev-1 `/home/engineer/.hermes/profiles/software-engineer/.env` | Old source configuration points to `/home/engineer/.hermes/profiles/software-engineer/secrets/agentpodsoftwareengineer.pem`, App **4995903**, not 3012386. | Leave it and its separate key alone unless the parent establishes separate authorization and impact. |

Reviewer GitHub Actions secrets `TEAM_GITHUB_APP_REVIEWER_APP_ID` and `TEAM_GITHUB_APP_REVIEWER_PRIVATE_KEY` were not present as **repository-level** secrets in the read-only listing. Organization/environment secrets and other secret names were not checked.

## Native helper fix plan

On dev-1, all 12 copies below have identical contents and call `gh api user`, which cannot validate a GitHub App installation token:

`/home/engineer/.openclaw/workspaces/{corporate-lawyer,marketing-manager,product-lead-agentpod,product-lead-vibebrowser,software-engineer,support-engineer}/skills/{github,github-auth}/scripts/gh-env.sh`

These files do not reference `github-app-token` or `gh-app-review.env`. Their presence proves a shared helper defect, not which native role has a configured key. No working reviewer native workspace helper was found in the paths checked.

Prefer the existing `AgentPod/scripts/github-app-token/installation-token.mjs`: it signs App JWTs, finds installations and mints installation tokens. Its `config.mjs` defaults point into `.hermes` and identify software-engineer as **4995903**, reviewer as **4995920**. The helper also has cache/file-writing behavior. Do not invoke it against the archived source or assume its default software-engineer identity is 3012386. Dev-1's old `.hermes/github-app/bin/{gh,git,github-app-credential}` resolve to the old `github-app.py`; do not run the old Hermes stub or depend on these wrappers for the native fix.

Minimum correction, after the parent approves implementation:

1. Configure explicit native key paths, expected App ID/slug and installation ID per role. Extend or parameterize the existing helper minimally; do not silently substitute the 4995903 profile for 3012386. Resolve paths independently of `.hermes`; keep token caches outside the archive.
2. With an App JWT, `GET /app` and fail closed unless both ID and slug match the configured role. Check the selected installation belongs to that App using App-authenticated installation metadata.
3. Mint a short-lived installation token through the normal installation access-token endpoint. With that token, use `GET /installation/repositories` to check repository access. Never use `/user` or a personal GitHub login as role-identity proof.
4. Wire both helper copies in each affected native workspace to the shared corrected path; preserve their existing shell contract and prevent token/key output. Cover wrong ID/slug, wrong installation, unavailable key, denied repository and expired token. Avoid claiming all six roles have the same App.

## Verification and remaining unknowns

- **Read-only checks available now:** inspect config variable names, path resolution/existence, GitHub Actions secret *names*, and native helper source. Check actual service environment references and deployment status without printing secret values. `kubectl` current context was `openclaw-aks`, but read-only deployment listing failed; no live Kubernetes consumer was established.
- **After parent rotates:** parent can prove each replacement via App-JWT `GET /app`, installation metadata, ephemeral token mint and `GET /installation/repositories`, then test each intended role's real path without printing tokens. Minting is not a read-only operation and was not performed here. Verify the old keys are revoked separately.
- The actual 3012386 installation ID and the currently deployed source of its key remain unknown. Workflow references and repository secret names do not prove a live deployment consumed that secret.
- The native reviewer key binding, any service restart requirements, GitHub organization/environment secrets, Secrets Manager mappings, other CI consumers and other fleet nodes are not established by the inspected references. No other fleet host was accessed.
- The reviewer key on dev-1 exists at the old source path; its contents and whether it matches the exposed vault item were not checked. The 4995903 key is distinct by configuration, not cryptographically verified.
