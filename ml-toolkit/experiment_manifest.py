"""Fingerprint explicitly selected local experiment artifacts with SHA-256.

Run: python experiment_manifest.py root model.json inputs.jsonl
To verify later, supply --expected saved.json. Paths must refer to regular
files beneath root; directories, absolute paths and escaping symlinks fail.
The manifest proves byte identity only, not model provenance or reproducibility.
Do not publish manifests containing private file names.
"""
import argparse
import hashlib
import json
from pathlib import Path


def manifest(root, names):
    root = Path(root).resolve(strict=True)
    result = {}
    for name in names:
        rel = Path(name)
        if rel.is_absolute() or ".." in rel.parts:
            raise ValueError("relative paths inside root required")
        target = (root / rel).resolve(strict=True)
        if not target.is_relative_to(root) or not target.is_file() or rel.as_posix() in result:
            raise ValueError("duplicate, non-file or escaping path")
        digest = hashlib.sha256()
        n = 0
        with target.open("rb") as stream:
            for block in iter(lambda: stream.read(1024*1024), b""):
                digest.update(block)
                n += len(block)
        result[rel.as_posix()] = dict(bytes=n, sha256=digest.hexdigest())
    if not result:
        raise ValueError("at least one artifact required")
    return {"files": dict(sorted(result.items()))}


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("root")
    p.add_argument("files", nargs="+")
    p.add_argument("--expected")
    args = p.parse_args()
    try:
        result = manifest(args.root, args.files)
        expected = json.loads(Path(args.expected).read_text(encoding="utf-8")) if args.expected else None
    except (OSError, ValueError) as e:
        p.exit(2, f"{e}\n")
    print(json.dumps(result, indent=2))
    return int(args.expected is not None and result != expected)


if __name__ == "__main__":
    raise SystemExit(main())
