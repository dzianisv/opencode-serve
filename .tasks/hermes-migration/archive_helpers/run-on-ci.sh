#!/bin/bash
set -euo pipefail
dir="$(cd "$(dirname "$0")" && pwd)"
mode="${1:---ci}"
case "$mode" in --ci|--ci-preflight|--ci-self-test|--ci-board-delta) ;; *) echo 'Use --ci, --ci-preflight, --ci-self-test or --ci-board-delta' >&2; exit 2;; esac
hosts="$(ssh-keygen -F 109.123.252.30 -f "$HOME/.ssh/known_hosts" | awk '!/^#/')"
if [[ -z "$hosts" ]]; then echo 'Pinned source address missing from laptop known_hosts' >&2; exit 1; fi
hosts64="$(printf '%s\n' "$hosts" | openssl base64 -A)"
recipient64="$(openssl base64 -A < "$HOME/.ssh/id_ed25519.pub")"
# Do not touch the user's existing agent; this one and its 90-minute key expire.
eval "$(ssh-agent -s)" >/dev/null
trap 'ssh-agent -k >/dev/null 2>&1 || true' EXIT
ssh-add -t 90m "$HOME/.ssh/id_ed25519" >/dev/null
ssh -A -o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=15 -o ServerAliveInterval=15 -o ServerAliveCountMax=12 root@169.58.222.249 \
  "HERMES_RECIPIENT_B64=$recipient64 HERMES_HOSTS_B64=$hosts64 nice -n 10 python3 - $mode" \
  < "$dir/hermes_archive.py"
