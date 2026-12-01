# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Pauhu Ltd
"""Offline provenance sidecar: record and verify a file's sha256."""
import argparse, datetime, hashlib, json, os, re, sys


def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def record(path, source, version_date, validation):
    datetime.date.fromisoformat(version_date)
    rec = {
        "source": source,
        "version_date": version_date,
        "retrieved_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "sha256": sha256(path),
        "size": os.path.getsize(path),
        "validation": validation,
    }
    with open(path + ".prov.json", "w", encoding="utf-8") as f:
        json.dump(rec, f, indent=2); f.write("\n")
    return rec


def verify(path):
    with open(path + ".prov.json", encoding="utf-8") as f:
        rec = json.load(f)
    return rec["sha256"] == sha256(path) and rec["size"] == os.path.getsize(path)


def main(argv=None):
    p = argparse.ArgumentParser(prog="pauhu-prov")
    sub = p.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("record")
    r.add_argument("file")
    r.add_argument("--source", required=True)
    r.add_argument("--version-date", required=True, help="YYYY-MM-DD")
    r.add_argument("--validation", required=True, choices=["pass", "fail"])
    v = sub.add_parser("verify")
    v.add_argument("file")
    a = p.parse_args(argv)
    try:
        if a.cmd == "record":
            print(json.dumps(record(a.file, a.source, a.version_date, a.validation), indent=2)); return 0
        ok = verify(a.file)
        print("MATCH" if ok else "CHANGED"); return 0 if ok else 1
    except (OSError, ValueError, KeyError) as e:
        print("error: " + str(e), file=sys.stderr); return 2


if __name__ == "__main__":
    sys.exit(main())
