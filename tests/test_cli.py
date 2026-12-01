# SPDX-License-Identifier: Apache-2.0
# Copyright 2026 Pauhu Ltd
import json
import pytest
from pauhu_prov import cli


def mk(tmp_path):
    f = tmp_path / "d.csv"
    f.write_text("a,b\n1,2\n")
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
