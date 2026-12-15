"""Ship a recorded, offline workbench without credentials, application servers or model calls."""
import base64
import json
import os
import re
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
os.environ['SPECTRA_RECORDED']='1'
os.environ.pop('SPECTRA_V1_RESULTS',None)
import app
from corpus import ROOT
from static_bundle import ANALYSIS_PAGES


def build():
    dist=ROOT/'web/dist'
    assets=dist/'assets'
    data={'metrics-v1':app.metrics_v1(),'batch':app.batch(),'metrics':app.metrics(),'review':app.review(),'proof':app.recorded_proof(),
        'examples':app.examples(),'docs?table=7.3.5.1.1-1':app.docs('7.3.5.1.1-1'),
        'status':dict(graph=False,ready=False,model='Recorded demo',articles=984,tables=283,questions=523)}
    encoded=json.dumps(data,ensure_ascii=True).replace('<',r'\u003c')
    page=(dist/'index.html').read_text()
    css=next(assets.glob('index-*.css')).read_text()
    js=next(assets.glob('index-*.js')).read_text()
    def font(m):
        raw=(assets/m[1]).read_bytes()
        return 'url(data:font/woff2;base64,'+base64.b64encode(raw).decode()+')'
    css=re.sub(r'url\(/assets/([\w.-]+\.woff2)\)',font,css)
    page=re.sub(r'<script type="module".*?</script>','',page)
    page=re.sub(r'<link rel="stylesheet"[^>]*>',lambda _: '<style>'+css+'</style>',page)
    assert '</script' not in js.lower()
    page=page.replace('</body>',f'<script>window.spectraData={encoded}</script><script type="module">{js}</script></body>')
    target=ROOT/'offline'
    target.mkdir(exist_ok=True)
    (target/'SPECTRA.html').write_text(page)
    (target/'pilot.html').write_text((dist/'pilot.html').read_text().replace('href="/"','href="./SPECTRA.html"'))
    (target/'ambiguity.html').write_text((dist/'ambiguity.html').read_text().replace('href="./"','href="./SPECTRA.html"'))
    for asset in ('editions.html','sample-audit.csv','scope.txt','explorer.html','walkthrough.mp4'):
        (target/asset).write_bytes((dist/asset).read_bytes())
    for name in ANALYSIS_PAGES:
        html = (dist / name).read_text().replace('./index.html', './SPECTRA.html')
        (target / name).write_text(html)
    with ZipFile(ROOT/'SPECTRA-offline.zip','w',ZIP_DEFLATED) as z:
        for name in (*ANALYSIS_PAGES,'SPECTRA.html','pilot.html','ambiguity.html','editions.html','sample-audit.csv','scope.txt','explorer.html','walkthrough.mp4'):
            z.write(target/name,name)
        for f in (ROOT/'web/node_modules/@fontsource-variable').glob('*/LICENSE*'):
            z.write(f,'licenses/'+f.parent.name+'.txt')


if __name__=='__main__':
    build()
