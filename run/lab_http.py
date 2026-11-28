"""HTTP client for the loopback-only lab ingress; host OS DNS stays unchanged."""
import json
import pathlib
import urllib.error
import urllib.parse
import urllib.request

ROOT = pathlib.Path(__file__).resolve().parents[1]
HOSTS = set(json.loads((ROOT / 'evidence/ingress-hosts.json').read_text())['hosts'])
class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None

OPENER = urllib.request.build_opener(urllib.request.ProxyHandler({}), NoRedirect())

def request(method, url, body=None, headers=None, expected=(200, 201, 204), form=False, with_status=False):
    parsed = urllib.parse.urlsplit(url)
    if parsed.hostname not in HOSTS or parsed.scheme != 'http':
        raise ValueError(f'URL outside local lab: {url}')
    target = urllib.parse.urlunsplit(('http', '127.0.0.1:18090', parsed.path, parsed.query, ''))
    hdr = {'Host': parsed.netloc, **(headers or {})}
    data = None
    if body is not None:
        data = (urllib.parse.urlencode(body) if form else json.dumps(body)).encode()
        hdr['Content-Type'] = 'application/x-www-form-urlencoded' if form else 'application/json'
    req = urllib.request.Request(target, data=data, headers=hdr, method=method)
    try:
        response = OPENER.open(req, timeout=45)
    except urllib.error.HTTPError as error:
        response = error
    raw = response.read().decode()
    if response.status not in expected:
        # Response bodies may contain tokens, so persist privately instead of logging.
        (ROOT / '.state/last-http-error.txt').write_text(raw)
        raise RuntimeError(f'{method} {url}: HTTP {response.status}; private response in .state/last-http-error.txt')
    try:
        result = json.loads(raw) if raw else None
    except json.JSONDecodeError:
        result = raw
    return (response.status, result) if with_status else result

def token(client, secret='changeme'):
    result = request('POST', 'http://centralidp.tx.test/auth/realms/CX-Central/protocol/openid-connect/token',
                     {'grant_type': 'client_credentials', 'client_id': client, 'client_secret': secret}, form=True)
    return {'Authorization': 'Bearer ' + result['access_token']}
