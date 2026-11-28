#!/usr/bin/env bash
set -euo pipefail
lab_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
bash "$lab_root/run/preflight.sh"
expected_kind=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["kindVersion"])' "$lab_root/deploy/versions.json")
case "$(kind version)" in
  "kind $expected_kind "*) ;;
  *) echo "Expected kind $expected_kind; install the pinned version first." >&2; exit 1 ;;
esac
clusters=$(timeout 20s kind get clusters)
if printf '%s\n' "$clusters" | grep -qx 'tractus-discovery'; then
  echo 'Cluster tractus-discovery already exists. Refusing to replace it.' >&2
  exit 1
fi
node_image=$(python3 -c 'import json,sys; print(json.load(open(sys.argv[1]))["kindNodeImage"])' "$lab_root/deploy/versions.json")
mkdir -p "$lab_root/.state"
kind create cluster --config "$lab_root/deploy/kind.yaml" --image "$node_image" \
  --kubeconfig "$lab_root/.state/kubeconfig" --wait 180s
kubectl --kubeconfig "$lab_root/.state/kubeconfig" --context kind-tractus-discovery get nodes -o wide
echo 'Cluster created. Application services and Ingress have NOT been installed.'
