import json
from lab_http import ROOT, request

ctx={'@vocab':'https://w3id.org/edc/v0.0.1/ns/'}
auth={'x-api-key':'password'}
provider='http://provider.intranet/connector/management/v3'
for kind in ['assets','policydefinitions','contractdefinitions']:
    result=request('POST',provider+'/'+kind+'/request',{'@context':ctx,'@type':'QuerySpec'},auth)
    (ROOT/('.state/provider-'+kind+'.json')).write_text(json.dumps(result,indent=2))
    print(kind+': '+str(len(result)))
params=json.loads((ROOT/'evidence/flow/dsp-parameters.json').read_text())
result=request('POST','http://consumer.intranet/connector/management/v3/catalog/request',
    {'@context':ctx,'@type':'CatalogRequest',**{k:v for k,v in params.items() if k!='@context'},
     'additionalScopes':['org.eclipse.tractusx.vc.type:DataExchangeGovernanceCredential:read'],
     'querySpec':{'offset':0,'limit':20}},auth)
(ROOT/'.state/unfiltered-catalog.json').write_text(json.dumps(result,indent=2))
print('unfiltered catalog keys: '+str(list(result)))
