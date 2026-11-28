"""Read rendered Kubernetes YAML; inspect registry manifests without pulling images."""
import concurrent.futures
import json
import pathlib
import subprocess
import yaml

root = pathlib.Path(__file__).resolve().parents[1]
(root / 'evidence').mkdir(exist_ok=True)
images = set()
def visit(value):
    if isinstance(value, dict):
        if isinstance(value.get('image'), str):
            images.add(value['image'])
        for child in value.values():
            visit(child)
    elif isinstance(value, list):
        for child in value:
            visit(child)

for document in yaml.safe_load_all((root / '.state/rendered.yaml').read_text(encoding='utf-8-sig')):
    visit(document)

def inspect(image):
    try:
        result = subprocess.run(['docker', 'manifest', 'inspect', '--verbose', image],
                                capture_output=True, text=True, timeout=45)
        if result.returncode:
            return {'image': image, 'status': 'error', 'error': result.stderr.strip()[:400]}
        data = json.loads(result.stdout)
        entries = data if isinstance(data, list) else [data]
        platforms = []
        for entry in entries:
            desc = entry.get('Descriptor', {})
            platforms.append({'platform': desc.get('platform'), 'digest': desc.get('digest')})
        return {'image': image, 'status': 'inspected', 'manifests': platforms}
    except Exception as exc:
        return {'image': image, 'status': 'error', 'error': str(exc)}

results = []
with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
    for result in pool.map(inspect, sorted(images)):
        results.append(result)
        print(json.dumps(result, ensure_ascii=False), flush=True)
(root / 'evidence/image-platforms.json').write_text(json.dumps(results, indent=2) + '\n')
