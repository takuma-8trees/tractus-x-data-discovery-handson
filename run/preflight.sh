#!/usr/bin/env bash
set -euo pipefail
for tool in docker kind kubectl helm git python3 timeout; do
  command -v "$tool" >/dev/null || { echo "Missing command: $tool" >&2; exit 1; }
done
echo "Architecture: $(uname -m)"
timeout 20s docker info --format 'Docker {{.ServerVersion}}; CPUs {{.NCPU}}; memory bytes {{.MemTotal}}'
kind version
kubectl version --client=true
helm version --short
echo 'Existing clusters (read-only):'
timeout 20s kind get clusters
echo 'Preflight complete; no cluster was created or modified.'
