# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Pauhu Ltd
import json
import pytest
from pauhu_prov import cli


def mk(tmp_path):
    f = tmp_path / "d.csv"
    f.write_bytes(b"a,b\n1,2\n")
    return str(f)


def test_record_and_verify(tmp_path):
    f = mk(tmp_path)
    assert cli.main(["record", f, "--source", "S", "--version-date", "2026-01-02", "--validation", "pass"]) == 0
    rec = json.load(open(f + ".prov.json"))
    assert set(rec) == {"source", "version_date", "retrieved_at", "sha256", "size", "validation"}
    assert rec["retrieved_at"].endswith("Z") and rec["size"] == 8
    assert cli.main(["verify", f]) == 0


def test_tampered_file_fails(tmp_path):
    f = mk(tmp_path)
    cli.main(["record", f, "--source", "S", "--version-date", "2026-01-02", "--validation", "pass"])
    data = open(f, "rb").read()
    open(f, "wb").write(data[:-2] + b"9\n")  # same length, different bytes
    assert cli.main(["verify", f]) == 1


def test_bad_date_rejected(tmp_path):
    assert cli.main(["record", mk(tmp_path), "--source", "S", "--version-date", "02-01-2026", "--validation", "pass"]) == 2


def test_verify_without_sidecar(tmp_path):
    assert cli.main(["verify", mk(tmp_path)]) == 2


def test_symlink_sidecar_refused_and_data_kept(tmp_path):
    f = mk(tmp_path)
    import os
    os.symlink(f, f + ".prov.json")
    assert cli.main(["record", f, "--source", "S", "--version-date", "2026-01-02", "--validation", "pass"]) == 2
    assert open(f).read() == "a,b\n1,2\n"


@pytest.mark.parametrize("d", ["2026-1-02", "2026-01-02x", "20260102", "2026-W01-1"])
def test_loose_dates_rejected(tmp_path, d):
    assert cli.main(["record", mk(tmp_path), "--source", "S", "--version-date", d, "--validation", "pass"]) == 2


@pytest.mark.parametrize("body", ['[1]', '{"sha256":"x","sha256":"y","size":8}', '{"sha256":"x","size":NaN}',
                                  '{"sha256":"x","size":Infinity}', '{"pad":"' + "a" * 70000 + '"}'])
def test_bad_sidecar_rejected(tmp_path, body):
    f = mk(tmp_path)
    open(f + ".prov.json", "w").write(body)
    assert cli.main(["verify", f]) == 2


FULL = '{"source":"S","version_date":"2026-01-02","retrieved_at":"2026-01-02T00:00:00Z","validation":"pass",'


@pytest.mark.parametrize("body", [FULL + '"sha256":"x","size":8,"deep":' + '[' * 10000 + ']' * 10000 + '}',
                                  FULL + '"sha256":"x","size":8,"extra":1e999}',
                                  FULL + '"sha256":"x","size":true}', FULL + '"sha256":"x","size":8.0}',
                                  FULL + '"sha256":"x","size":8,"pad":"' + "a" * 70000 + '"}'])
def test_round2_bad_sidecars(tmp_path, body):
    f = mk(tmp_path)
    open(f + ".prov.json", "w").write(body)
    assert cli.main(["verify", f]) == 2


def test_bool_size_does_not_match_one_byte_file(tmp_path):
    f = tmp_path / "one"
    f.write_bytes(b"x")
    import hashlib
    h = hashlib.sha256(b"x").hexdigest()
    open(str(f) + ".prov.json", "w").write(FULL + '"sha256":"' + h + '","size":true}')
    assert cli.main(["verify", str(f)]) == 2


def test_oversize_write_refused(tmp_path):
    f = mk(tmp_path)
    assert cli.main(["record", f, "--source", "s" * 70000, "--version-date", "2026-01-02", "--validation", "pass"]) == 2
    import os
    assert not os.path.exists(f + ".prov.json")


def test_written_sidecar_is_exact_bytes(tmp_path):
    f = mk(tmp_path)
    assert cli.main(["record", f, "--source", "s", "--version-date", "2026-01-02", "--validation", "pass"]) == 0
    assert b"\r\n" not in open(f + ".prov.json", "rb").read()


def test_crlf_text_mode_cannot_push_sidecar_over_cap(tmp_path, monkeypatch):
    f = mk(tmp_path)
    args = ["record", f, "--version-date", "2026-01-02", "--validation", "pass", "--source"]
    assert cli.main(args + ["s"]) == 0
    base = len(open(f + ".prov.json", "rb").read())
    src = "s" * (cli.MAX_SIDECAR - base + 1)  # LF body is exactly 64 KiB
    real = cli.os.fdopen

    def crlf_fdopen(fd, mode="r", *a, **k):
        if "b" not in mode:
            k["newline"] = "\r\n"
        return real(fd, mode, *a, **k)
    monkeypatch.setattr(cli.os, "fdopen", crlf_fdopen)
    assert cli.main(args + [src]) == 0
    assert len(open(f + ".prov.json", "rb").read()) == cli.MAX_SIDECAR
    assert cli.main(["verify", f]) == 0
