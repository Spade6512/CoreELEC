#!/usr/bin/env python3
"""Check a stable AM6B release delivery and publish its verified GitHub draft."""
import argparse
import errno
import shutil
import hashlib
import json
import os
import re
import subprocess
import sys
import tempfile
from pathlib import Path
from urllib.parse import quote

HEX=re.compile(r"[a-f0-9]{40}")
GH_ENV={**os.environ, "GH_HOST":"github.com", "GH_PROMPT_DISABLED":"1"}
REPO="Spade6512/CoreELEC"
NAME=re.compile(r"[A-Za-z0-9][A-Za-z0-9_.+-]{0,150}")
def require(test,error):
    if not test: raise ValueError(error)
def filehash(path):
    with path.open("rb") as stream: return hashlib.file_digest(stream,"sha256").hexdigest()
def prepare(source,dest,existing_firmware=None):
    meta=json.loads((source/"release.json").read_bytes())
    require(NAME.fullmatch(meta["tag"]) and meta["tag"] not in (".","..") and meta["repository"]==REPO,"Unexpected release identity")
    require(meta["device"]=="AM6B" and meta["status"]=="stable" and len(meta["fixed_issue"].strip())>0,"Missing tested release or fix")
    notes_file=source/"RELEASE.md"
    require(filehash(notes_file)==meta["notes_sha256"],"Release notes checksum mismatch")
    notes=notes_file.read_text().replace("\r\n","\n").strip()
    rows=meta["assets"]
    expected={item["name"]:item for item in rows}
    require(len(expected)==len(rows) and set(meta["primary_assets"])<=set(expected) and meta["primary_assets"],"Missing deliverable or duplicate asset")
    output=dest/"assets"
    output.mkdir()
    for name,item in expected.items():
        if item.get("kodi_source_from"):
            from kodi_source import TARGETS
            require(name in TARGETS and (item["sha256"],item["bytes"])==TARGETS[name][1:] and "parts" not in item,"Unexpected Kodi source identity")
            continue
        if item.get("kernel_source_from"):
            require(name=="Linux-XS10.6_V3-source.tar.gz" and "parts" not in item and "build_from" not in item,"Unexpected kernel source archive")
            require(item["sha256"]=="c84a47c4409766226225972c54b3ae6dfbdeda0aaad0bf2e3db8579302fc29d8" and item["bytes"]==181142449,"Unexpected kernel source identity")
            continue
        if item.get("build_from"):
            require(NAME.fullmatch(name) and name.endswith(".tar") and "parts" not in item,"Unexpected derived update")
            continue
        require(NAME.fullmatch(name) and not (output/name).exists() and item["parts"],"Invalid release asset")
        with (output/name).open("xb") as target:
            for index,part in enumerate(item["parts"]):
                key=f"{name}.part{index:04d}"
                require(part["name"]==key,"Unexpected or missing piece")
                part_path=source/"parts"/key
                require(part_path.resolve().is_relative_to(source.resolve()) and not part_path.is_symlink(),"Unexpected piece path")
                data=part_path.read_bytes()
                require(len(data)==part["bytes"] and hashlib.sha256(data).hexdigest()==part["sha256"],"Invalid asset piece")
                target.write(data)
        require((output/name).stat().st_size==item["bytes"] and filehash(output/name)==item["sha256"],"Invalid assembled asset")
    require({f.name for f in (source/"parts").iterdir()}=={p["name"] for r in rows for p in r.get("parts",[])},"Unexpected extra pieces")
    derivations=[r for r in rows if r.get("build_from")]
    require(len(derivations)<=1,"Only one complete firmware update per release")
    kernel_archives=[r for r in rows if r.get("kernel_source_from")]
    require(len(kernel_archives)<=1,"Unexpected number of kernel source archives")
    kodi_archives=[r for r in rows if r.get("kodi_source_from")]
    require(len(kodi_archives)<=1,"Only one full Kodi source is used per release")
    for item in derivations+kernel_archives+kodi_archives:
        installer=item.get("build_from") or item.get("kernel_source_from") or item["kodi_source_from"]
        require(installer in expected and not expected[installer].get("build_from") and not expected[installer].get("kernel_source_from") and not expected[installer].get("kodi_source_from") and (installer.endswith(".zip") or (item in kodi_archives and installer.endswith(".patch.xz"))),"Unknown installer")
        if existing_firmware:
            f=existing_firmware/item["name"]
            require(f.is_file() and not f.is_symlink() and f.stat().st_size==item["bytes"] and filehash(f)==item["sha256"],"Rebuilt release attachment differs")
            try:
                os.link(f,output/item["name"])
            except OSError as error:
                if error.errno!=errno.EXDEV:raise
                shutil.copyfile(f,output/item["name"])
            require(filehash(output/item["name"])==item["sha256"],"Release attachment transfer verification failed")
    return meta,notes,expected
