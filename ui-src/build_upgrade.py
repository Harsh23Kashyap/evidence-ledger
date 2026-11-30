from pathlib import Path
import json,hashlib,base64,shutil
R=Path(__file__).resolve().parents[1];U=R/'ui-src';S=R/'site-v2'
if S.exists():shutil.rmtree(S)
S.mkdir();seals=json.loads((R/'experiments/budget-review-v2/original-file-seals.json').read_text())
for name in seals['files']:
 if not name.startswith('website/') or name.startswith('website/qa/'):continue
 target=S/'original'/name.removeprefix('website/');target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes((R/name).read_bytes())
shutil.copytree(S/'original/fonts',S/'fonts')
raw=(R/'website/data/summary.json').read_bytes();(S/'data.json').write_bytes(raw);js=(U/'review.mjs').read_bytes()
css=(R/'website/site.css').read_text()+(R/'website/page-tools.css').read_text()+(U/'review.css').read_text()
html=(U/'template.html').read_text().replace('<!--CSS-->',css).replace('<!--EDITOR-->',(R/'website/page-tools.html').read_text()).replace('EVIDENCE_SHA',hashlib.sha256(raw).hexdigest()).replace('REVIEW_INTEGRITY','sha256-'+base64.b64encode(hashlib.sha256(js).digest()).decode());(S/'index.html').write_text(html)
for f in ['review.mjs','review-model.mjs']:shutil.copy(U/f,S/f)
shutil.copy(R/'website/page-tools.js',S/'page-tools.js');print('Built budget review from original saved summary.')
