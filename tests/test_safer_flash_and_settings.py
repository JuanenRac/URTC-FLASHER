# =============================================================================
# URTC Flasher - tests/test_safer_flash_and_settings.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Settings that are not lost, writes that keep what the head had, a plan that refuses what the update refuses, a full-chip programming that asks before
it writes files that look wrong, and nothing sent when the version of a slave image is unknown."""
from __future__ import annotations

import struct
from pathlib import Path

import pytest

import flasher_config as cfg
import flasher_functions as functions
import flasher_plan
from flasher_protocol import FlashError, URTCFlasher
from flasher_config import APP_FLASH_ADDR

ROOT = Path(__file__).resolve().parents[1]


def test_a_damaged_settings_file_is_kept_and_not_written_over(tmp_path):
    path = Path(cfg.CONFIG_FILE_PATH)
    path.write_text('{"signing_key": "half', encoding="utf-8")
    assert cfg.config_damaged() is True
    assert cfg.save_config({"language": "spanish"}) is False
    assert path.read_text(encoding="utf-8") == '{"signing_key": "half'
    assert Path(str(path) + ".damaged").read_text(encoding="utf-8") == '{"signing_key": "half'


def test_a_missing_or_sound_settings_file_is_not_called_damaged():
    assert cfg.config_damaged() is False
    assert cfg.save_config({"language": "spanish"}) is True
    assert cfg.config_damaged() is False


def test_the_window_says_at_the_start_that_the_settings_are_damaged(qapp_bridge_damaged):
    assert any("CONFIG_DAMAGED" in line or "settings file" in line.lower() for line in qapp_bridge_damaged)


@pytest.fixture()
def qapp_bridge_damaged(monkeypatch):
    qt_flasher = pytest.importorskip("qt_flasher")   # needs PySide6
    Path(cfg.CONFIG_FILE_PATH).write_text("{", encoding="utf-8")
    lines: list[str] = []
    original = qt_flasher.FlasherQtBridge._log

    def keep(self, text, *args, **kwargs):
        lines.append(str(text))
        return original(self, text, *args, **kwargs)

    monkeypatch.setattr(qt_flasher.FlasherQtBridge, "_log", keep)
    qt_flasher.FlasherQtBridge()
    return lines


class _LongHead:
    """A head with a second byte of functions: six bytes of answer to the query 2."""

    def __init__(self):
        self.sent: list[tuple[int, bytes]] = []
        self.can = self
        self.stored, self.stored_ext = 0x01, 0x05

    def send_frame(self, can_id, data=b""):
        self.sent.append((can_id, bytes(data)))
        if bytes(data).startswith(functions.FEATURES_MAGIC):
            self.stored = data[4]
            self.stored_ext = data[5] if len(data) > 5 else 0

    def log(self, _text):
        pass

    def _wait_for(self, _expected_id, timeout=2.0, expected_status_value=None):
        return bytes([self.stored, self.stored, 0xFF, self.stored_ext, self.stored_ext, 0xFF])


def test_writing_one_function_keeps_the_second_byte_of_the_head():
    head = _LongHead()
    after = functions.write_optional_functions(head, True, lambda key, **_kw: key)
    assert after is not None and after["stored_ext"] == 0x05 and head.stored_ext == 0x05


def _image(tmp_path, name, size=6000):
    path = tmp_path / name
    path.write_bytes(struct.pack("<II", 0x20003000, APP_FLASH_ADDR + 0x101) + bytes((i * 7 + 1) % 251 for i in range(size)))
    return str(path)


def test_the_plan_refuses_an_image_whose_version_the_update_cannot_know(tmp_path):
    plan = flasher_plan.build_plan(_image(tmp_path, "image.bin"))
    assert plan["accepted"] is False and plan["problems"]
    assert flasher_plan.build_plan(_image(tmp_path, "image.bin"), version="0.4")["accepted"] is True


class _SlaveBootloader:
    """Answers the version query only: a slave that has an application installed."""

    def __init__(self):
        self.sent: list[int] = []
        self.queue = [(cfg.CAN_ID_SLAVE_VERSION_RESP_1, bytes([1]) + struct.pack(">I", cfg.SLAVE_HARDWARE_ID) + bytes(3)),
                      (cfg.CAN_ID_SLAVE_VERSION_RESP_2, bytes([2, 1]))]

    def send_frame(self, can_id, data=b""):
        self.sent.append(can_id)

    def read_frame(self, timeout=0.05):
        return self.queue.pop(0) if self.queue else None


def test_nothing_is_sent_when_the_version_of_a_slave_image_is_unknown(tmp_path):
    path = tmp_path / "slave.bin"
    path.write_bytes(bytes(range(100)))
    Path(str(path) + ".imgsig").write_text(bytes(76).hex() + "\n", encoding="utf-8")
    peer = _SlaveBootloader()
    with pytest.raises(FlashError):
        URTCFlasher(peer, lambda _line: None).flash_slave(str(path))
    assert cfg.CAN_ID_SLAVE_START_UPDATE not in peer.sent


def test_a_chosen_file_address_becomes_a_path_with_its_blanks_and_accents():
    qt_flasher = pytest.importorskip("qt_flasher")   # needs PySide6
    bridge = qt_flasher.FlasherQtBridge()
    assert Path(bridge.localPath("file:///C:/copies/a%20b/caf%C3%A9.bin")).name == "café.bin"
    assert bridge.localPath("") == ""


def test_the_build_scripts_keep_what_else_is_in_dist():
    bat = (ROOT / "build_exe.bat").read_text(encoding="utf-8", errors="replace").lower()
    sh = (ROOT / "build_exe.sh").read_text(encoding="utf-8")
    assert not any(line.strip() in ("rmdir /s /q dist", "if exist dist rmdir /s /q dist") for line in bat.splitlines())
    assert "rm -rf build dist\n" not in sh
    assert "dist/URTC_Flasher" in sh and r"dist\urtc_flasher.exe" in bat