def gh(args, body=None):
    result = subprocess.run(["gh", *args], input=body, text=True, capture_output=True, env=GH_ENV)
    if result.returncode:
        raise RuntimeError(result.stderr.strip() or "GitHub CLI request failed")
    return result.stdout


def api(path, payload=None, pages=False, method="GET"):
    if pages:
        # These list endpoints request per_page=100. Iterate without a CLI-version-specific slurp flag.
        combined = []
        number = 1
        while True:
            page = api(path + "&page=" + str(number))
            require(isinstance(page, list), "Unexpected GitHub paginated response")
            combined.extend(page)
            if len(page) < 100:
                return combined
            number += 1
    args = ["api", "--hostname", "github.com", "--method", method, path]
    if payload is not None:
        args.extend(["--input", "-"])
    return json.loads(gh(args, None if payload is None else json.dumps(payload, ensure_ascii=False)))


def tag_target(repo):
    prefix = f"repos/{repo}/git"
    refs = api(f"{prefix}/matching-refs/tags/{TAG}")
    exact = next((r for r in refs if r["ref"] == "refs/tags/" + TAG), None)
    if not exact:
        return None
    obj = exact["object"]
    visited = set()
    while obj["type"] == "tag":
        require(obj["sha"] not in visited, "Circular annotated tag")
        visited.add(obj["sha"])
        obj = api(f"{prefix}/tags/{obj['sha']}")["object"]
    require(obj["type"] == "commit" and HEX.fullmatch(obj["sha"]), "Tag does not point to a commit")
    return obj["sha"]


def release(repo):
    return next((r for r in api(f"repos/{repo}/releases?per_page=100", pages=True)
                 if r["tag_name"] == TAG), None)


def reconcile(action, lookup):
    # A concurrent publisher or lost response can leave the desired object in place.
    try:
        action()
    except RuntimeError:
        got = lookup()
        if not got:
            raise
        return got
    return lookup()


def remote_digest(repo, asset):
    if asset.get("digest"):
        return asset["digest"]
    # Older assets may lack a server digest. Hash the actual authenticated download.
    cmd = ["gh", "api", "--hostname", "github.com", f"repos/{repo}/releases/assets/{asset['id']}",
           "-H", "Accept: application/octet-stream"]
    digest = hashlib.sha256()
    length = 0
    with subprocess.Popen(cmd, stdout=subprocess.PIPE, env=GH_ENV) as download:
        for block in iter(lambda: download.stdout.read(1024 * 1024), b""):
            digest.update(block)
            length += len(block)
        require(download.wait() == 0 and length == asset["size"], "Incomplete GitHub asset download")
    return "sha256:" + digest.hexdigest()


def list_assets(repo, release_id):
    assets = api(f"repos/{repo}/releases/{release_id}/assets?per_page=100", pages=True)
    result = {a["name"]: a for a in assets}
    require(len(result) == len(assets), "Duplicate remote asset names")
    return result


def verify_asset(repo, item, wanted):
    require(item["state"] == "uploaded" and item["size"] == wanted["bytes"] and
            remote_digest(repo, item) == "sha256:" + wanted["sha256"], "Remote asset differs: " + wanted["name"])


def verify_metadata(rel, notes):
    require(rel is not None and rel.get("name") == TITLE and rel["tag_name"] == TAG and
            (rel.get("body") or "").replace("\r\n", "\n").strip() == notes,
            "Existing release title, body or tag differs")


