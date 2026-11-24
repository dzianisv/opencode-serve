# Native GitHub App helper — installed, live proof pending

**Status:** The helper and 13 native shell copies are installed on dev-1. The existing 12 copies and two edited instruction files were backed up. No real keys were read, no GitHub requests or token mints were made, and no services were restarted. Tests generated and read a disposable fixture key. Live App identity and repository access remain unverified by this worker.

## Staged files

- `github-app-native/native-github-app.mjs`: native Node helper, based narrowly on the existing AgentPod JWT/request implementation; no dependency installation or `.hermes` paths.
- `github-app-native/gh-env.sh`: replacement for each of the 12 native skill copies. It binds a software-engineer/reviewer workspace to its own role; other workspaces retain personal reads when no role is requested. A bot login claim alone never grants role authentication.
- `github-app-native/native-github-app.test.mjs`: fixture-only tests; generated test keys and mock API responses are not production evidence.

Identity map, independent of browser filenames:

| Role | App ID | Slug | Installation ID | Native key path on dev-1 |
|---|---:|---|---:|---|
| software-engineer | 4995903 | `agentpodsoftwareengineer` | 162888241 | `/home/engineer/.config/openclaw/github-apps/software-engineer/private-key.pem` |
| reviewer | 4995920 | `agentpodreviewer` | 162888493 | `/home/engineer/.config/openclaw/github-apps/reviewer/private-key.pem` |
| vibesoftwareengineer | 3012386 | `vibesoftwareengineer` | Discover from authenticated App metadata | `/home/engineer/.config/openclaw/github-apps/vibesoftwareengineer/private-key.pem`, only if this local consumer is needed |

The parent reports the unchanged 4995903 key was installed at the first path, owner-only mode `0600`, with public SHA-256 hex fingerprint `36eeae249f45309609c399ce24134ed218f5e8a8993945764086bac9b3fee751`. This worker did not read the key or verify that claim. Keys for the other two roles must be the replacements; do not use the old exposed keys.

## Installation and backup receipts

Installed `/home/engineer/.config/openclaw/github-apps/native-github-app.mjs` and these 12 existing shell files:

`/home/engineer/.openclaw/workspaces/{corporate-lawyer,marketing-manager,product-lead-agentpod,product-lead-vibebrowser,software-engineer,support-engineer}/skills/{github,github-auth}/scripts/gh-env.sh`

The new reviewer binding is `/home/engineer/.openclaw/workspaces/reviewer/skills/github-auth/scripts/gh-env.sh`. The reviewer's existing `AGENTS.md` and software-engineer's existing `skills/github-auth/SKILL.md` received narrow identity corrections.

- Original 12 shell files: SHA-256 `1076c353f4e7d25da9d85b9e51616dadcb1e8fd138bf277d87082967c91bd98a`, mode `0755`, owner UID `1002`.
- Installed 13 shell files: SHA-256 `94f5f5510575fd54e2613a8c3b3c1cbbee9671963d46789f2532fded17157446`, mode `0755`.
- Installed Node helper: SHA-256 `baebcbcc9b478ca2eca658452e0824e37ad23ca03c2cf3b977857bb7e6ba8c59`.
- Software-engineer skill before/after: `c61967799d9eaa2609b0ae5ea39238d2e0b8f5e1573d1856142b2aa6afb697cb` / `43017d0ca44cb79f4c319980afc0d7424f5d5caaf13cc5c8e19e98fbfbd5d31c`.
- Reviewer instructions before/after: `64d5729c6f8bc7155fdd1c90ab374ac3fd580a14e088f0c24931d9fd1d5f54cf` / `cf88948a5f1ee87cd09a61f560510e5f3a06629168ed0559034147f2206e522c`.
- Backup root: `/home/engineer/.local/state/github-app-auth.ODn00gxX/backup`. Full machine-readable receipts: `/home/engineer/.local/state/github-app-auth.ODn00gxX/receipt.json`. Fourteen original files have `0600` backups; all 40 backup directories are `0700`. An initial audit found some intermediate directories too permissive; they were restricted and the full audit passed.

The helper checks the key is a regular non-symlink file owned by the process user at exactly `0600`. It authenticates App JWT `GET /app` against fixed ID and slug, and App-authenticated installation metadata against ID, App ID, organization and non-suspended status. The 3012386 installation is discovered and rechecked against `VibeTechnologies`; no caller override is accepted. Token caches are bound to the App ID, installation ID and public-key fingerprint under `~/.cache/openclaw/github-apps/<role>/`, with `0700` role directory and `0600` cache. Every reuse rechecks App and installation; entries within five minutes of expiry are replaced. Optional repository checks use the installation token's `GET /installation/repositories`.

