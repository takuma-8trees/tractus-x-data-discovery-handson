"""Repackage unchanged official JVM applications for this ARM64-only lab."""
import json
import os
import pathlib
import subprocess

root = pathlib.Path(__file__).resolve().parents[1]
build_flags = ['--no-cache', '--pull'] if os.environ.get('LAB_BUILD_NO_CACHE') == '1' else []
jre23 = 'eclipse-temurin:23-jre-noble@sha256:8106312283677b1f5a6ae3517ed3971402795e16760b34223ca11175e7a741a3'
jre25 = 'eclipse-temurin:25-jre-noble@sha256:ebbe0515b3b83a5c459edc2eba26a3ab9c7ea72c57eed2c33b24e588cc30a293'
sources = {
    'identityhub': ('0.3.2', '6a3b60b29ab77804be32f149d3a05095198d1866f3b4d0b491f5db64b8d579b5'),
    'issuerservice': ('0.3.2', '461b5a52f4466eeb457de7e9c3805a06b68d8cdbe718d5c4c22f680a110db7ae'),
    'bdrs-server-memory': ('0.6.0', '157696da8d5365e675c3e994f4b52e32ef5cbb392ae1b7ccd0c0ee57331601fe'),
}
for name, (version, digest) in sources.items():
    jre = jre25 if name == 'bdrs-server-memory' else jre23
    source = f'tractusx/{name}@sha256:{digest}'
    subprocess.run(['docker', 'pull', '--platform', 'linux/amd64', source], check=True)
    config = json.loads(subprocess.check_output(['docker', 'image', 'inspect', source, '--format', '{{json .Config}}']))
    lines = [f'FROM --platform=linux/amd64 {source} AS upstream', f'FROM {jre}',
             'COPY --from=upstream --chown=10001:10001 /app /app', 'WORKDIR /app',
             'USER 10001:10001', 'ENV JAVA_TOOL_OPTIONS="-Xms64m -Xmx384m"']
    for item in config.get('Env', []):
        key, value = item.split('=', 1)
        if key not in {'PATH', 'JAVA_HOME', 'JAVA_VERSION', 'JAVA_TOOL_OPTIONS', 'LANG', 'LANGUAGE', 'LC_ALL'}:
            lines.append(f'ENV {key}={json.dumps(value)}')
    lines.append('ENTRYPOINT ' + json.dumps(config['Entrypoint']))
    dockerfile = root / '.state' / f'Dockerfile.{name}'
    dockerfile.write_text('\n'.join(lines) + '\n')
    subprocess.run(['docker', 'build', *build_flags, '--platform', 'linux/arm64', '-f', str(dockerfile),
                    '-t', f'tractus-lab/{name}:{version}-arm64', str(root / 'deploy')], check=True)
