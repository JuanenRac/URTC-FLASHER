# =============================================================================
# URTC Flasher - tests/test_refused_image_sends_nothing.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""An image that is going to be refused must not cost the board anything: no F-RAM erase (0x192, it cannot be undone) and no request to restart into a bootloader
(0x7F0 for the main board, 0x210 for the expansion slave, both stop the tool that is working). No hardware: the bus only writes down what is sent."""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest

import flasher_config as cfg
import flasher_protocol
import urtc_flasher
from flasher_protocol import FlashError, URTCFlasher

try:
    import qt_flasher
except ImportError:  # PySide6 is not installed
    qt_flasher = None

IRREVERSIBLE = {cfg.CAN_ID_ERASE_FRAM, cfg.CAN_ID_ENTER_BOOTLOADER, cfg.CAN_ID_SLAVE_ENTER_BOOTLOADER}


class RecordingBus:
    """A bus nothing answers on."""

    def __init__(self, *args, **kwargs):
        self.sent: list[int] = []

    def open_channel(self, *args):
        pass

    def close(self):
        pass

    def send_frame(self, can_id, data):
        self.sent.append(can_id)

    def read_frame(self, timeout=0.05):
        return None


def unsigned_image(tmp_path):
    """An image with neither a signature record nor an HMAC: nothing the bootloader could ever accept."""
    path = tmp_path / "URTC_MAIN_FIRMWARE_v0.5.0.bin"
    path.write_bytes(bytes((i * 11 + 5) & 0xFF for i in range(512)))
    return str(path)


@pytest.fixture(autouse=True)
def _no_bench_key(monkeypatch):
    monkeypatch.setattr(flasher_protocol, "HMAC_KEY", None)


@pytest.mark.parametrize("target", ["master", "slave"])
def test_precheck_refuses_without_sending_a_single_frame(tmp_path, target):
    bus = RecordingBus()
    with pytest.raises(FlashError):
        URTCFlasher(bus, log=lambda message: None).precheck(unsigned_image(tmp_path), target)
    assert bus.sent == []


def test_a_plan_of_another_image_or_board_is_not_used(tmp_path):
    flasher = URTCFlasher(RecordingBus(), log=lambda message: None)
    path = unsigned_image(tmp_path)
    plan = flasher_protocol.ImagePlan(path, "master", b"x", 0, "00", None, None, (0, 5))
    with pytest.raises(ValueError):
        flasher.flash_slave(path, plan=plan)
    with pytest.raises(ValueError):
        flasher.flash(path + ".other", plan=plan)


def test_the_command_line_does_not_restart_the_board_for_a_refused_image(tmp_path, monkeypatch):
    bus = RecordingBus()
    monkeypatch.setattr(urtc_flasher, "MockCAN", lambda *args, **kwargs: bus)
    assert urtc_flasher.run_cli(["--transport", "mock", "--file", unsigned_image(tmp_path), "--force"]) == 1
    assert not IRREVERSIBLE & set(bus.sent)


@pytest.mark.skipif(qt_flasher is None, reason="PySide6 is not available")
@pytest.mark.parametrize("target", ["master", "slave"])
def test_the_window_neither_erases_nor_restarts_for_a_refused_image(tmp_path, monkeypatch, target):
    monkeypatch.setattr(qt_flasher, "writable_logs_folder", lambda folder: None)
    bridge = qt_flasher.FlasherQtBridge()
    results: list[str] = []
    bridge._log = lambda message: None
    bridge._flashResult.connect(results.append)
    bus = RecordingBus()
    bridge._transport = bus
    bridge._flash_worker(unsigned_image(tmp_path), {"target": target, "trigger": True, "erase_fram": True})
    assert results and results[0].startswith("FLASH_FAILED")
    assert not IRREVERSIBLE & set(bus.sent)