## Parent verification after installation

Commands below are for dev-1 as `engineer`. Metadata-only verification does not mint an installation token; it does make App-authenticated GitHub GET requests. No ambient personal token is used. The fingerprint is SHA-256 over DER SubjectPublicKeyInfo, base64 without padding, with `SHA256:` prefix.

```bash
"$HOME/.openclaw/tools/node-26.7.0-linux-x64/bin/node" "$HOME/.config/openclaw/github-apps/native-github-app.mjs" software-engineer \
  --fingerprint 'SHA256:Nu6uJJ9FMJYJw5nOJBNO0hj16KiZOUV2QIa6ybP+51E'
```

Expected metadata: `appId` 4995903, slug `agentpodsoftwareengineer`, installation 162888241, account `VibeTechnologies`, and the supplied fingerprint. The remote GitHub response is the identity proof; the installed path and old profile are not.

After the replacement reviewer key is installed, run the same command with role `reviewer` and its independently verified new public fingerprint. Expect App 4995920, slug `agentpodreviewer`, installation 162888493. For 3012386, use role `vibesoftwareengineer` and its new verified fingerprint only if a local consumer is needed; the output reports the authenticated discovered installation ID. No arbitrary installation-ID override is implemented.

Only when a token is needed, explicitly mint/capture it without printing it. `--repo` checks access before returning. This creates or reuses an installation token and writes the private cache:

```bash
set +x
if GH_TOKEN="$("$HOME/.openclaw/tools/node-26.7.0-linux-x64/bin/node" "$HOME/.config/openclaw/github-apps/native-github-app.mjs" software-engineer \
  --fingerprint 'SHA256:Nu6uJJ9FMJYJw5nOJBNO0hj16KiZOUV2QIa6ybP+51E' \
  --mint --repo VibeTechnologies/AgentPod)"; then
  printf '%s\n' 'Installation token and repository access verified'
else
  printf '%s\n' 'Installation token verification failed' >&2
fi
unset GH_TOKEN
```

Sourcing an installed role-bound `gh-env.sh` captures the token in `GH_TOKEN` and `GITHUB_TOKEN`, sets `GH_USER` to the verified App-derived bot login, and never prints the token. If `OPENCLAW_GITHUB_EXPECTED_LOGIN` or `GITHUB_ACTOR_EXPECTED_LOGIN` is set, it must equal that fixed login. Keep shell tracing disabled around authentication and avoid printing the variables. No fallback to personal auth occurs for a role failure.

## Existing 3012386 deployment path

AgentPod `.github/workflows/deploy.yml` `deploy` job, **Sync bot secrets** step (lines 1092–1144), uses `CONTROLPLANE_KUBECONFIG` and patches `default/openclaw-bot-secret` `stringData.TEAM_GITHUB_APP_SOFTWARE_ENGINEER_{APP_ID,PRIVATE_KEY}` from the same-named GitHub Actions secrets. Its later **Deploy bot** step targets the control-plane `openclaw-bot` deployment. Parent must update the existing repository key secret and the actual control-plane secret/consumer through its authorized deployment process, then verify the running consumer picked it up; updating GitHub Actions alone does not change a running pod. No new workflow or product PR is needed for that existing mechanism. The workflow is release-tag/authorized-dispatch gated; Actions availability and the live cluster were not verified here.

## Fixture evidence

On dev-1, `NATIVE_GH_ENV_FIXTURE_SOURCE=/home/engineer/.openclaw/workspaces/reviewer/skills/github-auth/scripts/gh-env.sh /home/engineer/.openclaw/tools/node-26.7.0-linux-x64/bin/node --test /home/engineer/.local/state/github-app-auth.ODn00gxX/native-github-app.installed.test.mjs` — **13 passed, 0 failed**. Covers role separation, App ID/slug, installation ID/App/account/suspension, missing/unsafe fixture key, fixture signature mismatch, 3012386 discovery, wrong repository, expired/wrong-key cache, shell token redaction, personal reads and relative-path bindings for software-engineer and reviewer. `node --check` and `bash -n` passed; 16 installed-file and 14 backup hash/mode checks returned zero errors. These are mocked/fixture checks only; no live authentication is proven.
