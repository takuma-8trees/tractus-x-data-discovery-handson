"""Check the local patch against a fresh archive of the pinned source commit."""
import subprocess
from lab_http import ROOT

source = ROOT / 'upstream/tractus-x-umbrella'
files = ['charts/umbrella/Chart.yaml',
         'charts/umbrella/templates/post-install-issuer-custom-attestation-claims-seeding.yaml',
         'docs/README.md']
for name in files:
    path = source / name
    path.write_bytes(path.read_bytes().replace(b'\r\n', b'\n'))
patch = subprocess.check_output(['git','-C',str(source),'diff','--',*files])
(ROOT / 'deploy/umbrella-lint-fix.patch').write_bytes(patch)
clean = ROOT / '.state/patch-check'
clean.mkdir(exist_ok=False)
for name in files:
    path = clean / name
    path.parent.mkdir(parents=True,exist_ok=True)
    path.write_bytes(subprocess.check_output(['git','-C',str(source),'show','HEAD:'+name]))
subprocess.run(['patch','-p1','--dry-run'],cwd=clean,input=patch,check=True)
print('Patch applies to clean pinned source files')
