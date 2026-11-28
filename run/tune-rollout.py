"""Avoid double allocation during lab-only deployment updates."""
import json
import pathlib
import subprocess
root = pathlib.Path(__file__).resolve().parents[1]
k = ['kubectl', '--kubeconfig', str(root / '.state/kubeconfig'), '--context', 'kind-tractus-discovery', '-n', 'tractus-discovery']
items = json.loads(subprocess.check_output(k + ['get', 'deployment', '-o', 'json']))['items']
for item in items:
    if item['metadata'].get('annotations', {}).get('meta.helm.sh/release-name') != 'umbrella':
        continue
    spec = {'strategy': {'type': 'Recreate', 'rollingUpdate': None}}
    if item['metadata']['name'] in ('umbrella-portal-assets', 'umbrella-portal-registration'):
        spec['replicas'] = 0
    subprocess.run(k + ['patch', 'deployment', item['metadata']['name'], '--type', 'merge',
                        '-p', json.dumps({'spec': spec})], check=True)
