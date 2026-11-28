#!/usr/bin/env bash
set -euo pipefail
lab_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
for tool in docker kind kubectl helm git python3 timeout; do
  command -v "$tool" >/dev/null || { echo "Missing command: $tool" >&2; exit 1; }
done
lab_arch=$(python3 "$lab_root/run/lab_arch.py")
echo "Deployment architecture: $lab_arch"
timeout 20s docker info --format 'Docker {{.ServerVersion}}; CPUs {{.NCPU}}; memory bytes {{.MemTotal}}'
kind version
kubectl version --client=true
helm version --short
echo 'Existing clusters (read-only):'
timeout 20s kind get clusters
echo 'Preflight complete; no cluster was created or modified.'
