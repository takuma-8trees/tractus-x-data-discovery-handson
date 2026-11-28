"""Resolve lab Ingress names inside the dedicated kind cluster only."""
import json
import pathlib
import re
import subprocess
import yaml
root = pathlib.Path(__file__).resolve().parents[1]
(root / 'evidence').mkdir(exist_ok=True)
k = ['kubectl', '--kubeconfig', str(root / '.state/kubeconfig'), '--context', 'kind-tractus-discovery']
svc = json.loads(subprocess.check_output(k + ['-n', 'lab-ingress', 'get', 'service', 'lab-ingress-ingress-nginx-controller', '-o', 'json']))
ip = svc['spec']['clusterIP']
hosts = set()
for doc in yaml.safe_load_all((root / '.state/rendered.yaml').read_text(encoding='utf-8-sig')):
    if doc and doc.get('kind') == 'Ingress':
        hosts.update(rule['host'] for rule in doc['spec'].get('rules', []) if rule.get('host'))
cm = json.loads(subprocess.check_output(k + ['-n', 'kube-system', 'get', 'configmap', 'coredns', '-o', 'json']))
corefile = cm['data']['Corefile']
marker = '    # tractus-lab-hosts-start'
if marker in corefile:
    corefile = re.sub(r'    # tractus-lab-hosts-start.*?    # tractus-lab-hosts-end\n', '', corefile, flags=re.S)
block = marker + '\n    hosts {\n'
block += ''.join(f'        {ip} {host}\n' for host in sorted(hosts))
block += '        fallthrough\n    }\n    # tractus-lab-hosts-end\n'
corefile = corefile.replace('.:53 {', '.:53 {\n' + block, 1)
subprocess.run(k + ['-n', 'kube-system', 'patch', 'configmap', 'coredns', '--type', 'merge',
                    '-p', json.dumps({'data': {'Corefile': corefile}})], check=True)
subprocess.run(k + ['-n', 'kube-system', 'rollout', 'restart', 'deployment/coredns'], check=True)
(root / 'evidence/ingress-hosts.json').write_text(json.dumps({'clusterIP': ip, 'hosts': sorted(hosts)}, indent=2))
