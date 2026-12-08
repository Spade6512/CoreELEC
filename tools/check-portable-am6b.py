"""Independently reconstruct the exact full firmware with the portable Python installer."""
from pathlib import Path
import hashlib,json,subprocess,sys,tempfile,urllib.request,zipfile
from contextlib import closing
ORIGINAL='CoreELEC-Amlogic-ng.arm-21.3-Omega_forbxy_X10.6_20261206185330.tar'
URL='https://github.com/bxy007/CoreELEC/releases/download/x10.6/'+ORIGINAL
BASE_HASH='17445ce25c1aa1a21c1ae255a2d53485cd3ba4d57824a2005a9cc69236a6fa05'
def digest(p):
 with p.open('rb') as f:return hashlib.file_digest(f,'sha256').hexdigest()
def run(bundle,base=None):
 meta=json.loads((bundle/'release.json').read_bytes())
 assets={a['name']:a for a in meta['assets']}
 wanted=[a for a in assets.values() if a.get('build_from')]
 if not wanted:return
 item,=wanted;portable=assets[meta['portable_installer']]
 if not portable['name'].endswith('-portable-updater.zip') or not item['name'].endswith('.tar'):raise ValueError('Unexpected asset names')
 with tempfile.TemporaryDirectory() as td:
  r=Path(td);z=r/'kit.zip';folder=r/'kit';folder.mkdir()
  with z.open('xb') as f:
   for i,p in enumerate(portable['parts']):
    n=portable['name']+f'.part{i:04d}'
    if p['name']!=n:raise ValueError('Unexpected package part')
    raw=(bundle/'parts'/n).read_bytes()
    if len(raw)!=p['bytes'] or hashlib.sha256(raw).hexdigest()!=p['sha256']:raise ValueError('Invalid bytes')
    f.write(raw)
  if z.stat().st_size!=portable['bytes'] or digest(z)!=portable['sha256']: raise ValueError('Incorrect installer')
  with zipfile.ZipFile(z) as archive:
   for n in archive.namelist():
    if Path(n).name!=n:raise ValueError('Unexpected installer member')
   archive.extractall(folder)
  if base is None:
   base=r/ORIGINAL
   with closing(urllib.request.urlopen(URL,timeout=180)) as res,base.open('xb') as f:
    while buf:=res.read(1<<20):f.write(buf)
  if base.stat().st_size!=351180800 or digest(base)!=BASE_HASH:raise ValueError('Incorrect upstream original')
  subprocess.run([sys.executable,str(folder/'prepare_update.py'),str(base),'--output-dir',str(r)],check=True)
  out=r/item['name']
  if out.stat().st_size!=item['bytes'] or digest(out)!=item['sha256']:raise ValueError('Incorrect complete firmware')
  print('Portable reconstruction verified:',out.name,out.stat().st_size,digest(out))
if __name__=='__main__':run(Path(sys.argv[1]))
