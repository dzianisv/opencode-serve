#!/usr/bin/env bash
# Source this file. Role-bound App tokens are captured, never printed.
case $- in *x*) _gh_restore_xtrace=1; set +x ;; *) _gh_restore_xtrace=0 ;; esac
GH_AUTH_METHOD=none
GH_USER=
GH_OWNER=
GH_REPO=
GH_OWNER_REPO=
_gh_remote=$(git remote get-url origin 2>/dev/null || :)
case "$_gh_remote" in
  https://github.com/*|git@github.com:*)
    GH_OWNER_REPO=$(printf '%s' "$_gh_remote" | sed -E 's|.*github\.com[:/]||; s|\.git$||')
    GH_OWNER=${GH_OWNER_REPO%%/*}; GH_REPO=${GH_OWNER_REPO#*/} ;;
esac
unset _gh_remote

_gh_source=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" 2>/dev/null && pwd -P)/${BASH_SOURCE[0]##*/}
_gh_home=$(cd -- "$HOME" 2>/dev/null && pwd -P)
_gh_workspace=
case "$_gh_source" in
  "$_gh_home"/.openclaw/workspaces/*/skills/*)
    _gh_workspace=${_gh_source#"$_gh_home"/.openclaw/workspaces/}
    _gh_workspace=${_gh_workspace%%/*} ;;
esac
_gh_role=${OPENCLAW_GITHUB_APP_ROLE:-}
case "$_gh_workspace" in
  software-engineer|reviewer)
    if [ -n "$_gh_role" ] && [ "$_gh_role" != "$_gh_workspace" ]; then _gh_role=invalid; else _gh_role=$_gh_workspace; fi ;;
  ?*) [ -z "$_gh_role" ] || _gh_role=invalid ;;
esac

if [ -n "$_gh_role" ]; then
  GH_TOKEN= GITHUB_TOKEN=
  case "$_gh_role" in
    software-engineer) _gh_bot='agentpodsoftwareengineer[bot]' ;;
    reviewer) _gh_bot='agentpodreviewer[bot]' ;;
    *) _gh_bot= ;;
  esac
  if [ -n "$_gh_bot" ] &&
     { [ -z "${OPENCLAW_GITHUB_EXPECTED_LOGIN:-}" ] || [ "$OPENCLAW_GITHUB_EXPECTED_LOGIN" = "$_gh_bot" ]; } &&
     { [ -z "${GITHUB_ACTOR_EXPECTED_LOGIN:-}" ] || [ "$GITHUB_ACTOR_EXPECTED_LOGIN" = "$_gh_bot" ]; }; then
    _gh_helper="$HOME/.config/openclaw/github-apps/native-github-app.mjs"
    if [ -n "$GH_OWNER_REPO" ]; then
      GH_TOKEN=$(node "$_gh_helper" "$_gh_role" --mint --repo "$GH_OWNER_REPO") || GH_TOKEN=
    else
      GH_TOKEN=$(node "$_gh_helper" "$_gh_role" --mint) || GH_TOKEN=
    fi
    if [ -n "$GH_TOKEN" ]; then
      GITHUB_TOKEN=$GH_TOKEN; GH_USER=$_gh_bot
      if command -v gh >/dev/null 2>&1; then GH_AUTH_METHOD=gh; else GH_AUTH_METHOD=curl; fi
    fi
  fi
else
  # No role requested: preserve personal read access, but never infer an App
  # identity from an ambient token or a caller-supplied bot login.
  case "${OPENCLAW_GITHUB_EXPECTED_LOGIN:-}${GITHUB_ACTOR_EXPECTED_LOGIN:-}" in
    *'[bot]'*) GH_TOKEN= GITHUB_TOKEN= ;;
    *)
      if command -v gh >/dev/null 2>&1 && gh auth status >/dev/null 2>&1; then
        GH_USER=$(gh api user --jq .login 2>/dev/null || :)
        [ -z "$GH_USER" ] || GH_AUTH_METHOD=gh
      elif [ -n "${GITHUB_TOKEN:-}" ]; then
        GH_USER=$(python3 -c 'import json,os,urllib.request; r=urllib.request.Request("https://api.github.com/user",headers={"Authorization":"Bearer "+os.environ["GITHUB_TOKEN"],"User-Agent":"openclaw-native"}); print(json.load(urllib.request.urlopen(r,timeout=15)).get("login", ""))' 2>/dev/null || :)
        [ -z "$GH_USER" ] || GH_AUTH_METHOD=curl
      fi
      if { [ -n "${OPENCLAW_GITHUB_EXPECTED_LOGIN:-}" ] && [ "$GH_USER" != "$OPENCLAW_GITHUB_EXPECTED_LOGIN" ]; } ||
         { [ -n "${GITHUB_ACTOR_EXPECTED_LOGIN:-}" ] && [ "$GH_USER" != "$GITHUB_ACTOR_EXPECTED_LOGIN" ]; }; then GH_AUTH_METHOD=none; GH_USER=; fi ;;
  esac
fi

unset _gh_source _gh_home _gh_workspace _gh_role _gh_bot _gh_helper
if [ "$GH_AUTH_METHOD" = none ]; then GH_TOKEN= GITHUB_TOKEN=; fi
export GH_AUTH_METHOD GH_TOKEN GITHUB_TOKEN GH_USER GH_OWNER GH_REPO GH_OWNER_REPO
printf 'GitHub Auth: %s\n' "$GH_AUTH_METHOD"
[ -z "$GH_USER" ] || printf 'User: %s\n' "$GH_USER"
[ -z "$GH_OWNER_REPO" ] || printf 'Repo: %s\n' "$GH_OWNER_REPO"
if [ "$_gh_restore_xtrace" = 1 ]; then unset _gh_restore_xtrace; set -x; else unset _gh_restore_xtrace; fi
[ "$GH_AUTH_METHOD" != none ] || { return 1 2>/dev/null || exit 1; }