def publish(repo, branch, commit, root, notes, expected):
    require(re.fullmatch(r"[A-Za-z0-9-]+/[A-Za-z0-9_.-]+", repo), "Invalid GitHub owner/repository")
    info = api("repos/" + repo)
    require(info["full_name"].casefold() == repo.casefold() and not info["private"] and
            not info.get("archived") and info.get("permissions", {}).get("push", True),
            "An authenticated, writable, public project repository is required")
    branch = branch or info["default_branch"]
    require(branch, "Target repository has no default branch")
    head = api(f"repos/{repo}/branches/{quote(branch, safe='')}")["commit"]["sha"]
    require(HEX.fullmatch(head), "Target branch has no verifiable commit")
    current = tag_target(repo)
    target = commit or current or head
    require(HEX.fullmatch(target), "Use a full 40-character commit SHA")
    require(not current or current == target, "Existing tag points to a different commit")
    if head != target:
        res = api(f"repos/{repo}/compare/{target}...{head}")
        require(res["status"] in {"ahead", "identical"}, "Target commit is outside the selected branch history")
    print(f"Target github.com/{repo} branch {branch}, tag {TAG}, commit {target}", flush=True)
    rel = release(repo)
    if rel:
        verify_metadata(rel, notes)
    if not current:
        confirmed = reconcile(lambda: api(f"repos/{repo}/git/refs", {"ref": "refs/tags/" + TAG, "sha": target},
                                          method="POST"), lambda: tag_target(repo))
        require(confirmed == target, "Tag creation did not produce the verified target")
    if not rel:
        rel = reconcile(lambda: api(f"repos/{repo}/releases", {"tag_name": TAG, "target_commitish": target,
                         "name": TITLE, "body": notes, "draft": True}, method="POST"), lambda: release(repo))
    verify_metadata(rel, notes)
    rid = rel["id"]
    old = list_assets(repo, rid)
    require(set(old) <= set(expected), "Unexpected existing release attachment")
    for name, item in old.items():
        verify_asset(repo, item, expected[name])
    for name in sorted(set(expected) - set(old)):
        require(rel["draft"], "Published release has a missing attachment: " + name)
        item = reconcile(lambda: gh(["release", "upload", TAG, str(root / "assets" / name),
                                    "--repo", "github.com/" + repo]), lambda: list_assets(repo, rid).get(name))
        require(item, "Upload did not produce an asset: " + name)
        verify_asset(repo, item, expected[name])
    def verify_set():
        items = list_assets(repo, rid)
        require(set(items) == set(expected), "Remote asset set differs")
        for name, row in expected.items():
            verify_asset(repo, items[name], row)
    verify_set()
    require(tag_target(repo) == target, "Remote tag moved before publication")
    if rel["draft"]:
        # Fetch the current metadata again so a concurrent edit cannot be silently approved.
        verify_metadata(api(f"repos/{repo}/releases/{rid}"), notes)
        api(f"repos/{repo}/releases/{rid}", {"draft": False}, method="PATCH")
    final = api(f"repos/{repo}/releases/{rid}")
    verify_metadata(final, notes)
    require(not final["draft"] and tag_target(repo) == target, "Published release or tag could not be confirmed")
    verify_set()
    return final["html_url"]



def main():
    global TAG,TITLE
    parser=argparse.ArgumentParser()
    parser.add_argument("--bundle",type=Path,required=True)
    parser.add_argument("--publish",action="store_true")
    parser.add_argument("--firmware-dir",type=Path)
    args=parser.parse_args()
    with tempfile.TemporaryDirectory() as folder:
        dest=Path(folder)
        meta,notes,expected=prepare(args.bundle,dest,args.firmware_dir)
        require(set(expected)=={f.name for f in (dest/"assets").iterdir()},"Missing firmware from the verified staging area")
        TAG,TITLE=meta["tag"],meta["title"]
        print("Verified",TAG,*(name+" "+r["sha256"] for name,r in expected.items()),sep="\n")
        if args.publish:
            target=os.environ["GITHUB_SHA"]
            require(os.environ.get("GITHUB_REPOSITORY")==REPO and os.environ.get("GITHUB_REF")=="refs/heads/main" and HEX.fullmatch(target), "Unexpected GitHub target")
            print(publish(REPO,"main",target,dest,notes,expected))
if __name__=="__main__":
    main()
