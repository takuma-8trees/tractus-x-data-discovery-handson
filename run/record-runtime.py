"""Record non-secret runtime metadata after verification."""
import datetime
import json
import subprocess
from lab_http import ROOT

k=['kubectl','--kubeconfig',str(ROOT/'.state/kubeconfig'),'--context','kind-tractus-discovery']
pods=json.loads(subprocess.check_output(k+['get','pods','-n','tractus-discovery','-o','json']))['items']
services=[]
for pod in pods:
    if 'job-name' in pod['metadata'].get('labels',{}):
        continue
    ready=any(c['type']=='Ready' and c['status']=='True' for c in pod['status'].get('conditions',[]))
    services.append({'name':pod['metadata']['name'],'ready':ready,
        'containers':[{'name':c['name'],'image':c['image'],'imageID':c.get('imageID'),
                       'restartCount':c.get('restartCount',0)} for c in pod['status'].get('containerStatuses',[])]})
assert services and all(p['ready'] for p in services), 'Some application pods are not ready'
versions=json.loads((ROOT/'deploy/versions.json').read_text())
result={'recordedAt':datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=9))).isoformat(),
        'versions':versions,'readyApplicationPods':len(services),'pods':services}
(ROOT/'evidence/runtime.json').write_text(json.dumps(result,indent=2)+'\n')
print('Recorded '+str(len(services))+' ready application pods and their image IDs')
