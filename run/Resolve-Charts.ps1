# Static preparation only. Does not access or mutate a Kubernetes cluster.
[CmdletBinding()]
param([string]$HelmPath)
$ErrorActionPreference = 'Stop'
$labRoot = Split-Path $PSScriptRoot -Parent
if (-not $HelmPath) { $HelmPath = Join-Path $labRoot '.tools/helm/windows-amd64/helm.exe' }
$chartRoot = Join-Path $labRoot 'upstream/tractus-x-umbrella/charts'
$env:HELM_CACHE_HOME = Join-Path $labRoot '.state/helm/cache'
$env:HELM_CONFIG_HOME = Join-Path $labRoot '.state/helm/config'
$env:HELM_DATA_HOME = Join-Path $labRoot '.state/helm/data'
function Invoke-HelmChecked {
    & $HelmPath @args
    if ($LASTEXITCODE -ne 0) { throw "Helm failed: $($args -join ' ')" }
}
# Same repository set and dependency order as upstream scripts/helm-dependencies.bash.
$repos = [ordered]@{
    tractusx = 'https://eclipse-tractusx.github.io/charts/dev'
    hashicorp = 'https://helm.releases.hashicorp.com'
    runix = 'https://helm.runix.net'
    bitnami = 'https://charts.bitnami.com/bitnami'
    'open-telemetry' = 'https://open-telemetry.github.io/opentelemetry-helm-charts'
    jaegertracing = 'https://jaegertracing.github.io/helm-charts'
    'prometheus-community' = 'https://prometheus-community.github.io/helm-charts'
    grafana = 'https://grafana.github.io/helm-charts'
    'cert-manager' = 'https://charts.jetstack.io'
    'external-secrets' = 'https://charts.external-secrets.io'
    basyx = 'https://eclipse-basyx.github.io/charts'
}
foreach ($repo in $repos.GetEnumerator()) {
    Invoke-HelmChecked repo add $repo.Key $repo.Value --force-update
}
$parents = @('tx-data-provider', 'decentralized-identity-connector', 'umbrella')
foreach ($chart in Get-ChildItem -LiteralPath $chartRoot -Directory) {
    if ($chart.Name -notin $parents -and (Test-Path (Join-Path $chart.FullName 'Chart.yaml'))) {
        Invoke-HelmChecked dependency update $chart.FullName --skip-refresh
    }
}
foreach ($name in $parents) {
    Invoke-HelmChecked dependency update (Join-Path $chartRoot $name) --skip-refresh
}
