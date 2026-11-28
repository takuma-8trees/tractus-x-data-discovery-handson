"""Follow real discovery responses from a part ID to the data, without provider URLs."""
import argparse
import base64
import json
import time
import urllib.parse
from lab_http import ROOT, request, token

parser = argparse.ArgumentParser()
parser.add_argument('--part-id', default='P-001')
parser.add_argument('--semantic-id', default='urn:samm:io.catenax.part_as_planned:2.0.0#PartAsPlanned')
parser.add_argument('--stop-after-catalog', action='store_true')
parser.add_argument('--output-dir', default='evidence/flow')
parser.add_argument('--test-auth', action='store_true')
args = parser.parse_args()
account = json.loads((ROOT / '.state/discovery-accounts.json').read_text())['consumer']
auth = token(account['client'], account['secret'])
finder = 'http://semantics.tx.test/discoveryfinder/api/v1.0/administration/connectors/discovery/search'
cp = 'http://consumer.intranet/connector/management/v3'
cp_auth = {'x-api-key': 'password'}
ctx = {'@vocab':'https://w3id.org/edc/v0.0.1/ns/'}
out = ROOT / args.output_dir
out.mkdir(exist_ok=True, parents=True)

def record(name, result):
    (out / (name + '.json')).write_text(json.dumps(result, ensure_ascii=False, indent=2) + '\n')
    print(name + ': received', flush=True)
    return result

def find(kind):
    found = record('finder-' + kind, request('POST', finder, {'types':[kind]}, auth))
    assert len(found['endpoints']) == 1, 'This lab expects one discovery endpoint'
    return found['endpoints'][0]['endpointAddress']

bpn_url = find('manufacturerPartId')
bpns = record('bpn-search', request('POST', bpn_url + '/search',
    {'searchFilter':[{'type':'manufacturerPartId','keys':[args.part_id]}]}, auth))['bpns']
if not bpns:
    print('NOT_FOUND: no provider for ' + args.part_id)
    raise SystemExit(2)
bpn = bpns[0]['value']
connector_url = find('bpn')
connectors = record('connector-search', request('POST', connector_url, [bpn], auth))
dsp = connectors[0]['connectorEndpoint'][0]
params = record('dsp-parameters', request('POST', cp.replace('/v3','/v4alpha') + '/connectordiscovery/dspversionparams',
    {'@context':{'tx':'https://w3id.org/tractusx/v0.0.1/ns/','edc':'https://w3id.org/edc/v0.0.1/ns/'},
     'tx:bpnl':bpn,'edc:counterPartyAddress':dsp.removesuffix('/2025-1')}, cp_auth))
def param(name):
    return params.get(name, params.get('https://w3id.org/edc/v0.0.1/ns/' + name))
dsp = param('counterPartyAddress')
party_id = param('counterPartyId')
protocol = param('protocol')

def catalog(endpoint, asset=None):
    filters = [{'operandLeft':'https://w3id.org/edc/v0.0.1/ns/id','operator':'=','operandRight':asset}] if asset else []
    result = request('POST', cp + '/catalog/request', {'@context':ctx, '@type':'CatalogRequest',
        'counterPartyAddress':endpoint, 'counterPartyId':party_id, 'protocol':protocol,
        'additionalScopes':['org.eclipse.tractusx.vc.type:DataExchangeGovernanceCredential:read'],
        'querySpec':{'offset':0,'limit':10,'filterExpression':filters}}, cp_auth)
    record('catalog-' + ('submodel' if asset else 'dtr'), result)
    return result

cat = catalog(dsp)
if args.stop_after_catalog:
    raise SystemExit(0)

def first(value):
    return value[0] if isinstance(value,list) else value

