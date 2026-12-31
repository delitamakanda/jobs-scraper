#!/usr/bin/env bash
# Filet de sécurité du polling planifié de `agent-implement.yml`.
#
# Un ticket resté en `agent:working` alors qu'aucun run `agent-implement` n'est
# actif (runner tué sans exécuter les étapes `always()`/`cancelled()`) bloquerait
# toute la file : on le passe en `agent:blocked` avec un commentaire explicatif.
#
# Règles de sécurité :
#   - si un autre run `agent-implement` est en cours ou en file, on ne touche à rien
#     (le ticket `agent:working` peut appartenir à ce run) ;
#   - seuls les tickets dont la dernière mise à jour est plus ancienne que le seuil
#     (STALE_MINUTES, défaut 90 min, > timeout de 60 min du job) sont concernés.
#
# Variables : GH_TOKEN, GITHUB_REPOSITORY, GITHUB_RUN_ID (fournies par GitHub Actions),
#             STALE_MINUTES (optionnel).
set -euo pipefail

R="${GITHUB_REPOSITORY:?GITHUB_REPOSITORY manquant}"
CURRENT_RUN="${GITHUB_RUN_ID:?GITHUB_RUN_ID manquant}"
THRESHOLD_MIN="${STALE_MINUTES:-90}"

# Runs `agent-implement` actifs, hors run courant.
others=""
for status in in_progress queued; do
  ids=$(gh api "repos/$R/actions/workflows/agent-implement.yml/runs?status=$status&per_page=100" \
    --jq '.workflow_runs[].id')
  others="$others$ids"$'\n'
done
others=$(printf '%s' "$others" | grep -v -x "$CURRENT_RUN" | grep -v '^$' || true)

if [ -n "$others" ]; then
  echo "Run(s) agent-implement actif(s) ou en file : aucun nettoyage."
  exit 0
fi

cutoff=$(date -u -d "-${THRESHOLD_MIN} minutes" +%s)

gh api "repos/$R/issues?labels=agent%3Aworking&state=open&per_page=100" \
  --jq '.[] | select(.pull_request | not) | "\(.number) \(.updated_at)"' |
while read -r number updated; do
  [ -n "$number" ] || continue
  updated_ts=$(date -u -d "$updated" +%s)
  if [ "$updated_ts" -ge "$cutoff" ]; then
    echo "Ticket #$number récent (mis à jour $updated) : laissé en place."
    continue
  fi
  echo "Ticket #$number périmé (mis à jour $updated) : passage en agent:blocked."
  gh issue edit "$number" --remove-label agent:working --add-label agent:blocked
  gh issue comment "$number" --body "<!-- agent-status -->
⚠️ Ticket resté en \`agent:working\` sans run d’implémentation actif (dernière mise à jour : $updated). Remis en \`agent:blocked\` par le polling planifié. Repose \`agent:ready\` pour le relancer."
done
