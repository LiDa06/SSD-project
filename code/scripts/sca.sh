#!/usr/bin/env bash
set -euo pipefail

report=.rbpo-reports/supply
mkdir -p "$report"
docker run --rm "$IMAGE_TAG" python -m pip freeze --local --all > "$report/requirements.txt"
mkdir -p "$SCAN_TEMP/deps"
cp "$report/requirements.txt" "$SCAN_TEMP/deps/requirements.txt"
docker run --rm -v "$SCAN_TEMP/deps:/deps:ro" "$TRIVY_IMAGE" \
  fs --list-all-pkgs --scanners vuln --format json /deps > "$report/sca.json"
