#!/usr/bin/env python3
"""Fetch spectral source data into spectral/.cache (never committed). Stdlib only.

  fetch.py --list                  sources, status, licence
  fetch.py --dry-run               resolve sizes live (Zenodo/GitHub APIs), report blockers; writes nothing
  fetch.py <id> [<id> ...]         fetch (idempotent, SHA-256 recorded in .cache/checksums.json)
  fetch.py --check                 verify cached files against recorded checksums

Only sources whose fetch entry is present and whose licence is not 'unknown' are fetched by default;
pass --force-unknown to fetch an unknown-licence source for local inspection (still never committed).
Budget: refuses a single file over 1 GiB or a total over 5 GiB (ask first).
"""
import argparse, hashlib, json, os, subprocess, sys, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CACHE = os.path.join(ROOT, ".cache")
CFG = json.load(open(os.path.join(ROOT, "config", "sources.json")))
SUMS = os.path.join(CACHE, "checksums.json")
GIB = 1 << 30


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def load_sums():
    return json.load(open(SUMS)) if os.path.exists(SUMS) else {}


def api(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": "lightusd-assets-fetch"}), timeout=60) as r:
        return json.load(r)


def zenodo_files(rec):
    d = api(f"https://zenodo.org/api/records/{rec}")
    return d, [(f["key"], f["size"], f["links"]["self"], f.get("checksum")) for f in d["files"]]


def download_parallel(url, dest, size, streams=4, block=8 << 20):
    """Ranged parallel download (a few connections: Zenodo throttles single streams to tens of KB/s). Resumable per block."""
    import concurrent.futures
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    part = dest + ".part"
    done = part + ".done"
    have = set(open(done).read().split()) if os.path.exists(done) else set()
    with open(part, "ab") as f:
        f.truncate(size)
    blocks = [(i, i * block, min(size, (i + 1) * block) - 1) for i in range((size + block - 1) // block) if str(i) not in have]
    import threading
    lock = threading.Lock()

    def one(b):
        i, a, z = b
        for attempt in range(5):
            try:
                req = urllib.request.Request(url, headers={"User-Agent": "lightusd-assets-fetch", "Range": f"bytes={a}-{z}"})
                with urllib.request.urlopen(req, timeout=120) as r:
                    data = r.read()
                if len(data) != z - a + 1:
                    raise IOError("short block")
                with lock:
                    with open(part, "r+b") as f:
                        f.seek(a); f.write(data)
                    with open(done, "a") as d:
                        d.write(f"{i}\n")
                return
            except Exception:
                if attempt == 4: raise
    with concurrent.futures.ThreadPoolExecutor(streams) as ex:
        list(ex.map(one, blocks))
    os.replace(part, dest)
    if os.path.exists(done): os.remove(done)


def download(url, dest, expect_md5=None, size=0):
    if size > (32 << 20):
        download_parallel(url, dest, size)
        if expect_md5 and expect_md5.startswith("md5:"):
            m = hashlib.md5()
            with open(dest, "rb") as f:
                for b in iter(lambda: f.read(1 << 20), b""): m.update(b)
            if m.hexdigest() != expect_md5[4:]: raise SystemExit(f"md5 mismatch for {dest}")
        return
    os.makedirs(os.path.dirname(dest), exist_ok=True)
    part = dest + ".part"
    have = os.path.getsize(part) if os.path.exists(part) else 0
    req = urllib.request.Request(url, headers={"User-Agent": "lightusd-assets-fetch", **({"Range": f"bytes={have}-"} if have else {})})
    with urllib.request.urlopen(req, timeout=120) as r, open(part, "ab" if have and r.status == 206 else "wb") as o:
        while True:
            b = r.read(1 << 20)
            if not b:
                break
            o.write(b)
    if expect_md5 and expect_md5.startswith("md5:"):
        m = hashlib.md5(open(part, "rb").read()).hexdigest()
        if m != expect_md5[4:]:
            raise SystemExit(f"md5 mismatch for {dest}")
    os.replace(part, dest)


def cmd_list():
    for s in CFG["sources"]:
        print(f"{s['id']:22} {s['priority']} {s['status']:15} {s['data_license']:28} {s['name']}")


def cmd_dry():
    total = 0
    for s in CFG["sources"]:
        f = s.get("fetch")
        line = f"{s['id']:22} {s['status']:15} licence={s['data_license']}"
        if f and f["type"] == "zenodo":
            try:
                d, files = zenodo_files(f["record"])
                sz = sum(x[1] for x in files)
                big = [x[0] for x in files if x[1] > GIB]
                line += f"  zenodo {f['record']}: {len(files)} files {sz/1e6:.1f} MB, record licence {d['metadata'].get('license',{}).get('id')}"
                if big: line += f" BLOCKER >1GiB: {big}"
                if s["handling"] in ("convert",): total += sz
            except Exception as e:
                line += f"  zenodo lookup failed: {e}"
        elif f and f["type"] == "git":
            try:
                repo = f["repo"].split("github.com/")[1]
                size_kb = api(f"https://api.github.com/repos/{repo}")["size"]
                line += f"  git {repo}: ~{size_kb/1024:.0f} MB"
                if s["handling"] == "convert": total += size_kb * 1024
            except Exception as e:
                line += f"  github lookup failed: {e}"
        if s["handling"] in ("metadata", "script") and s["status"] != "verified":
            line += f"  [{s['handling']}] {s['reason']}"
        print(line)
    print(f"\nestimated download for convert sources: {total/1e6:.1f} MB (budget 5 GiB)")


def cmd_fetch(ids, force_unknown, only=None):
    sums = load_sums()
    by = {s["id"]: s for s in CFG["sources"]}
    for i in ids:
        s = by[i]; f = s.get("fetch")
        if not f:
            print(f"{i}: no fetch recipe ({s['status']}: {s['reason']})"); continue
        if s["data_license"] == "unknown" and not force_unknown:
            print(f"{i}: licence unknown; not fetching (use --force-unknown for local inspection only)"); continue
        dest = os.path.join(CACHE, f["dest"])
        if f["type"] == "git":
            if not os.path.isdir(dest):
                os.makedirs(CACHE, exist_ok=True)
                subprocess.run(["git", "clone", "-q", "--depth", "1", f["repo"], dest], check=True)
            rev = subprocess.run(["git", "-C", dest, "rev-parse", "HEAD"], capture_output=True, text=True, check=True).stdout.strip()
            sums[i] = {"git": f["repo"], "rev": rev, "pinned_rev": f.get("rev")}
            print(f"{i}: {rev}" + ("" if rev == f.get("rev") else "  (differs from pinned rev; update sources.json)"))
        elif f["type"] == "zenodo":
            d, files = zenodo_files(f["record"])
            if (not only and sum(x[1] for x in files) > 5 * GIB) or any(x[1] > GIB for x in files):
                print(f"{i}: over the download budget; ask before fetching"); continue
            rec = sums.get(i, {}).get("files", {}) if only else {}
            for key, size, url, md5 in files:
                if only and key not in only: continue
                p = os.path.join(dest, key)
                if not (os.path.exists(p) and os.path.getsize(p) == size):
                    download(url, p, md5, size)
                rec[key] = {"bytes": size, "sha256": sha256(p), "url": url}
            json.dump(d, open(os.path.join(dest, "record.json"), "w"))
            sums[i] = {"zenodo": f["record"], "files": rec}
            print(f"{i}: {len(rec)} files")
    os.makedirs(CACHE, exist_ok=True)
    json.dump(sums, open(SUMS, "w"), indent=1)


def cmd_check():
    bad = 0
    for i, e in load_sums().items():
        for k, v in e.get("files", {}).items():
            p = os.path.join(CACHE, next(s["fetch"]["dest"] for s in CFG["sources"] if s["id"] == i), k)
            ok = os.path.exists(p) and sha256(p) == v["sha256"]
            bad += not ok
            print(("ok   " if ok else "FAIL ") + p)
    sys.exit(1 if bad else 0)


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("ids", nargs="*"); a.add_argument("--list", action="store_true"); a.add_argument("--dry-run", action="store_true")
    a.add_argument("--only", action="append", help="zenodo: fetch only this file name (repeatable)"); a.add_argument("--check", action="store_true"); a.add_argument("--force-unknown", action="store_true")
    o = a.parse_args()
    if o.list: cmd_list()
    elif o.dry_run: cmd_dry()
    elif o.check: cmd_check()
    elif o.ids: cmd_fetch(o.ids, o.force_unknown, o.only)
    else: a.print_help()
