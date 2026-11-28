"""Provider/operator preparation. Discovery clients do not read these URLs."""
import base64
import json
import re
from lab_http import ROOT, request, token
from lab_db import portal_sql

sample = json.loads((ROOT / 'deploy/sample.json').read_text())
accounts = json.loads((ROOT / '.state/discovery-accounts.json').read_text())
provider = accounts['provider']
auth = token(provider['client'], provider['secret'])
finder = 'http://semantics.tx.test/discoveryfinder/api/v1.0/administration/connectors/discovery'
bpn_url = 'http://semantics.tx.test/bpndiscovery/api/v1.0/administration/connectors/bpnDiscovery'
dsp = 'http://provider.local/connector/api/v1/dsp/2025-1'
dtr = 'http://dataprovider-dtr.tx.test/semantics/registry/api/v3'
backend = 'http://dataprovider-submodelserver.tx.test'
cp = 'http://provider.intranet/connector/management/v3'
cp_auth = {'x-api-key': 'password'}  # upstream's isolated lab credential
context = {'@vocab': 'https://w3id.org/edc/v0.0.1/ns/', 'dct': 'http://purl.org/dc/terms/',
           'cx-common': 'https://w3id.org/catenax/ontology/common#'}

# This replaces organization onboarding with a clearly identified local fixture.
# Discovery itself still calls the real Portal Administration API.
portal_sql("""
BEGIN;
INSERT INTO portal.companies (id,date_created,business_partner_number,name,shortname,company_status_id)
VALUES ('12e42afb-725d-49bd-99b9-d16d811825ab',now(),'BPNL000000000001','Lab Parts Provider','Lab Provider',2)
ON CONFLICT (id) DO NOTHING;
INSERT INTO portal.connectors (id,name,connector_url,type_id,status_id,provider_id,host_id,location_id)
VALUES ('9dccf209-7b83-4e3f-9d38-2eae097ee0f8','Lab Provider Connector',
'http://provider.local/connector/api/v1/dsp/2025-1',1,2,
'12e42afb-725d-49bd-99b9-d16d811825ab','12e42afb-725d-49bd-99b9-d16d811825ab','DE')
ON CONFLICT (id) DO UPDATE SET connector_url=EXCLUDED.connector_url;
COMMIT;
""")
print('Portal provider/connector fixture ready', flush=True)
for side, number in [('provider','000000000001'),('consumer','000000000002'),('issuerservice','000000000003')]:
    bpn = 'BPNL' + number
    did = 'did:web:' + side + '.local:' + ('' if side == 'issuerservice' else 'identityhub:') + bpn
    request('POST','http://bdrs-server.tx.test/api/management/bpn-directory',
            {'bpn':bpn,'did':did},{'x-api-key':'TEST'},expected=(200,201,204,409))
edc_discovery = request('POST', finder + '/search', {'types':['bpn']}, auth)
if not edc_discovery.get('endpoints'):
    request('POST', finder, {'type':'bpn','description':'Portal EDC Discovery',
        'endpointAddress':'http://portal-backend.tx.test/api/administration/Connectors/discovery',
        'documentation':'http://portal-backend.tx.test/api/administration/swagger/index.html',
        'timeToLive':31536000}, auth)
found = request('POST', finder + '/search', {'types': ['manufacturerPartId']}, auth)
for entry in found.get('endpoints', []):
    if entry['endpointAddress'] != bpn_url:
        request('DELETE', finder + '/' + entry['resourceId'], headers=auth)
if not any(entry['endpointAddress'] == bpn_url for entry in found.get('endpoints', [])):
    request('POST', finder, {'type': 'manufacturerPartId', 'description': 'Lab BPN Discovery',
        'endpointAddress': bpn_url, 'documentation': 'http://semantics.tx.test/bpndiscovery/swagger-ui/index.html',
        'timeToLive': 31536000}, auth)
existing = request('POST', bpn_url + '/search', {'searchFilter': [
    {'type': 'manufacturerPartId', 'keys': [sample['partId']]}]}, auth)
