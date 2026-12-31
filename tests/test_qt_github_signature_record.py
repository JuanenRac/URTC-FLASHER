# =============================================================================
# URTC Flasher - tests/test_qt_github_signature_record.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""An image downloaded from the window arrives ready for the check made before flashing, and a missing signature is said."""
import hashlib
import struct
from unittest import mock

import pytest

qt_flasher = pytest.importorskip("qt_flasher")

import flasher_image_trust as trust  # noqa: E402
import flasher_protocol  # noqa: E402
from flasher_config import THIS_HARDWARE_ID  # noqa: E402
from urtc_can import ed25519  # noqa: E402

NAME = "URTC_MAIN_FIRMWARE_v0.8.0.1.bin"
IMAGE = bytes(range(256)) * 3
SEED = hashlib.sha256(b"urtc public development image key v1").digest()


def _record() -> bytes:
    kid = trust.key_id(ed25519.public_key(SEED))
    counter = struct.pack(">I", 7)
    message = b"URTC-IMG-SIG-V1\x00" + trust.header28(IMAGE, THIS_HARDWARE_ID, (0, 8, 0, 1)) + hashlib.sha256(IMAGE).digest() + counter + kid
    return kid + counter + ed25519.sign(SEED, message)


class _Now:
    def __init__(self, target=None, args=(), **_kwargs):
        self.target, self.args = target, args

    def start(self):
        self.target(*self.args)


def _download(monkeypatch, tmp_path, files):
    bridge = qt_flasher.FlasherQtBridge()
    logs: list[str] = []
    bridge._log = logs.append
    entries = [{"name": n, "download_url": "https://github.com/" + n, "size": len(body)} for n, body in files.items()]

    def fake_download(url, dest, log=None, progress_cb=None, expected_size=None):
        with open(dest, "wb") as stream:
            stream.write(files[url.rsplit("/", 1)[1]])

    monkeypatch.setattr(qt_flasher, "FIRMWARE_FOLDER", str(tmp_path))
    monkeypatch.setattr(qt_flasher, "fetch_release", lambda tag=None, log=None, only_firmware=True: ("v0.8.0.1", entries))
    monkeypatch.setattr(qt_flasher, "download_file", fake_download)
    monkeypatch.setattr(qt_flasher.threading, "Thread", _Now)
    bridge.loadRelease("")
    with mock.patch.object(bridge, "scanFirmware"):
        bridge.downloadReleaseFile(NAME)
    return bridge, logs


def test_a_downloaded_image_passes_the_check_made_before_flashing(monkeypatch, tmp_path):
    record = _record().hex().encode() + b"\n"
    bridge, logs = _download(monkeypatch, tmp_path, {NAME: IMAGE, NAME + ".sig": b"s", NAME + ".imgsig": record})
    assert not any(line.startswith("GITHUB_FAILED") for line in logs)
    assert ".imgsig" not in bridge.releaseStatus

    monkeypatch.setattr(flasher_protocol, "IMGSIG_PRECHECK", "refuse")
    flash = flasher_protocol.URTCFlasher(object(), log=lambda _line: None)
    path = str(tmp_path / NAME)
    found = flash._record_for(path)
    assert flash._check_record_signature(path, (tmp_path / NAME).read_bytes(), found, THIS_HARDWARE_ID) == trust.OK


@pytest.mark.parametrize("absent", [".imgsig", ".sig"])
def test_a_release_without_one_of_the_signatures_is_said_in_the_window(monkeypatch, tmp_path, absent):
    files = {NAME: IMAGE, NAME + ".sig": b"s", NAME + ".imgsig": b"00"}
    del files[NAME + absent]
    bridge, logs = _download(monkeypatch, tmp_path, files)
    assert f"GITHUB_FAILED {NAME}{absent}" in logs
    assert NAME + absent in bridge.releaseStatus
