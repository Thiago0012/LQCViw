"""Fetch only selected public sources. Verify commit and recorded license hashes."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory, NamedTemporaryFile

ROOT = Path(__file__).resolve().parents[1]


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args], text=True, timeout=900).strip()


def acquire(vendor, source, entry):
    name, url = source["name"], source["git"]
    if entry.get("url", url) != url:
        raise ValueError("origem do lock diverge do manifesto")
    revision = entry.get("commit")
    checkout = vendor / name
    with TemporaryDirectory(dir=vendor) as temp:
        repo = checkout if checkout.exists() else Path(temp) / "checkout"
        if not repo.exists():
            repo.mkdir()
            git(repo, "init", "-q")
            git(repo, "remote", "add", "origin", url)
        if git(repo, "remote", "get-url", "origin") != url:
            raise ValueError("origem do checkout diverge do manifesto")
        if git(repo, "status", "--porcelain"):
            raise ValueError("checkout com alterações locais")
        if not checkout.exists():
            git(repo, "fetch", "--depth=1", "origin", revision or "HEAD")
            git(repo, "checkout", "--detach", "FETCH_HEAD")
        commit = git(repo, "rev-parse", "HEAD")
        if revision and commit != revision:
            raise ValueError("checkout local em revisão diferente da fixada")
        hashes = {
            path.name: hashlib.sha256(path.read_bytes()).hexdigest()
            for path in sorted(repo.iterdir()) if path.is_file()
            and path.name.lower().startswith(("license", "copying", "notice", "copyright"))
        }
        if "license_sha256" in entry and hashes != entry["license_sha256"]:
            raise ValueError("arquivos de licença divergentes do lock")
        if repo != checkout:
            repo.rename(checkout)
    return {**entry, "url": url, "commit": commit, "license_sha256": hashes,
            "license_review": entry.get("license_review", "pending")}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--tier", type=int, default=1, choices=(1, 2, 3))
    parser.add_argument("--name", action="append", help="adquirir somente este nome do manifesto")
    parser.add_argument("--list", action="store_true")
    parser.add_argument("--execute", action="store_true")
    parser.add_argument("--lock", type=Path)
    args = parser.parse_args()
    sources = json.loads((ROOT / "docs/MANIFESTO_FONTES.json").read_text())["sources"]
    names = set(args.name or [])
    selected = [s for s in sources if s["git"] and
                (s["name"] in names if names else s["tier"] <= args.tier)]
    if names - {s["name"] for s in selected}:
        parser.error("nome ausente do manifesto Git")
    vendor = ROOT / "vendor"
    lockfile = vendor / "source-lock.json"
    source_lock = args.lock or lockfile
    entries = json.loads(source_lock.read_text()) if source_lock.exists() else {}
    if args.list or not args.execute:
        for src in selected:
            print(src["tier"], src["name"], src["git"], src["license"])
        return 0
    vendor.mkdir(exist_ok=True)
    for src in selected:
        try:
            name = src["name"]
            entries[name] = acquire(vendor, src, entries.get(name, {}))
            print(name, entries[name]["commit"])
        except (OSError, ValueError, subprocess.SubprocessError) as exc:
            print(f"{src['name']}: {exc}", file=sys.stderr)
            return 1
    with NamedTemporaryFile(dir=vendor, mode="w", delete=False, encoding="utf-8") as stream:
        json.dump(entries, stream, indent=2, ensure_ascii=False)
        stream.write("\n")
    Path(stream.name).replace(lockfile)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
