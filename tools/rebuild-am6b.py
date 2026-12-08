"""Build the public update from the verified original X10.6 without a release token."""
import argparse,os,subprocess,tempfile,zipfile,json
from pathlib import Path
try:
    from publish_am6b_stable import prepare,require,filehash
except ModuleNotFoundError:
    from publish import prepare,require,filehash
ORIGINAL='CoreELEC-Amlogic-ng.arm-21.3-Omega_forbxy_X10.6_20261206185330.tar'
UPSTREAM='https://github.com/bxy007/CoreELEC/releases/download/x10.6/'+ORIGINAL
ORIGINAL_HASH='17445ce25c1aa1a21c1ae255a2d53485cd3ba4d57824a2005a9cc69236a6fa05'
def build(bundle,work,original,local_kernel=None,local_kodi=None):
    work.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(dir=work) as staging:
        stage=Path(staging);meta,notes,expected=prepare(bundle,stage)
        for source in expected.values():
            if source.get('kodi_source_from'):
                from kodi_source import build as export_kodi
                export_kodi(stage/'assets'/source['kodi_source_from'],work/source['name'],local_kodi)
            if source.get('kernel_source_from'):
                try:
                    from kernel_source import build as export_kernel
                except ModuleNotFoundError:
                    raise RuntimeError("Missing tools/kernel_source.py")
                export_kernel(stage/'assets'/source['kernel_source_from'], work/source['name'],local_kernel)
        derived=[v for v in expected.values() if v.get('build_from')]
        if not derived:return
        item,=derived
        src=original or (stage/ORIGINAL)
        if not original:
            subprocess.run(['curl','--fail','--silent','--show-error','--location','--retry','3',UPSTREAM,'-o',str(src)],check=True)
        require(src.stat().st_size==351180800 and filehash(src)==ORIGINAL_HASH,'Public X10.6 input differs')
        tool=stage/'bridge';tool.mkdir()
        with zipfile.ZipFile(stage/'assets'/item['build_from']) as z:
            for name in z.namelist():
                path=Path(name)
                require(not path.is_absolute() and '..' not in path.parts,'Invalid public installer member')
            z.extractall(tool)
        subprocess.run(['python3',str(tool/'make_update.py'),str(src.resolve()),'--output-dir',str(work.resolve())],check=True)
        output=work/item['name']
        require(output.is_file() and output.stat().st_size==item['bytes'] and filehash(output)==item['sha256'],'Generated firmware differs from the device-tested update')
        print(output.name,item['sha256'])
if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('bundle',type=Path);parser.add_argument('output',type=Path)
    parser.add_argument('--original',type=Path)
    parser.add_argument('--upstream-kernel-cache',type=Path)
    parser.add_argument('--upstream-kodi-cache',type=Path)
    a=parser.parse_args();build(a.bundle,a.output,a.original,a.upstream_kernel_cache,a.upstream_kodi_cache)
