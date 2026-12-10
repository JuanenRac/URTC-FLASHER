# =============================================================================
# URTC Flasher - tests/test_downgrade_order_flash.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""What the flasher sends to authorise a downgrade: the signed order to a bootloader that asks for it, the fixed four bytes to an earlier one. Evidence:
simulator; the bootloader's side of the order is tested in the firmware repository."""
from __future__ import annotations

import hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest

from flasher_config import CAN_ID_AUTHORIZE_DOWNGRADE, CAN_ID_DATA, CAN_ID_END_UPDATE
from flasher_protocol import FlashError, URTCFlasher
from flasher_transports import MockCAN
from urtc_can import downgrade_order

SEED = hashlib.sha256(b"urtc flasher test downgrade key v1").digest()


def image(tmp_path: Path, *, order: bool) -> tuple[str, bytes | None]:
    path = tmp_path / "firmware.bin"
    data = bytes((i * 7 + 1) % 251 for i in range(4000))
    path.write_bytes(data)
    if not order:
        return str(path), None
    signed = downgrade_order.make_order(SEED, 0x0303CC01, hashlib.sha256(data).digest())
    (tmp_path / "firmware.bin.downgrade").write_text(downgrade_order.encode_file(signed), encoding="utf-8")
    return str(path), signed


def flash(mock: MockCAN, path: str, *, allow_downgrade: bool = True) -> list[bytes]:
    URTCFlasher(mock, log=lambda m: None, progress_cb=lambda p: None).flash(path, allow_downgrade=allow_downgrade, version=(0, 3))
    return [data for can_id, data in mock.sent if can_id == CAN_ID_AUTHORIZE_DOWNGRADE]


def test_a_bootloader_that_asks_for_a_signed_order_gets_the_order_alone(tmp_path):
    path, order = image(tmp_path, order=True)
    mock = MockCAN(delay=0.0, signed_downgrade=True)
    assert flash(mock, path) == downgrade_order.chunks(order)
    ids = [can_id for can_id, _ in mock.sent]
    assert max(i for i, can_id in enumerate(ids) if can_id == CAN_ID_AUTHORIZE_DOWNGRADE) < ids.index(CAN_ID_END_UPDATE)


def test_without_an_order_that_bootloader_stops_the_update_before_any_data(tmp_path):
    path, _ = image(tmp_path, order=False)
    mock = MockCAN(delay=0.0, signed_downgrade=True)
    with pytest.raises(FlashError, match="firmware.bin.downgrade"):
        flash(mock, path)
    ids = [can_id for can_id, _ in mock.sent]
    assert CAN_ID_DATA not in ids and CAN_ID_END_UPDATE not in ids and CAN_ID_AUTHORIZE_DOWNGRADE not in ids


def test_an_earlier_bootloader_is_authorised_with_the_fixed_bytes_as_before(tmp_path):
    path, _ = image(tmp_path, order=False)
    assert flash(MockCAN(delay=0.0), path) == [downgrade_order.MAGIC]


def test_a_board_that_does_not_say_which_it_is_gets_both_forms(tmp_path):
    path, order = image(tmp_path, order=True)
    assert flash(MockCAN(delay=0.0), path) == [*downgrade_order.chunks(order), downgrade_order.MAGIC]


@pytest.mark.parametrize("signed_board", [False, True])
def test_nothing_is_sent_when_no_downgrade_is_asked_for(tmp_path, signed_board):
    path, _ = image(tmp_path, order=True)
    assert flash(MockCAN(delay=0.0, signed_downgrade=signed_board), path, allow_downgrade=False) == []


def test_a_file_that_is_not_an_order_is_refused_before_a_frame_is_sent(tmp_path):
    path, _ = image(tmp_path, order=False)
    (tmp_path / "firmware.bin.downgrade").write_text("not an order", encoding="utf-8")
    mock = MockCAN(delay=0.0)
    with pytest.raises(FlashError, match="firmware.bin.downgrade"):
        flash(mock, path)
    assert mock.sent == []
