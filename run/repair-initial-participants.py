"""One-time recovery of only this lab's incomplete initial IH participants.

Used after the failed Java 25 trial. Not part of a fresh Java 23 installation.
Deletes the two lab participant contexts; any credentials they hold are lost.
"""
import base64
import subprocess
from lab_http import ROOT, request

for side, bpn in [('provider', 'BPNL000000000001'), ('consumer', 'BPNL000000000002')]:
    did = f'did:web:{side}.local:identityhub:{bpn}'
    context = base64.urlsafe_b64encode(did.encode()).decode()
    request('DELETE', f'http://{side}.intranet/identityhub/api/identity/v1alpha/participants/{context}',
            headers={'x-api-key': context + '.randomChars'})
    subprocess.run(['kubectl', '--kubeconfig', str(ROOT / '.state/kubeconfig'), '-n', 'tractus-discovery',
                    'rollout', 'restart', 'deployment/umbrella-' + side + '-identityhub'], check=True)
    print(side + ': incomplete lab participant removed; restarting initialization')
