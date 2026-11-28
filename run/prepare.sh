#!/usr/bin/env bash
set -euo pipefail
lab_root=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cd "$lab_root"
[[ $(uname -m) == aarch64 ]] || { echo 'This tested profile requires Linux ARM64.' >&2; exit 1; }
for tool in curl git helm kubectl docker python3 sha256sum; do command -v "$tool" >/dev/null; done
python3 -c 'import yaml'
mkdir -p .tools/linux .state upstream
kind_version=$(python3 -c 'import json;print(json.load(open("deploy/versions.json"))["kindVersion"])')
if [[ ! -x .tools/linux/kind ]]; then
  curl -fL "https://github.com/kubernetes-sigs/kind/releases/download/$kind_version/kind-linux-arm64" -o .tools/linux/kind
  curl -fL "https://github.com/kubernetes-sigs/kind/releases/download/$kind_version/kind-linux-arm64.sha256sum" -o .tools/linux/kind.sha256sum
  expected=$(cut -d ' ' -f 1 .tools/linux/kind.sha256sum)
  printf '%s  %s\n' "$expected" .tools/linux/kind | sha256sum -c -
  chmod +x .tools/linux/kind
fi
source_root=upstream/tractus-x-umbrella
commit=$(python3 -c 'import json;print(json.load(open("deploy/versions.json"))["umbrellaCommit"])')
if [[ ! -d $source_root/.git ]]; then
  git clone --no-checkout https://github.com/eclipse-tractusx/tractus-x-umbrella.git "$source_root"
  git -C "$source_root" checkout --detach "$commit"
fi
[[ $(git -C "$source_root" rev-parse HEAD) == "$commit" ]] || { echo 'Wrong upstream revision'; exit 1; }
if git -C "$source_root" apply --check "$lab_root/deploy/umbrella-lint-fix.patch" 2>/dev/null; then
  git -C "$source_root" apply "$lab_root/deploy/umbrella-lint-fix.patch"
else
  git -C "$source_root" apply --reverse --check "$lab_root/deploy/umbrella-lint-fix.patch"
fi
export HELM_CACHE_HOME="$lab_root/.state/helm-linux/cache"
export HELM_CONFIG_HOME="$lab_root/.state/helm-linux/config"
export HELM_DATA_HOME="$lab_root/.state/helm-linux/data"
(cd "$source_root" && bash scripts/helm-dependencies.bash)
bash run/build-spring-arm64.sh
python3 run/build-identity-arm64.py
echo 'Preparation complete.'
