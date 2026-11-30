from pathlib import Path
import json,hashlib,subprocess
R=Path(__file__).resolve().parents[1];s=json.loads((R/'experiments/budget-review-v2/original-file-seals.json').read_text())
for f,h in s['files'].items():
 assert hashlib.sha256((R/f).read_bytes()).hexdigest()==h,f
 assert hashlib.sha256(subprocess.check_output(['git','show','HEAD:'+f],cwd=R)).hexdigest()==s['git_blobs'][f],f
print('All 74 original local files and Git blobs preserved.')
