"""Execute the pinned upstream issuance examples without printing API keys."""
import base64
import json
import re
import subprocess
import time
from lab_http import ROOT, request

folder = ROOT / 'upstream/tractus-x-umbrella/docs/common/api/bruno/Data-exchange-decentralized-identityhub/Issuance'
state_path = ROOT / '.state/issuer-client.json'
variables = {
    'ISSUERSERVICE.URL': 'http://issuerservice.local',
    'Bob_DID': 'did:web:provider.local:identityhub:BPNL000000000001',
    'Alice_DID': 'did:web:consumer.local:identityhub:BPNL000000000002',
    'ISSUER_DID_PARTICIPANT_CONTEXT': 'bWluaWt1YmU=',
}
for side, name in [('PROVIDER', 'Bob'), ('CONSUMER', 'Alice')]:
    variables[side + '_PARTICIPANT_CONTEXT'] = base64.urlsafe_b64encode(variables[name + '_DID'].encode()).decode()
if state_path.exists():
    variables.update(json.loads(state_path.read_text()))
else:
    stored = json.loads(subprocess.check_output(['kubectl', '--kubeconfig', str(ROOT / '.state/kubeconfig'),
        '-n', 'tractus-discovery', 'exec', 'umbrella-issuerservice-vault-0', '--',
        'vault', 'kv', 'get', '-format=json', 'secret/data/super-user-apikey'], text=True))
    variables['API-KEY'] = stored['data']['data']['content']

def execute(name):
    text = (folder / (name + '.bru')).read_text()
    text = re.sub(r'\{\{([^}]+)}}', lambda m: variables[m[1]], text)
    method = re.search(r'\n(post|get) \{', text)[1].upper()
    url = re.search(r'\n  url: (.+)', text)[1]
    key = re.search(r'\n  value: (.+)', text)[1]
    body = None
    if 'body:json {' in text and method != 'GET':
        rest = text.split('body:json {', 1)[1]
        rest = '\n'.join(line for line in rest.splitlines() if not line.lstrip().startswith('//'))
        body, _ = json.JSONDecoder().raw_decode(rest.lstrip())
    return request(method, url, body, {'x-api-key': key}, expected=(200, 201, 202, 204, 409))

if 'ISSUER_API_KEY' not in variables:
    result = execute('IssuerCreateParticipantContext')
    variables['ISSUER_API_KEY'] = result['apiKey']
    variables['ISSUER_PARTICIPANT'] = result['apiKey'].split('.')[0]
    state_path.write_text(json.dumps(variables))
    state_path.chmod(0o600)
    print('Issuer participant created')
for step in ['IssuerActivateParticipantContext', 'CreateAttestation', 'AddMembershipCredentials',
             'AddBPNCredential', 'AddUsagePurposeCredentials', 'AddDataExchangeCredentials',
             'AddProviderHolder', 'AddConsumerHolder', 'IssuanceProccesProvider', 'IssuanceProccesConsumer']:
    execute(step)
    print(step + ': accepted', flush=True)
for attempt in range(30):
    counts = {}
    for side in ['Provider', 'Consumer']:
        result = execute('IdH' + side + 'VC')
        counts[side] = len(result) if isinstance(result, list) else 0
        (ROOT / ('.state/' + side.lower() + '-credentials.json')).write_text(json.dumps(result))
    if all(n >= 4 for n in counts.values()):
        print('Verified credential counts: ' + json.dumps(counts))
        break
    time.sleep(3)
else:
    raise RuntimeError('Credential issuance did not finish: ' + json.dumps(counts))
