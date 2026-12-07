#!/usr/bin/env bash
set -euo pipefail

report=.rbpo-reports/secrets
mkdir -p "$report"
git rev-parse HEAD > "$report/commit.txt"
git for-each-ref --format='%(objectname) %(refname)' > "$report/refs.txt"
git rev-parse --is-shallow-repository > "$report/shallow.txt"
test "$(cat "$report/shallow.txt")" = false

image="${GITLEAKS_IMAGE:-ghcr.io/gitleaks/gitleaks:v8.30.1@sha256:c00b6bd0aeb3071cbcb79009cb16a60dd9e0a7c60e2be9ab65d25e6bc8abbb7f}"
docker run --rm "$image" version > "$report/tool.txt"
docker image inspect "$image" --format '{{.Id}}' >> "$report/tool.txt"

temp="$(mktemp -d)"
trap 'rm -f -- "$temp/report.json" "$temp/tool.log"; rmdir -- "$temp"' EXIT
code=0
docker run --rm --network none --user "$(id -u):$(id -g)" \
  -e GIT_CONFIG_COUNT=1 -e GIT_CONFIG_KEY_0=safe.directory -e GIT_CONFIG_VALUE_0=/repo \
  -v "$PWD:/repo:ro" -v "$temp:/out" "$image" \
  git --redact=100 --exit-code 23 --report-format json --report-path /out/report.json \
  --log-opts="--all" /repo > "$temp/tool.log" 2>&1 || code=$?
echo "$code" > "$report/exit-code.txt"
python code/scripts/secret_metadata.py "$temp/report.json" "$report/findings.json" "$code"
