#!/usr/bin/env bash
set -euo pipefail
lab_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
helm upgrade --install lab-ingress ingress-nginx \
  --repo https://kubernetes.github.io/ingress-nginx --version 4.14.5 \
  --kubeconfig "$lab_root/.state/kubeconfig" --kube-context kind-tractus-discovery \
  --namespace lab-ingress --create-namespace -f "$lab_root/deploy/ingress-values.yaml" \
  --wait --timeout 5m
