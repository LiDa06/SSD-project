#!/usr/bin/env bash
set -euo pipefail

report=.rbpo-reports/supply
mkdir -p "$report"
docker run --rm -v "$SCAN_TEMP:/input:ro" "$TRIVY_IMAGE" \
  image --input /input/image.tar --scanners vuln --format json > "$report/image.json"
