#!/usr/bin/env bash
set -euo pipefail
lab_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cd "$lab_root"
LAB_ARCH=$(python3 run/lab_arch.py)
export LAB_ARCH
export PATH="$lab_root/.tools/linux:$PATH"
export KUBECONFIG="$lab_root/.state/kubeconfig"
mkdir -p .state evidence
if ! kind get clusters | grep -qx tractus-discovery; then
  bash run/create-cluster.sh
fi
kubectl --context kind-tractus-discovery get nodes
bash run/install-ingress.sh
helm template umbrella upstream/tractus-x-umbrella/charts/umbrella \
  -n tractus-discovery \
  -f upstream/tractus-x-umbrella/charts/umbrella/values-adopter-decentralized-identityhub.yaml \
  -f deploy/discovery-values.yaml > .state/rendered.yaml
python3 run/configure-dns.py
bash run/install-services.sh
kubectl --context kind-tractus-discovery -n tractus-discovery wait \
  --for=condition=Ready pod --selector='!job-name' --timeout=300s
python3 run/seed-discovery-accounts.py
python3 run/seed-credentials.py
python3 run/seed-services.py
python3 run/verify.py
python3 run/record-runtime.py
