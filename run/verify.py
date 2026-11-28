"""Run the agreed positive and negative cases against actual services."""
import datetime
import hashlib
import json
import subprocess
import sys
from lab_http import ROOT, request

def run(arguments, expected):
    result = subprocess.run([sys.executable,str(ROOT/'run/discover.py'),*arguments],cwd=ROOT)
    assert result.returncode == expected, (arguments,result.returncode,expected)

run(['--test-auth'],0)
expected=json.loads((ROOT/'deploy/sample.json').read_text())['data']
actual=json.loads((ROOT/'evidence/flow/data.json').read_text())
assert actual == expected, 'Retrieved JSON does not match provider fixture'
dtr=json.loads((ROOT/'evidence/flow/agreement-lab-dtr.json').read_text())
sub=json.loads((ROOT/'evidence/flow/agreement-lab-part-as-planned.json').read_text())
assert dtr['negotiationId'] != sub['negotiationId']
assert dtr['transferProcessId'] != sub['transferProcessId']
run(['--part-id','UNKNOWN-PART','--output-dir','.state/negative-unknown-part'],2)
run(['--semantic-id','urn:example:missing-semantic','--output-dir','.state/negative-missing-semantic'],3)
finder_status,_=request('POST','http://semantics.tx.test/discoveryfinder/api/v1.0/administration/connectors/discovery/search',
    {'types':['manufacturerPartId']},expected=(401,403),with_status=True)
report={
    'verifiedAt':datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).isoformat(),
    'positive':'part ID -> BPN -> connector -> DID/DSP parameters -> DTR agreement -> shell -> submodel agreement -> data',
    'dataMatchesProviderFixture':True,
    'canonicalJsonSha256':hashlib.sha256(json.dumps(actual,sort_keys=True,separators=(',',':')).encode()).hexdigest(),
    'separateDtrAndSubmodelAgreements':True,
    'unknownPartExitCode':2,'missingSemanticExitCode':3,
    'finderWithoutTokenHttpStatus':finder_status,
    'dataWithoutTokenHttpStatus':json.loads((ROOT/'evidence/flow/unauthenticated-data-request.json').read_text())['status'],
    'freshCheckoutReproductionVerified':False,
}
(ROOT/'evidence/test-results.json').write_text(json.dumps(report,indent=2)+'\n')
print('PASS: data equality, separate agreements, unknown part, missing semantic, and missing authorization')
