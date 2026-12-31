# =============================================================================
# URTC Flasher - tests/test_common_copy.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The generated protocol module and the shared vectors are copies: nobody edits them by hand, they do not fall behind
the shared repository when it is next to this one, and the constants this program uses are the generated ones."""
import hashlib
import json
import os
import re
import sys
from pathlib import Path

import pytest

import flasher_config as config
from urtc_can import protocol

ROOT = Path(__file__).resolve().parent.parent
COMMON = ROOT.parent / "URTC-COMMON"
LOCKS = (
    ROOT / "urtc_can" / "urtc_common.lock.json",
    ROOT / "tests" / "fixtures" / "urtc_common.lock.json",
    ROOT / "urtc_ui" / "urtc_common.lock.json",
    ROOT / "assets" / "qml" / "urtc_common.lock.json",
    ROOT / "tools" / "urtc_common.lock.json",
)


def _digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


def _shared_repository():
    """URTC-COMMON next to this one. On a CI runner its absence is a failure, not a skip: a check that never runs would pass with copies of any age."""
    if not COMMON.is_dir():
        message = "URTC-COMMON is not next to this repository"
        if os.environ.get("CI") or os.environ.get("URTC_CI") == "1":
            pytest.fail(message + ": the workflow must check it out before the tests")
        pytest.skip(message)


@pytest.mark.parametrize("lock_path", LOCKS, ids=lambda path: path.parent.name)
def test_a_copied_file_is_not_edited_by_hand(lock_path):
    lock = json.loads(lock_path.read_text(encoding="utf-8"))
    assert lock["files"], "the lock lists no file"
    for name, expected in lock["files"].items():
        assert _digest(lock_path.parent / name) == expected["sha256"], f"{name} differs from the lock: sync it again instead of editing it"


def test_the_copies_have_not_fallen_behind_the_shared_repository():
    _shared_repository()
    lock = json.loads((ROOT / "urtc_can" / "urtc_common.lock.json").read_text(encoding="utf-8"))
    for name, entry in lock["files"].items():
        assert _digest(ROOT / "urtc_can" / name) == _digest(COMMON / entry["from"]), f"urtc_can/{name} fell behind URTC-COMMON: run vendor_copy.py sync again"
    assert _digest(ROOT / "tests" / "fixtures" / "can_conformance_vectors.json") == _digest(COMMON / "conformance" / "can_vectors.json")
    lock = json.loads((ROOT / "urtc_ui" / "urtc_common.lock.json").read_text(encoding="utf-8"))
    for name, entry in lock["files"].items():
        assert _digest(ROOT / "urtc_ui" / name) == _digest(COMMON / entry["from"]), f"urtc_ui/{name} fell behind URTC-COMMON: run vendor_copy.py sync again"


def test_every_identifier_this_program_defines_is_the_generated_one():
    generated = {name: value for name, value in vars(protocol).items() if name.startswith("CAN_ID_")}
    defined = {name: value for name, value in vars(config).items() if name.startswith("CAN_ID_")}
    assert defined, "no identifiers found"
    for name, value in defined.items():
        assert value in generated.values(), f"{name} = {value:#05x} is not an identifier of the specification"


def test_the_magic_payload_and_the_hardware_ids_are_the_generated_ones():
    assert config.ERASE_FRAM_MAGIC == protocol.MAGIC_ERASE_FRAM
    assert config.THIS_HARDWARE_ID == protocol.HARDWARE_ID_MAIN


def test_the_transports_come_from_the_shared_copy():
    import flasher_transports
    from urtc_can import transports

    assert flasher_transports.SLCAN.__mro__[1] is transports.SLCAN
    assert flasher_transports.SocketCAN.__mro__[1] is transports.SocketCAN
    assert flasher_transports.MockCAN is transports.MockCAN
    assert flasher_transports.PythonCAN.__mro__[1] is transports.PythonCAN
    assert flasher_transports.detect_bitrate_listen_only is transports.detect_bitrate_listen_only


def test_socketcan_warnings_are_said_in_the_language_of_the_window():
    import flasher_transports

    said = []

    class _Sock:
        def bind(self, address):
            pass

        def settimeout(self, value):
            pass

    class _Module:
        AF_CAN = SOCK_RAW = CAN_RAW = 0

        def socket(self, *args):
            return _Sock()

    transport = flasher_transports.SocketCAN("can0", log=said.append, socket_module=_Module())
    transport.open_channel(listen_only=True)
    assert said and said[-1] == config._("WARN_SOCKETCAN_LISTEN_ONLY_SOFT", interface="can0")


def test_on_a_runner_a_missing_shared_repository_fails_instead_of_skipping(monkeypatch, tmp_path):
    monkeypatch.setattr(sys.modules[__name__], "COMMON", tmp_path / "nowhere")
    monkeypatch.setenv("CI", "true")
    with pytest.raises(pytest.fail.Exception):
        _shared_repository()
    monkeypatch.delenv("CI")
    monkeypatch.delenv("URTC_CI", raising=False)
    with pytest.raises(pytest.skip.Exception):
        _shared_repository()


def test_every_workflow_job_that_runs_the_tests_checks_out_the_shared_repository_first():
    text = (ROOT / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")
    jobs = re.split(r"(?m)^  (?=[a-z_-]+:$)", text.split("\njobs:\n", 1)[1])
    with_tests = [job for job in jobs if "-m pytest" in job]
    assert with_tests
    for job in with_tests:
        assert "URTC-COMMON.git ../URTC-COMMON" in job and job.index("URTC-COMMON.git") < job.index("-m pytest"), job.splitlines()[0]
