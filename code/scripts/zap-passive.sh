#!/usr/bin/env bash
set -euo pipefail

report=.rbpo-reports/supply
mkdir -p "$report"
export ZAP_API_KEY
ZAP_API_KEY="$(python -c 'from secrets import token_urlsafe; print(token_urlsafe(32))')"
image=ghcr.io/zaproxy/zaproxy:2.17.1@sha256:d0fa70b1d435b883ed66ab97f8b50a5406dc75e9fbaeef80a8884293c8f9437c

zap="$(docker run --rm --detach --network "${ZAP_NETWORK:?Set the local Compose network}" \
  --publish 127.0.0.1:18090:18090 \
  "$image" zap.sh -daemon -host 0.0.0.0 -port 18090 \
  -config "api.key=$ZAP_API_KEY" -config 'api.addrs.addr.name=.*' \
  -config api.addrs.addr.regex=true -config autoupdate.checkOnStart=false)"
trap 'docker stop "$zap" >/dev/null' EXIT
docker image inspect "$image" --format '{{.Id}}' > "$report/zap-image.txt"
python code/scripts/zap_passive.py > "$report/zap.json"