(ROOT / '.state/bpn-search.json').write_text(json.dumps(existing))
if not any(row['value'] == sample['providerBpn'] for row in existing.get('bpns', [])):
    request('POST', bpn_url, {'type': 'manufacturerPartId', 'key': sample['partId']}, auth)
print('Finder and BPN Discovery entries ready', flush=True)
request('POST', backend + '/' + sample['submodelId'], sample['data'])
descriptor = {'id': sample['shellId'], 'idShort': 'CoolingHousing', 'globalAssetId': sample['shellId'],
    'specificAssetIds': [{'name': 'manufacturerPartId', 'value': sample['partId'],
        'externalSubjectId': {'type': 'ExternalReference', 'keys': [
            {'type': 'GlobalReference', 'value': sample['consumerBpn']}]}}],
    'submodelDescriptors': [{'id': sample['submodelId'], 'idShort': 'PartAsPlanned',
        'semanticId': {'type': 'ExternalReference', 'keys': [{'type': 'GlobalReference','value': sample['semanticId']}]},
        'endpoints': [{'interface': 'SUBMODEL-3.0', 'protocolInformation': {
            'href': 'http://provider.local/dataplane/api/public/' + sample['submodelId'],
            'endpointProtocol': 'HTTP', 'endpointProtocolVersion': ['1.1'], 'subprotocol': 'DSP',
            'subprotocolBody': 'id=' + sample['submodelAsset'] + ';dspEndpoint=' + dsp,
            'subprotocolBodyEncoding': 'plain',
            'securityAttributes': [{'type':'NONE','key':'NONE','value':'NONE'}]}}]}]}
encoded_id = base64.urlsafe_b64encode(sample['shellId'].encode()).decode()
current = request('GET', dtr + '/shell-descriptors/' + encoded_id,
                  headers={'Edc-Bpn':sample['consumerBpn']}, expected=(200,404))
if isinstance(current,dict) and current.get('id') == sample['shellId']:
    request('PUT', dtr + '/shell-descriptors/' + encoded_id, descriptor)
else:
    request('POST', dtr + '/shell-descriptors', descriptor)
print('Backend data and DTR descriptor ready', flush=True)

folder = ROOT / 'upstream/tractus-x-umbrella/docs/common/api/bruno/Data-exchange-decentralized-identityhub/01-Provide_Data'
variables = {'ACCESS_POLICY_ID':'lab-access', 'USAGE_POLICY_ID':'lab-use', 'Alice_BPN':sample['consumerBpn']}
for filename in ['05-Create The Policy.bru', '05_2-Create The Policy.bru']:
    source = (folder / filename).read_text()
    source = re.sub(r'\{\{([^}]+)}}', lambda m: variables.get(m[1], m[0]), source)
    policy, _ = json.JSONDecoder().raw_decode(source.split('body:json {',1)[1].lstrip())
    request('POST', cp + '/policydefinitions', policy, cp_auth, expected=(200,201,409))
for asset_id, base_url, props in [
    (sample['dtrAsset'], 'http://umbrella-digital-twin-registry:8080/api/v3',
     {'dct:type': {'@id':'https://w3id.org/catenax/taxonomy#DigitalTwinRegistry'}, 'cx-common:version':'3.0'}),
    (sample['submodelAsset'], 'http://umbrella-simple-data-backend:8080',
     {'description':'PartAsPlanned for cooling housing'})]:
    request('POST', cp + '/assets', {'@context':context, '@id':asset_id, 'properties':props,
        'dataAddress': {'@type':'DataAddress','type':'HttpData','baseUrl':base_url,
            'proxyPath':'true','proxyQueryParams':'true'}}, cp_auth, expected=(200,201,409))
    request('POST', cp + '/contractdefinitions', {'@context':context, '@id':asset_id + '-contract',
        '@type':'ContractDefinition','accessPolicyId':'lab-access','contractPolicyId':'lab-use',
        'assetsSelector':[{'operandLeft':'https://w3id.org/edc/v0.0.1/ns/id','operator':'=','operandRight':asset_id}]},
        cp_auth, expected=(200,201,409))
print('Two EDC datasets and their contract definitions ready')
