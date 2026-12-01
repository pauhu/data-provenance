# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Pauhu Ltd
"""Offline provenance sidecar: record and verify a file's sha256."""
import argparse, datetime, hashlib, json, os, re, sys, tempfile

MAX_SIDECAR = 64 * 1024
DATE_RE = re.compile(r"\d{4}-\d{2}-\d{2}")


def digest(path):
    """sha256 and size read from one open file descriptor."""
    h, n = hashlib.sha256(), 0
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b); n += len(b)
    return h.hexdigest(), n


def _no_dupes(pairs):
    d = {}
    for k, v in pairs:
        if k in d:
            raise ValueError("duplicate key: " + k)
        d[k] = v
    return d


def _finite(t):
    v = float(t)
    if v != v or v in (float("inf"), float("-inf")):
        raise ValueError("non-finite number: " + t)
    return v


def _no_const(c):
    raise ValueError("non-finite number: " + c)


def load_sidecar(side):
    with open(side, "rb") as f:
        raw = f.read(MAX_SIDECAR + 1)
    if len(raw) > MAX_SIDECAR:
        raise ValueError("sidecar too large")
    try:
        rec = json.loads(raw.decode("utf-8"), object_pairs_hook=_no_dupes,
                         parse_constant=_no_const, parse_float=_finite)
    except RecursionError:
        raise ValueError("sidecar nested too deeply")
    if not isinstance(rec, dict):
        raise ValueError("sidecar is not an object")
    if type(rec.get("size")) is not int or not isinstance(rec.get("sha256"), str):
        raise ValueError("sidecar size must be an integer and sha256 a string")
    return rec


def record(path, source, version_date, validation):
    if not DATE_RE.fullmatch(version_date):
        raise ValueError("version date must be YYYY-MM-DD")
    datetime.date.fromisoformat(version_date)
    digest_hex, size = digest(path)
    rec = {
        "source": source,
        "version_date": version_date,
        "retrieved_at": datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "sha256": digest_hex,
        "size": size,
        "validation": validation,
    }
    side = path + ".prov.json"
    if os.path.islink(side):
        raise ValueError("sidecar path is a symlink: " + side)
    body = json.dumps(rec, indent=2) + "\n"
    if len(body.encode("utf-8")) > MAX_SIDECAR:
        raise ValueError("sidecar would exceed 64 KiB")
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(os.path.abspath(side)), prefix=".prov-")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            f.write(body)
        os.replace(tmp, side)
    except BaseException:
        os.unlink(tmp); raise
    return rec


def verify(path):
    rec = load_sidecar(path + ".prov.json")
    digest_hex, size = digest(path)
    return rec["sha256"] == digest_hex and rec["size"] == size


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
    except (OSError, ValueError, KeyError, TypeError) as e:
        print("error: " + str(e), file=sys.stderr); return 2


if __name__ == "__main__":
    sys.exit(main())
