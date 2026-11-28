#!/usr/bin/env bash
set -euo pipefail
lab_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cd "$lab_root"
build_flags=()
if [[ ${LAB_BUILD_NO_CACHE:-0} == 1 ]]; then build_flags+=(--no-cache --pull); fi
while read -r name digest tag; do
  docker build "${build_flags[@]}" --platform linux/arm64 \
    --build-arg "SOURCE_IMAGE=docker.io/tractusx/$name@$digest" \
    -f deploy/Dockerfile.spring-arm64 -t "tractus-lab/$name:$tag-arm64" deploy
done <<'IMAGES'
sldt-digital-twin-registry sha256:9fd1d5ef7a9e56224006450a7c30e84304de05cc817e12d8be19f692f1be00f1 0.12.0
sldt-bpn-discovery sha256:a4ee89d76181cbd2e376106aed304933a9ff4d8cff3b2bc1b568f41c0e812b3e 0.6.1
sldt-discovery-finder sha256:6c50fc69d572fb78e89fa0f88b47998892545eb634f787cdbf40ec29727316a9 0.6.1
IMAGES
