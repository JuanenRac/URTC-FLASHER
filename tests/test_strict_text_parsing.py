# =============================================================================
# URTC Flasher - tests/test_strict_text_parsing.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Text that int(..., 16), bytes.fromhex and a `$`-anchored pattern let through, and that no field of these formats may hold."""
from __future__ import annotations

import json
import struct
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "tools"))
sys.path.insert(0, str(ROOT))

import serial_command  # noqa: E402
from flasher_config import APP_FLASH_ADDR, APP_MAX_SIZE  # noqa: E402
from flasher_validation import validate_swd_image_file  # noqa: E402
from urtc_can import evidence  # noqa: E402


# -- the evidence record ----------------------------------------------------------------------------------------------------------------
def _record():
    return evidence.build(kind="flash", outcome="pass", timestamp_utc="2026-01-02T03:04:05Z", tool="URTC Flasher", tool_version="0.4.5")


def _sealed(record):
    record = dict(record)
    record.pop("evidence_sha256", None)
    record["evidence_sha256"] = evidence.digest(record)
    return record


def test_the_record_of_the_helper_is_well_formed():
    assert evidence.verify(_sealed(_record())) == []


@pytest.mark.parametrize("stamp", ["2026-01-02T03:04:05Z\n", "\u0662\u0660\u0662\u0666-01-02T03:04:05Z"])
def test_a_time_with_a_trailing_line_feed_or_non_ascii_digits_is_not_a_time(stamp):
    record = _record()
    record["timestamp_utc"] = stamp
    assert any("timestamp_utc" in problem for problem in evidence.verify(_sealed(record)))


@pytest.mark.parametrize("version", ["1.2\n", "\u0661.\u0662"])
def test_a_version_with_a_trailing_line_feed_or_non_ascii_digits_is_no_version(version):
    assert evidence._version(version) is None
    assert evidence._version("1.2") == "1.2"


def test_a_digest_with_a_trailing_line_feed_is_not_a_digest():
    record = _sealed(_record())
    record["evidence_sha256"] += "\n"
    assert any("evidence_sha256" in problem for problem in evidence.verify(record))
    json.dumps(record)


# -- the Intel HEX check ----------------------------------------------------------------------------------------------------------------
def _hex_record(address, rtype, data=b""):
    body = bytes([len(data), address >> 8 & 0xFF, address & 0xFF, rtype]) + data
    return ":" + (body + bytes([(-sum(body)) & 0xFF])).hex().upper()


def _hex_image(base):
    return [_hex_record(0, 0x04, struct.pack(">H", base >> 16)),
            _hex_record(base & 0xFFFF, 0x00, struct.pack("<II", 0x20009000, base + 0x101)),
            _hex_record(0, 0x01)]


def _check(tmp_path, records):
    path = tmp_path / "image.hex"
    path.write_text("\n".join(records) + "\n", encoding="ascii")
    return validate_swd_image_file(str(path), APP_MAX_SIZE, "application", APP_FLASH_ADDR)


def test_the_helper_makes_a_hex_the_check_accepts(tmp_path):
    ok, reason, _ = _check(tmp_path, _hex_image(APP_FLASH_ADDR))
    assert ok, reason


def test_text_after_the_checksum_of_a_record_is_refused(tmp_path):
    records = _hex_image(APP_FLASH_ADDR)
    records[1] += "00"
    ok, reason, _ = _check(tmp_path, records)
    assert not ok and "after the checksum" in reason


@pytest.mark.parametrize("junk", [" ", "+", "-", "_"])
def test_a_sign_a_blank_or_an_underscore_inside_a_record_is_refused(tmp_path, junk):
    records = _hex_image(APP_FLASH_ADDR)
    records[1] = records[1][:3] + junk + records[1][4:]
    ok, reason, _ = _check(tmp_path, records)
    assert not ok and "bad hex digits" in reason


# -- the serial command tool ------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("word", ["", "+1", "-1", "0x1", "1_0", " 1", "123456789", "\u0661", "\uff11"])
def test_a_word_that_is_not_one_to_eight_hexadecimal_digits_is_refused(word):
    with pytest.raises(SystemExit):
        serial_command.parse_word(word, "word")


def test_the_words_of_a_uid_are_read_strictly_but_blanks_around_a_comma_stay():
    assert serial_command.parse_uid("CAFEBABE, 0badf00d ,1") == (0xCAFEBABE, 0x0BADF00D, 1)
    for text in ("1,2,-3", "1,2,0x3", "1,2,1FFFFFFFF", "1,2,3_0"):
        with pytest.raises(SystemExit):
            serial_command.parse_uid(text)


def test_a_signed_or_prefixed_serial_is_refused(tmp_path):
    key = tmp_path / "k"
    key.write_text("11" * 32, encoding="ascii")
    base = ["--key-file", str(key), "--uid", "1,2,3", "--counter", "1", "--yes"]
    for current, serial in (("-1", "5"), ("1", "0x5"), ("1", "5_0"), ("+1", "5")):
        with pytest.raises(SystemExit):
            serial_command.main([*base, "--current-serial", current, "--serial", serial])
