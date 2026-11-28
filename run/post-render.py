#!/usr/bin/env python3
"""Pin audited ARM64 images and use local JVM architecture adaptations."""
import json
import pathlib
import re
import sys
import yaml

root = pathlib.Path(__file__).resolve().parents[1]
mapping = json.loads((root / 'deploy/image-pins.json').read_text())
for name, version in [('sldt-digital-twin-registry', '0.12.0'), ('sldt-bpn-discovery', '0.6.1'),
                      ('sldt-discovery-finder', '0.6.1'), ('identityhub', '0.3.2'),
                      ('issuerservice', '0.3.2'), ('bdrs-server-memory', '0.6.0')]:
    for prefix in ('tractusx/', 'docker.io/tractusx/'):
        mapping[f'{prefix}{name}:{version}'] = f'tractus-lab/{name}:{version}-arm64'
mapping['docker.io/bitnami/postgresql:15.4.0-debian-11-r45'] = mapping['docker.io/bitnamilegacy/postgresql:15.4.0-debian-11-r45']
pgdigest = 'sha256:5d1822a7565aecbf17323dd54754ab8b832963e62b9512f465c2f155db9262dd'
mapping['docker.io/postgres:18.0@sha256:1ffc019dae94eca6b09a49ca67d37398951346de3c3d0cfe23d8d4ca33da83fb'] = 'docker.io/postgres:18.0@' + pgdigest

def quantity(value):
    match = re.fullmatch(r'([0-9.]+)([A-Za-z]*)', str(value))
    factors = {'': 1, 'm': .001, 'Ki': 1024, 'Mi': 1024**2, 'Gi': 1024**3,
               'K': 1000, 'M': 1000**2, 'G': 1000**3}
    if not match or match[2] not in factors:
        raise ValueError(f'Unsupported resource quantity: {value}')
    return float(match[1]) * factors[match[2]]

def visit(value):
    if isinstance(value, dict):
        if isinstance(value.get('image'), str):
            original = value['image']
            if original not in mapping:
                raise ValueError(f'Unaudited image: {original}')
            value['image'] = mapping[original]
            if value['image'].startswith('tractus-lab/'):
                value['imagePullPolicy'] = 'IfNotPresent'
            # Small local lab: scheduling requests are not a measurement of usage.
            resources = value.setdefault('resources', {})
            requests = resources.setdefault('requests', {})
            limits = resources.get('limits') or {}
            requests['cpu'] = str(min(.05, quantity(limits.get('cpu', '.05'))))
            requests['memory'] = str(int(min(96 * 1024**2, quantity(limits.get('memory', '96Mi')))))
            image = value['image']
            if any(word in image for word in ('edc-controlplane', 'edc-dataplane', 'tractus-lab/', 'simple-data-backend')):
                env = value.get('env') or []
                value['env'] = env
                env[:] = [entry for entry in env if entry.get('name') != 'JAVA_TOOL_OPTIONS']
                env.append({'name': 'JAVA_TOOL_OPTIONS', 'value': '-Xms32m -Xmx256m'})
        for child in value.values():
            visit(child)
    elif isinstance(value, list):
        for child in value:
            visit(child)

docs = [doc for doc in yaml.safe_load_all(sys.stdin) if doc is not None]
for doc in docs:
    visit(doc)
    # Portal's EDC Discovery needs Administration API, IAM and migrations;
    # frontend/marketplace/onboarding UIs are outside this exercise.
    name = doc.get('metadata', {}).get('name', '')
    if doc.get('kind') == 'Ingress' and name == 'umbrella-digital-twin-registry':
        # DTR chart's tls=false branch renders a malformed ingressClassName.
        # Render its normal branch, then adapt to this loopback HTTP-only lab.
        doc['spec'].pop('tls', None)
        doc['metadata'].setdefault('annotations', {})['nginx.ingress.kubernetes.io/ssl-redirect'] = 'false'
    if doc.get('kind') == 'Deployment':
        doc['spec']['strategy'] = {'type': 'Recreate'}
    if doc.get('kind') == 'Deployment' and name in {
        'umbrella-portal-assets', 'umbrella-portal-portal', 'umbrella-portal-registration',
        'umbrella-portal-marketplace-app-service', 'umbrella-portal-notification-service',
        'umbrella-portal-registration-service', 'umbrella-portal-services-service',
        'umbrella-provider-vault-agent-injector', 'umbrella-consumer-vault-agent-injector',
    }:
        doc['spec']['replicas'] = 0
    if doc.get('kind') == 'CronJob':
        doc['spec']['suspend'] = True
yaml.safe_dump_all(docs, sys.stdout, sort_keys=False)
