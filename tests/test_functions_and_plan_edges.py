# =============================================================================
# URTC Flasher - tests/test_functions_and_plan_edges.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Edges of the optional functions panel and of the plan of an update: values that are not what they look like (bool, float, text, None), the
bytes that cross the limits and the answers that are cut. Nothing here needs a bus, a port or a board.
"""
from __future__ import annotations

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import pytest

import flasher_functions as functions
import flasher_plan
from urtc_can import protocol


class Can:
    def __init__(self):
        self.sent = []

    def send_frame(self, can_id, data=b""):
        self.sent.append((can_id, bytes(data)))


class Head:
    """Answers each wait with the next item of ``answers``; an exception item is raised, as a timeout is."""

    def __init__(self, *answers):
        self.can = Can()
        self.answers = list(answers)
        self.lines = []

    def log(self, text):
        self.lines.append(text)

    def _wait_for(self, expected_id, timeout=2.0, expected_status_value=None):
        item = self.answers.pop(0)
        if isinstance(item, Exception):
            raise item
        return item


def translate(key, **kwargs):
    return key


# -- the switch of the panel ----------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("config", [None, [], "true", ["optional_functions_panel"], {}, {"optional_functions_panel": 1}, {"optional_functions_panel": "true"},
                                    {"optional_functions_panel": None}, {"optional_functions_panel": False}, {"optional_functions_panel": 1.0}])
def test_anything_but_a_mapping_with_exactly_true_keeps_the_panel_hidden(config):
    assert functions.panel_enabled(config) is False


def test_only_a_mapping_with_the_boolean_true_shows_the_panel():
    assert functions.panel_enabled({"optional_functions_panel": True}) is True


# -- the frame and the answer ---------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("mask", [-1, 256, 1 << 16, -0x80])
def test_a_mask_outside_one_byte_is_refused(mask):
    with pytest.raises(ValueError):
        functions.features_frame(mask)


@pytest.mark.parametrize("mask", [0, 1, 0x7F, 0x80, 0xFF])
def test_every_byte_value_makes_a_five_byte_frame(mask):
    can_id, data = functions.features_frame(mask)
    assert can_id == protocol.CAN_ID_SET_FEATURES and data == b"FEAT" + bytes([mask]) and len(data) == 5


@pytest.mark.parametrize("length", [0, 1, 2, 4, 5, 8])
def test_an_answer_that_is_not_three_bytes_long_is_no_answer(length):
    assert functions.decode_features(bytes(length)) is None


def test_an_answer_of_three_bytes_gives_the_three_masks_in_order():
    assert functions.decode_features(bytes([1, 2, 3])) == {"stored": 1, "running": 2, "supported": 3}
    assert functions.decode_features(bytearray([0xFF, 0, 0x80])) == {"stored": 0xFF, "running": 0, "supported": 0x80}


@pytest.mark.parametrize("stored", range(0, 256, 17))
def test_the_merged_mask_stays_one_byte_and_changes_only_its_own_bit(stored):
    bit = functions.ESTOP_FOLLOW_BIT
    on, off = functions.merged_mask(stored, True), functions.merged_mask(stored, False)
    assert 0 <= on <= 0xFF and 0 <= off <= 0xFF
    assert on & bit and not off & bit
    assert on & ~bit & 0xFF == stored & ~bit & 0xFF == off & ~bit & 0xFF


def test_merging_twice_changes_nothing_more():
    for stored in (0x00, 0x01, 0xFF):
        assert functions.merged_mask(functions.merged_mask(stored, True), True) == functions.merged_mask(stored, True)
        assert functions.merged_mask(functions.merged_mask(stored, False), False) == functions.merged_mask(stored, False)


# -- the silence value ----------------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("value", [True, False, 0.0, 250.0, "0", "250", None, b"0", [0], (0,)])
def test_a_silence_that_is_not_a_whole_number_is_never_guessed(value):
    assert functions.timeout_valid(value) is False


def test_the_silence_limits_are_inclusive_and_the_values_around_them_are_not():
    low, high = functions.TIMEOUT_MIN_MS, functions.TIMEOUT_MAX_MS
    assert functions.timeout_valid(0) and functions.timeout_valid(low) and functions.timeout_valid(high)
    assert not functions.timeout_valid(low - 1) and not functions.timeout_valid(high + 1)
    assert not functions.timeout_valid(-1) and not functions.timeout_valid(-low)
    assert not (0 < low - 1 and functions.timeout_valid(1))


# -- cut answers ----------------------------------------------------------------------------------------------------------------------------------
def test_a_short_answer_to_the_query_is_left_alone_and_nothing_is_written():
    head = Head(bytes([0, 0]))
    assert functions.write_optional_functions(head, True, translate) is None
    assert len(head.can.sent) == 1 and head.lines == ["LOG_OPT_FUNCTIONS_NO_ANSWER"]


def test_an_answer_cut_after_the_write_is_reported_and_returns_nothing():
    head = Head(bytes([0x00, 0x00, 0xFF]), bytes([0x01]))
    assert functions.write_optional_functions(head, True, translate) is None
    assert len(head.can.sent) == 2 and head.can.sent[1][0] == protocol.CAN_ID_SET_FEATURES
    assert head.lines == ["LOG_OPT_FUNCTIONS_NO_ANSWER"]


def test_a_timeout_on_the_answer_to_the_write_is_reported_and_returns_nothing():
    head = Head(bytes([0x00, 0x00, 0xFF]), TimeoutError("no frame"))
    assert functions.write_optional_functions(head, False, translate) is None
    assert head.lines == ["LOG_OPT_FUNCTIONS_NO_ANSWER"]


def test_the_mask_is_cut_to_what_the_head_supports_but_never_when_it_says_nothing():
    head = Head(bytes([0xF0, 0xF0, 0x0F]), bytes([0x00, 0x00, 0x0F]))
    functions.write_optional_functions(head, False, translate)
    assert head.can.sent[1][1][-1] == 0xF0 & ~functions.ESTOP_FOLLOW_BIT & 0xFF & 0x0F
    head = Head(bytes([0xF0, 0xF0, 0x00]), bytes([0xF1, 0xF1, 0x00]))
    functions.write_optional_functions(head, True, translate)
    assert head.can.sent[1][1][-1] == (0xF0 | functions.ESTOP_FOLLOW_BIT) & 0xFF


@pytest.mark.parametrize("answer", [b"", bytes(7), bytes(9)])
def test_the_silence_query_with_an_answer_of_the_wrong_length_means_unsupported(answer):
    head = Head(answer)
    assert functions.read_estop_timeout(head, translate) is None
    assert head.lines == ["LOG_OPT_TIMEOUT_UNSUPPORTED"] and len(head.can.sent) == 1


def test_the_silence_read_stops_after_the_first_query_when_the_stored_one_is_missing():
    head = Head(OSError("gone"), bytes(8))
    assert functions.read_estop_timeout(head, translate) is None
    assert len(head.can.sent) == 1 and len(head.answers) == 1


@pytest.mark.parametrize("confirmed", [False, 0, None])
def test_a_write_without_a_true_confirmation_sends_nothing(confirmed):
    head = Head()
    assert functions.write_estop_timeout(head, True, 0, confirmed, translate) is None
    assert head.can.sent == [] and head.lines == ["LOG_OPT_TIMEOUT_NOT_CONFIRMED"]


@pytest.mark.parametrize("value", [True, 250.0, "250", None, -1])
def test_a_write_with_a_silence_that_is_not_valid_sends_nothing(value):
    head = Head()
    assert functions.write_estop_timeout(head, True, value, True, translate) is None
    assert head.can.sent == [] and head.lines == ["LOG_OPT_TIMEOUT_INVALID"]


# -- the plan -------------------------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("name, expected", [
    ("URTC_MAIN_FIRMWARE_v0.3.9.bin", "0.3.9"), ("fw_V1.2.bin", "1.2"), ("a_v1.2.3.4.bin", "1.2.3.4"), ("firmware.bin", None), ("v1.bin", None),
    ("version.bin", None), ("", None),
])
def test_the_version_comes_from_the_name_of_the_file_only(name, expected):
    assert flasher_plan._version_from_name(name) == expected


def test_a_version_in_a_folder_name_is_not_taken_for_the_one_of_the_file(tmp_path):
    assert flasher_plan._version_from_name(str(tmp_path / "v9.9" / "image.bin")) is None


def test_a_file_that_is_not_there_gets_a_refused_plan_with_nothing_measured(tmp_path):
    plan = flasher_plan.build_plan(str(tmp_path / "missing.bin"))
    assert plan["accepted"] is False and plan["plausible"] is False
    assert plan["size"] == 0 and plan["sha256"] == "" and plan["crc32"] == "" and plan["data_frames"] == 0
    assert plan["digest"] == "none" and plan["release_signature"] == "none" and plan["problems"]


def test_an_empty_file_is_not_plausible_and_has_no_digest_or_frames(tmp_path):
    path = tmp_path / "empty_v1.0.bin"
    path.write_bytes(b"")
    plan = flasher_plan.build_plan(str(path))
    assert plan["plausible"] is False and plan["accepted"] is False and plan["data_frames"] == 0 and plan["sha256"] == ""


def test_force_marks_the_problem_and_lets_an_implausible_file_through(tmp_path):
    path = tmp_path / "junk_v1.0.bin"
    path.write_bytes(b"\x00" * 64)
    plan = flasher_plan.build_plan(str(path), force=True)
    assert plan["plausible"] is False
    assert plan["problems"] and plan["problems"][0].endswith("(overridden by --force)")
    assert plan["accepted"] is True
    assert flasher_plan.build_plan(str(path))["accepted"] is False


def test_the_number_of_data_frames_rounds_up_to_whole_frames(tmp_path):
    for size, frames in ((1, 1), (7, 1), (8, 1), (9, 2), (64, 8), (65, 9)):
        path = tmp_path / f"s{size}_v1.0.bin"
        path.write_bytes(b"\x01" * size)
        assert flasher_plan.build_plan(str(path), force=True)["data_frames"] == frames


def test_no_trigger_drops_only_the_first_step_and_numbers_the_rest_from_one(tmp_path):
    path = tmp_path / "x.bin"
    path.write_bytes(b"\x01" * 16)
    full = flasher_plan.build_plan(str(path), force=True)["steps"]
    short = flasher_plan.build_plan(str(path), no_trigger=True, force=True)["steps"]
    assert [s["step"] for s in full][0] == "trigger" and len(short) == len(full) - 1
    assert [s["step"] for s in short] == [s["step"] for s in full][1:]
    assert [s["number"] for s in short] == list(range(1, len(short) + 1))


def test_an_explicit_version_wins_over_the_name_and_an_empty_one_falls_back_to_it(tmp_path):
    path = tmp_path / "image_v2.0.bin"
    path.write_bytes(b"\x01" * 16)
    assert flasher_plan.build_plan(str(path), version="9.9", force=True)["version"] == "9.9"
    assert flasher_plan.build_plan(str(path), version="", force=True)["version"] == "2.0"


def test_the_text_of_a_plan_without_data_shows_dashes_and_the_missing_version(tmp_path):
    lines = flasher_plan.render(flasher_plan.build_plan(str(tmp_path / "missing.bin")))
    text = "\n".join(lines)
    assert "SHA-256 -, CRC32 -" in text and "not known" in text
    assert "The flasher would refuse this image." in text and "PROBLEM:" in text
    assert not text.endswith("\n") and "\n\n" not in text
    assert lines[-1].startswith("Nothing was sent")
