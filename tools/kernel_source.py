"""Reconstruct the complete XS10.6 V3 boot-kernel source from the recorded public revision."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tempfile
import zipfile

UPSTREAM = "https://github.com/bxy007/linux-amlogic.git"
COMMIT = "6f248e204560382f23ad69f4d9f0b38a69734f4a"
TREE = "f1f6d755965f46ca037f1ebd5931691fb2650a72"
SOURCE = "Linux-XS10.6_V3-source.tar.gz"
HASH = "c84a47c4409766226225972c54b3ae6dfbdeda0aaad0bf2e3db8579302fc29d8"
SIZE = 181142449

def git(repo, *args):
    return subprocess.check_output(["git","-C",str(repo),*args], text=True).strip()

def build(materials, out, local=None):
    if out.name != SOURCE or out.exists():
        raise ValueError("Choose a new output file named "+SOURCE)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        root=Path(tmp)
        repo=root/"kernel"
        repo.mkdir()
        git(repo,"init","--quiet")
        git(repo,"fetch","--quiet","--depth=1",str(local.resolve()) if local else UPSTREAM,COMMIT)
        with zipfile.ZipFile(materials) as inp:
            series=json.loads(inp.read("kernel/series.json"))
            if (series["upstream_repo"],series["upstream_commit"])!=("bxy007/linux-amlogic",COMMIT):
                raise ValueError("Unexpected kernel provenance")
            if git(repo,"rev-parse","FETCH_HEAD^{tree}")!=series["upstream_tree"]:
                raise ValueError("Unexpected kernel base tree")
            git(repo,"checkout","--quiet","--detach","FETCH_HEAD")
            current=series["upstream_tree"]
            for step in series["steps"]:
                name=step["file"]
                if not re.fullmatch(r"[0-9]{3}-[a-zA-Z0-9.\-]+\.patch",name):
                    raise ValueError("Bad patch filename")
                blob=inp.read("kernel/"+name)
                if hashlib.sha256(blob).hexdigest()!=step["sha256"] or step["parent_tree"]!=current:
                    raise ValueError("Unexpected input to "+name)
                path=root/name
                path.write_bytes(blob)
                git(repo,"apply","--index","--whitespace=nowarn",str(path))
                current=git(repo,"write-tree")
                if current!=step["result_tree"]:
                    raise ValueError("Result differs after "+name)
            if current!=TREE:
                raise ValueError("Unexpected final boot-kernel tree")
        archive=root/"export.gz"
        with archive.open("xb") as writer:
            with subprocess.Popen(["git","-C",str(repo),"archive","--format=tar","--mtime=@1796737604",TREE],
                                  stdout=subprocess.PIPE) as source:
                try:
                    proc=subprocess.Popen(["gzip","-n","-2"],stdin=source.stdout,stdout=writer)
                    source.stdout.close()
                    if proc.wait() or source.wait():
                        raise RuntimeError("Unable to produce kernel source archive")
                finally:
                    if source.poll() is None:source.terminate()
        with archive.open("rb") as stream:
            if archive.stat().st_size!=SIZE or hashlib.file_digest(stream,"sha256").hexdigest()!=HASH:
                raise ValueError("Complete kernel source differs from the independently verified archive")
        os.link(archive, out)
        print("Verified complete boot-kernel source",TREE,HASH)
if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("materials",type=Path)
    parser.add_argument("output",type=Path)
    parser.add_argument("--upstream-cache",type=Path)
    a=parser.parse_args()
    build(a.materials,a.output,a.upstream_cache)