def access(cat, endpoint, kind='submodel'):
    datasets = cat.get('dataset',cat.get('dcat:dataset',[]))
    datasets = datasets if isinstance(datasets,list) else [datasets]
    # This lab has two datasets. Select DTR by its type from the returned catalog.
    if kind == 'dtr':
        dtrs = [d for d in datasets if d.get('dct:type',{}).get('@id') == 'https://w3id.org/catenax/taxonomy#DigitalTwinRegistry']
        dataset = first(dtrs) if dtrs else None
    else:
        dataset = first(datasets) if datasets else None
    if not dataset:
        raise RuntimeError('No matching dataset in catalog')
    policy = first(dataset.get('hasPolicy', dataset.get('odrl:hasPolicy')))
    # Copy the offer returned by the provider; do not invent agreement terms.
    policy = dict(policy)
    policy['assigner'] = cat.get('participantId', party_id)
    policy['target'] = dataset['@id']
    negotiation = request('POST', cp + '/edrs', {'@context':[
        'http://www.w3.org/ns/odrl.jsonld','https://w3id.org/catenax/2025/9/policy/context.jsonld',ctx],
        '@type':'ContractRequest', 'counterPartyAddress':endpoint,
        'protocol':protocol,'policy':policy,'callbackAddresses':[]}, cp_auth)
    nid = negotiation['@id']
    for _ in range(60):
        rows = request('POST', cp + '/edrs/request', {'@context':ctx,'@type':'QuerySpec',
            'filterExpression':[{'operandLeft':'contractNegotiationId','operator':'=','operandRight':nid}]},cp_auth)
        if rows:
            tid = rows[0]['transferProcessId']
            address = request('GET', cp + '/edrs/' + tid + '/dataaddress', headers=cp_auth)
            record('agreement-' + dataset['@id'], {'negotiationId':nid,'transferProcessId':tid,
                'datasetId':dataset['@id'],'endpoint':address['endpoint']})
            return address
        state = request('GET', cp + '/contractnegotiations/' + nid, headers=cp_auth)
        if state.get('state') == 'TERMINATED':
            record('failed-negotiation', state)
            raise RuntimeError('Contract negotiation terminated')
        time.sleep(2)
    raise RuntimeError('Timed out waiting for EDR')

def pull(address, suffix):
    return request('GET', address['endpoint'].rstrip('/') + '/' + suffix.lstrip('/'),
        headers={'Authorization':address['authorization']})

address = access(cat,dsp,'dtr')
asset_ids = base64.urlsafe_b64encode(json.dumps({'name':'manufacturerPartId','value':args.part_id},separators=(',',':')).encode()).decode()
shells = record('dtr-lookup', pull(address,'lookup/shells?assetIds=' + urllib.parse.quote(asset_ids)))
ids = shells.get('result',shells) if isinstance(shells,dict) else shells
if not ids:
    raise RuntimeError('DTR lookup returned no shell')
shell_id = base64.urlsafe_b64encode(ids[0].encode()).decode()
descriptor = record('shell-descriptor',pull(address,'shell-descriptors/' + shell_id))
submodels = [sm for sm in descriptor['submodelDescriptors'] if any(
    key['value'] == args.semantic_id for key in sm.get('semanticId',{}).get('keys',[]))]
if not submodels:
    print('NOT_FOUND: no submodel for requested semanticId')
    raise SystemExit(3)
info = submodels[0]['endpoints'][0]['protocolInformation']
binding = dict(item.split('=',1) for item in info['subprotocolBody'].split(';'))
subcat = catalog(binding['dspEndpoint'],binding['id'])
subaddress = access(subcat,binding['dspEndpoint'])
href = urllib.parse.urlsplit(info['href'])
edr_path = urllib.parse.urlsplit(subaddress['endpoint']).path.rstrip('/')
if not href.path.startswith(edr_path + '/'):
    raise RuntimeError('Descriptor href does not match the negotiated endpoint path')
data = record('data',pull(subaddress,href.path[len(edr_path):]))
if args.test_auth:
    url = subaddress['endpoint'].rstrip('/') + href.path[len(edr_path):]
    status, _ = request('GET',url,expected=(401,403),with_status=True)
    record('unauthenticated-data-request',{'status':status,'dataReturned':False})
print('SUCCESS: ' + args.part_id + ' -> ' + bpn + ' -> requested submodel data')
