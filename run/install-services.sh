#!/usr/bin/env bash
set -euo pipefail
lab_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cd "$lab_root"
LAB_ARCH=$(python3 run/lab_arch.py)
export LAB_ARCH
export PATH="$lab_root/.tools/linux:$PATH"
export KUBECONFIG="$lab_root/.state/kubeconfig"
kubectl --context kind-tractus-discovery get nodes
node_arch=$(kubectl --context kind-tractus-discovery get nodes -o jsonpath='{.items[*].status.nodeInfo.architecture}')
[[ $node_arch == "$LAB_ARCH" ]] || { echo "Expected one $LAB_ARCH kind node, got: $node_arch" >&2; exit 1; }
if [[ $LAB_ARCH == arm64 ]]; then
while read -r name tag; do
  kind load docker-image "tractus-lab/$name:$tag-arm64" --name tractus-discovery
done <<'IMAGES'
sldt-digital-twin-registry 0.12.0
sldt-bpn-discovery 0.6.1
sldt-discovery-finder 0.6.1
identityhub 0.3.2
issuerservice 0.3.2
bdrs-server-memory 0.6.0
IMAGES
fi
chmod +x run/post-render.py
helm upgrade --install umbrella upstream/tractus-x-umbrella/charts/umbrella \
  --namespace tractus-discovery --create-namespace --kube-context kind-tractus-discovery \
  -f upstream/tractus-x-umbrella/charts/umbrella/values-adopter-decentralized-identityhub.yaml \
  -f deploy/discovery-values.yaml --post-renderer "$lab_root/run/post-render.py" \
  --timeout 10m
