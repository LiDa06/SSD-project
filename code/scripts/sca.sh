#!/usr/bin/env bash
set -euo pipefail

report=.rbpo-reports/supply
mkdir -p "$report" "$SCAN_TEMP/deps"
docker run --rm "$IMAGE_TAG" python -c 'from importlib.metadata import distributions; print("\n".join(sorted("%s==%s" % (d.metadata["Name"], d.version) for d in distributions())))' \
  > "$report/requirements.txt"
cp "$report/requirements.txt" "$SCAN_TEMP/deps/requirements.txt"
docker run --rm -v "$SCAN_TEMP/deps:/deps:ro" -v "$SCAN_TEMP/cache:/root/.cache/trivy" "$TRIVY_IMAGE" \
  fs --skip-db-update --list-all-pkgs --scanners vuln --format json /deps > "$report/sca.json"
