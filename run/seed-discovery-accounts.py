"""Create local IAM service accounts for the two lab companies."""
import base64
import json
import secrets
import subprocess
from lab_http import ROOT, request

kc = 'http://centralidp.tx.test/auth'
secret = json.loads(subprocess.check_output(['kubectl', '--kubeconfig', str(ROOT / '.state/kubeconfig'),
    '-n', 'tractus-discovery', 'get', 'secret', 'umbrella-centralidp', '-o', 'json']))
password = base64.b64decode(secret['data']['admin-password']).decode()
admin = request('POST', kc + '/realms/master/protocol/openid-connect/token',
    {'grant_type': 'password', 'client_id': 'admin-cli', 'username': 'admin', 'password': password}, form=True)
headers = {'Authorization': 'Bearer ' + admin['access_token']}
base = kc + '/admin/realms/CX-Central'

def call(method, path, body=None):
    return request(method, base + path, body, headers)

path = ROOT / '.state/discovery-accounts.json'
accounts = json.loads(path.read_text()) if path.exists() else {}
for side, bpn in [('provider', 'BPNL000000000001'), ('consumer', 'BPNL000000000002')]:
    account = accounts.setdefault(side, {'client': 'lab-' + side, 'secret': secrets.token_urlsafe(32), 'bpn': bpn})
    # Save before mutation so a retry reuses the same generated secret.
    path.write_text(json.dumps(accounts))
    path.chmod(0o600)
    clients = call('GET', '/clients?clientId=' + account['client'])
    if not clients:
        call('POST', '/clients', {
            'clientId': account['client'], 'secret': account['secret'], 'enabled': True,
            'protocol': 'openid-connect', 'publicClient': False, 'serviceAccountsEnabled': True,
            'standardFlowEnabled': False, 'fullScopeAllowed': True,
            'defaultClientScopes': ['roles', 'basic'],
            'protocolMappers': [{'name': 'BPN', 'protocol': 'openid-connect',
                'protocolMapper': 'oidc-usermodel-attribute-mapper', 'config': {
                    'user.attribute': 'bpn', 'claim.name': 'bpn', 'jsonType.label': 'String',
                    'access.token.claim': 'true', 'id.token.claim': 'true'}}]})
        clients = call('GET', '/clients?clientId=' + account['client'])
    user = call('GET', '/clients/' + clients[0]['id'] + '/service-account-user')
    user['attributes'] = {**user.get('attributes', {}), 'bpn': [bpn]}
    call('PUT', '/users/' + user['id'], user)
    role_names = {
        'Cl21-CX-DF': ['view_discovery_endpoint'] + (['add_discovery_endpoint', 'delete_discovery_endpoint'] if side == 'provider' else []),
        'Cl22-CX-BPND': ['view_bpn_discovery'] + (['add_bpn_discovery', 'delete_bpn_discovery'] if side == 'provider' else []),
        'Cl2-CX-Portal': ['view_connectors'],
    }
    for client_name, names in role_names.items():
        client = call('GET', '/clients?clientId=' + client_name)[0]
        roles = [role for role in call('GET', '/clients/' + client['id'] + '/roles') if role['name'] in names]
        assert len(roles) == len(names), (client_name, names)
        call('POST', '/users/' + user['id'] + '/role-mappings/clients/' + client['id'], roles)
    print(side + ': discovery account ready')
