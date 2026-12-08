"""Recreate the complete project Kodi source archive from the pinned public upstream tree."""
import gzip
import hashlib
import lzma
import os
from pathlib import Path
import shutil
import subprocess
import tempfile

UPSTREAM='https://github.com/xbmc/xbmc.git'
COMMIT='d1a1d48c3cb3722d39264ffdd8132f755ffecd27'
UPSTREAM_TREE='5d49868315eb0420aca63eedd4733a9f3fcd884d'
TARGETS={
 'Kodi-XS10.6-PGS-reselect-source.tar.gz':('885e829c17a9ee06367933cac90d11c48639389b','b6db5645795b072d4b5743bcf9badf08a6f96ec6e578fab1e61f5231e9a9e5c0',43545516),
 'Kodi-XS10.6-HDR10-PGS-interior-source.tar.gz':('2fae2fdffb21b52e670e25a08be8ae3906fc7b18','6e5156433cd78686077f2f83829dbe0d4b5bbbbc839a726fedec3bfd6cafedab',43554831)}
def build(patch,out,local=None):
    if out.name not in TARGETS or out.exists():raise ValueError('Unexpected Kodi archive')
    tree,digest,size=TARGETS[out.name]
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        r=Path(tmp);repo=r/'git';repo.mkdir()
        cmd=['git','-C',str(repo)]
        def git(*args):
            return subprocess.check_output([*cmd,*args],text=True).strip()
        git('init','--quiet')
        git('fetch','--quiet','--depth=1',str(local.resolve()) if local else UPSTREAM,COMMIT)
        if git('rev-parse','FETCH_HEAD^{tree}')!=UPSTREAM_TREE:raise ValueError('Wrong Kodi upstream tree')
        git('read-tree',UPSTREAM_TREE)
        subprocess.run([*cmd,'apply','--cached','--binary','--whitespace=nowarn','-'],input=lzma.decompress(patch.read_bytes()),check=True)
        if git('write-tree')!=tree:raise ValueError('Wrong downstream Kodi tree')
        arc=r/'full.gz'
        with arc.open('xb') as output,gzip.GzipFile(filename='',fileobj=output,mode='wb',mtime=0,compresslevel=4) as compressed:
            with subprocess.Popen([*cmd,'archive','--format=tar','--mtime=@1796688000',tree],stdout=subprocess.PIPE) as proc:
                shutil.copyfileobj(proc.stdout,compressed)
                if proc.wait():raise RuntimeError('Git source archive failed')
        with arc.open('rb') as stream:
            if arc.stat().st_size!=size or hashlib.file_digest(stream,'sha256').hexdigest()!=digest:raise ValueError('Wrong complete Kodi archive identity')
        os.link(arc,out)
        print('Verified complete Kodi source archive',out.name,digest)
if __name__=='__main__':
    import argparse
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('patch',type=Path);parser.add_argument('out',type=Path);parser.add_argument('--upstream-cache',type=Path)
    a=parser.parse_args();build(a.patch,a.out,a.upstream_cache)
