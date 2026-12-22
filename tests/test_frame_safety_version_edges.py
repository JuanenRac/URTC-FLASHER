# =============================================================================
# URTC Flasher - tests/test_frame_safety_version_edges.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The edges of the frame check, of the safety decisions and of the version answers that no other test reaches."""
from __future__ import annotations

import pytest

from urtc_can import framing, protocol, safety_policy, versioning

# --- the frame check --------------------------------------------------------


@pytest.mark.parametrize("can_id", [0, 1, 0x7FF])
def test_the_limits_of_the_identifier_are_inside(can_id):
    framing.check_frame(can_id, b"")


@pytest.mark.parametrize("can_id", [-1, 0x800, 0x1FFFFFFF])
def test_one_past_the_limits_of_the_identifier_is_refused(can_id):
    with pytest.raises(framing.FrameError):
        framing.check_frame(can_id, b"")


@pytest.mark.parametrize("can_id", [True, False, 1.0, "1", None, b"\x01"])
def test_an_identifier_that_is_not_an_integer_is_refused(can_id):
    with pytest.raises(framing.FrameError, match="integer"):
        framing.check_frame(can_id, b"")  # type: ignore[arg-type]


def test_a_payload_of_eight_bytes_is_the_limit():
    framing.check_frame(0x100, bytes(8))
    with pytest.raises(framing.FrameError, match="8 bytes"):
        framing.check_frame(0x100, bytes(9))


def test_the_messages_name_the_identifier_in_the_form_it_was_refused():
    with pytest.raises(framing.FrameError, match="ID -1 is negative"):
        framing.check_frame(-1, b"")
    with pytest.raises(framing.FrameError, match="0x800 is outside"):
        framing.check_frame(0x800, b"")


def test_a_frame_error_is_a_value_error():
    assert issubclass(framing.FrameError, ValueError)


def test_a_frame_keeps_a_copy_of_its_payload_as_bytes():
    source = bytearray(b"\x01\x02")
    frame = framing.CanFrame(0x1A6, source)  # type: ignore[arg-type]
    source[0] = 0xFF
    assert frame.data == b"\x01\x02" and isinstance(frame.data, bytes)
    assert frame.dlc == 2


def test_a_frame_is_frozen_and_checked_when_it_is_built():
    frame = framing.CanFrame(0x100)
    with pytest.raises(AttributeError):
        frame.id = 5  # type: ignore[misc]
    with pytest.raises(framing.FrameError):
        framing.CanFrame(0x800)
    with pytest.raises(framing.FrameError):
        framing.CanFrame(0x100, bytes(9))


def test_the_texts_of_a_frame_are_padded_and_upper_case():
    frame = framing.CanFrame(0x1, b"\x0a\xff\x00")
    assert frame.id_hex() == "0x001"
    assert frame.data_hex() == "0AFF00"
    assert framing.CanFrame(0x7FF).id_hex() == "0x7FF"
    assert framing.CanFrame(0x7FF).data_hex() == ""


def test_from_hex_reads_the_vector_notation_and_refuses_the_rest():
    frame = framing.CanFrame.from_hex("0x1A6", "01 02".replace(" ", ""))
    assert (frame.id, frame.data) == (0x1A6, b"\x01\x02")
    assert framing.CanFrame.from_hex("1a6").data == b""
    with pytest.raises(ValueError):
        framing.CanFrame.from_hex("zz")
    with pytest.raises(ValueError):
        framing.CanFrame.from_hex("0x100", "abc")  # an odd number of digits
    with pytest.raises(framing.FrameError):
        framing.CanFrame.from_hex("0x800")


def test_the_name_of_a_frame_is_none_for_an_identifier_the_protocol_does_not_define():
    defined = next(iter(protocol.MESSAGES))
    assert framing.CanFrame(defined).name() == protocol.MESSAGES[defined]["name"]
    free = next(number for number in range(0x7FF) if number not in protocol.MESSAGES)
    assert framing.CanFrame(free).name() is None


def test_every_magic_payload_is_recognised_and_nothing_near_it_is():
    for name, magic in protocol.MAGIC_PAYLOADS.items():
        payload = bytes.fromhex(magic["data"])
        assert framing.is_magic(magic["id"], payload) == name
        assert framing.is_magic(magic["id"], payload + b"\x00") is None  # a longer payload is another payload
        assert framing.is_magic(magic["id"], payload[:-1]) is None
        assert framing.is_magic(magic["id"], bytes(len(payload))) is None
        assert framing.is_magic(magic["id"] ^ 1, payload) is None
    assert framing.is_magic(0x100, bytearray(b"")) is None


# --- the safety decisions ---------------------------------------------------

CLEARABLE = protocol.ERROR_REASON_THERMAL


def test_the_order_of_the_clear_error_checks_is_the_contract():
    decide = safety_policy.clear_error_decision
    # The switch first, even when everything else would also refuse.
    assert decide(False, False, protocol.ERROR_REASON_ESTOP, 0xFFFF, False) == protocol.CLEAR_ERROR_REFUSED_SWITCH_OFF
    assert decide(True, False, protocol.ERROR_REASON_ESTOP, 0xFFFF, False) == protocol.CLEAR_ERROR_REFUSED_NO_ERROR
    assert decide(True, True, protocol.ERROR_REASON_ESTOP, 0xFFFF, False) == protocol.CLEAR_ERROR_REFUSED_NOT_CLEARABLE
    assert decide(True, True, CLEARABLE, 0xFFFF, False) == protocol.CLEAR_ERROR_REFUSED_HOT
    assert decide(True, True, CLEARABLE, 20, False) == protocol.CLEAR_ERROR_REFUSED_ACTUATOR_ON
    assert decide(True, True, CLEARABLE, 20, True) == protocol.CLEAR_ERROR_CLEARED


@pytest.mark.parametrize(
    "reason",
    [protocol.ERROR_REASON_TOOL_ID, protocol.ERROR_REASON_ESTOP, protocol.ERROR_REASON_ESTOP_SILENCE],
)
def test_the_errors_that_end_another_way_are_never_lifted(reason):
    assert safety_policy.clear_error_decision(True, True, reason, 0, True) == protocol.CLEAR_ERROR_REFUSED_NOT_CLEARABLE


@pytest.mark.parametrize(
    "reason",
    [
        protocol.ERROR_REASON_NONE,
        protocol.ERROR_REASON_UNKNOWN,
        protocol.ERROR_REASON_THERMAL,
        protocol.ERROR_REASON_SENSOR,
        protocol.ERROR_REASON_COMMS_WATCHDOG,
        protocol.ERROR_REASON_FAN_STALL,
        protocol.ERROR_REASON_STEPPER_SILENCE,
        protocol.ERROR_REASON_MAGNET_RELEASE,
        0xFF,
    ],
)
def test_every_other_reason_can_be_lifted_when_it_is_cool_and_idle(reason):
    assert safety_policy.clear_error_decision(True, True, reason, 0, True) == protocol.CLEAR_ERROR_CLEARED


def test_the_temperature_limit_is_exclusive_and_unknown_is_refused():
    limit = protocol.CLEAR_ERROR_MAX_TEMP_C
    decide = safety_policy.clear_error_decision
    assert decide(True, True, CLEARABLE, limit - 1, True) == protocol.CLEAR_ERROR_CLEARED
    assert decide(True, True, CLEARABLE, limit, True) == protocol.CLEAR_ERROR_REFUSED_HOT
    assert decide(True, True, CLEARABLE, limit + 1, True) == protocol.CLEAR_ERROR_REFUSED_HOT
    assert decide(True, True, CLEARABLE, safety_policy.TEMPERATURE_UNKNOWN, True) == protocol.CLEAR_ERROR_REFUSED_HOT
    assert decide(True, True, CLEARABLE, 0, True) == protocol.CLEAR_ERROR_CLEARED


def test_the_stepper_silence_limit_follows_the_move_and_never_goes_below_the_least():
    least = protocol.STEPPER_SILENCE_MIN_MS
    percent = protocol.STEPPER_SILENCE_PERCENT
    limit = safety_policy.stepper_silence_limit_ms
    assert limit(0, 500) == least  # nothing to move: the least
    assert limit(1, 1) == least  # a move of one second gets half of it, below the least
    # 1 000 000 steps at 500 steps/s take 2 000 000 ms.
    assert limit(1_000_000, 500) == 2_000_000 * percent // 100
    # Speed 0 means the default speed.
    assert limit(1_000_000, 0) == limit(1_000_000, safety_policy.DEFAULT_SPEED_SPS)
    assert limit(1_000_000, -5) == limit(1_000_000, safety_policy.DEFAULT_SPEED_SPS)
    # The exact turning point between the least and the proportional limit.
    steps_at_turn = (least * 100 // percent) * 500 // 1000
    assert limit(steps_at_turn, 500) == least
    assert limit(steps_at_turn * 3, 500) > least


def test_the_stepper_silence_limit_stops_at_the_largest_32_bit_value():
    assert safety_policy.stepper_silence_limit_ms(2**62, 1) == safety_policy.UINT32_MAX


def test_the_stepper_is_cut_only_when_all_three_conditions_hold_and_the_silence_is_longer():
    cut = safety_policy.stepper_must_stop
    assert cut(True, True, 1001, 1000) is True
    assert cut(True, True, 1000, 1000) is False  # equal is not longer
    assert cut(False, True, 10**9, 1000) is False
    assert cut(True, False, 10**9, 1000) is False
    assert isinstance(cut(True, True, 5, 1), bool)


def test_the_magnet_lets_go_only_with_both_switches_the_coil_on_and_a_longer_silence():
    release = safety_policy.magnet_must_release
    limit = protocol.MAGNET_SILENCE_MS
    assert release(True, True, True, limit + 1) is True
    assert release(True, True, True, limit) is False
    assert release(False, True, True, limit + 1) is False
    assert release(True, False, True, limit + 1) is False
    assert release(True, True, False, limit + 1) is False


def test_the_host_frames_are_the_commands_the_shared_frames_and_the_stop_frame():
    host = safety_policy.is_host_frame_id
    assert host(safety_policy.ESTOP_FRAME_ID) is True
    for identifier, message in protocol.MESSAGES.items():
        expected = message["direction"] in ("host_to_board", "both")
        assert host(identifier) is expected, hex(identifier)
    unknown = next(number for number in range(2, 0x7FF) if number not in protocol.MESSAGES)
    assert host(unknown) is False


def test_the_watchdog_is_fed_by_anything_unless_it_listens_to_the_host_only():
    unknown = next(number for number in range(2, 0x7FF) if number not in protocol.MESSAGES)
    assert safety_policy.watchdog_feeds(False, unknown) is True
    assert safety_policy.watchdog_feeds(True, unknown) is False
    assert safety_policy.watchdog_feeds(True, safety_policy.ESTOP_FRAME_ID) is True


# --- the version answers ----------------------------------------------------

ANSWER_ID = protocol.CAN_ID_VERSION_RESPONSE
PATCH_ID = protocol.CAN_ID_VERSION_PATCH_RESPONSE
BOOT_ID = protocol.CAN_ID_BOOTLOADER_VERSION_RESPONSE


def _answer(responder=protocol.RESPONDER_APPLICATION, hardware=0x0A0B0C0D, major=0x0102, minor=7):
    return bytes([responder]) + hardware.to_bytes(4, "big") + major.to_bytes(2, "big") + bytes([minor])


def test_no_answer_frame_means_no_description():
    assert versioning.parse_version_answer([]) is None
    assert versioning.parse_version_answer([(PATCH_ID, b"\x00\x05\x01")]) is None
    assert versioning.parse_version_answer([(ANSWER_ID, _answer()[:7])]) is None  # seven bytes are not an answer
    assert versioning.parse_version_answer([(ANSWER_ID, _answer() + b"\x00")]) is None  # nor are nine


def test_an_answer_without_a_patch_frame_is_legacy():
    info = versioning.parse_version_answer([(ANSWER_ID, _answer())])
    assert info == {
        "responder": "application",
        "hardware_id": "0x0A0B0C0D",
        "major": 0x0102,
        "minor": 7,
        "patch": None,
        "patch_aware": False,
        "accepts_patch_in_end_update": False,
    }


def test_the_patch_frame_gives_the_patch_and_the_flag_but_the_unknown_value_is_none():
    info = versioning.parse_version_answer([(ANSWER_ID, _answer()), (PATCH_ID, bytes([0, 9, protocol.PATCH_FLAG_ACCEPTS_IN_END_UPDATE]))])
    assert info["patch"] == 9 and info["patch_aware"] is True and info["accepts_patch_in_end_update"] is True
    unknown = versioning.parse_version_answer([(ANSWER_ID, _answer()), (PATCH_ID, bytes([0, protocol.PATCH_UNKNOWN, 0]))])
    assert unknown["patch"] is None and unknown["patch_aware"] is True and unknown["accepts_patch_in_end_update"] is False
    short = versioning.parse_version_answer([(ANSWER_ID, _answer()), (PATCH_ID, b"\x00\x09")])
    assert short["patch_aware"] is False and short["patch"] is None  # two bytes are not a patch frame


def test_the_order_of_the_frames_does_not_matter_and_the_first_of_each_kind_wins():
    frames = [(PATCH_ID, bytes([0, 3, 0])), (ANSWER_ID, _answer(minor=1)), (ANSWER_ID, _answer(minor=2)), (PATCH_ID, bytes([0, 4, 1]))]
    info = versioning.parse_version_answer(frames)
    assert (info["minor"], info["patch"], info["accepts_patch_in_end_update"]) == (1, 3, False)


def test_a_patch_frame_longer_than_three_bytes_is_read_from_its_first_three():
    info = versioning.parse_version_answer([(ANSWER_ID, _answer()), (PATCH_ID, bytes([0, 6, 1, 0xFF, 0xFF]))])
    assert info["patch"] == 6 and info["accepts_patch_in_end_update"] is True


def test_the_bootloader_version_is_kept_only_for_a_bootloader_answer_of_three_bytes():
    boot = (BOOT_ID, bytes([1, 2, 3]))
    from_boot = versioning.parse_version_answer([(ANSWER_ID, _answer(protocol.RESPONDER_BOOTLOADER)), boot])
    assert from_boot["responder"] == "bootloader" and from_boot["bootloader"] == (1, 2, 3)
    from_app = versioning.parse_version_answer([(ANSWER_ID, _answer(protocol.RESPONDER_APPLICATION)), boot])
    assert "bootloader" not in from_app
    short = versioning.parse_version_answer([(ANSWER_ID, _answer(protocol.RESPONDER_BOOTLOADER)), (BOOT_ID, bytes([1, 2]))])
    assert "bootloader" not in short
    # Any value that is not the bootloader marker counts as the application.
    assert versioning.parse_version_answer([(ANSWER_ID, _answer(responder=0x7F))])["responder"] == "application"


def test_the_frames_may_come_as_bytearrays_and_the_hardware_id_is_padded():
    info = versioning.parse_version_answer([(ANSWER_ID, bytearray(_answer(hardware=0x1)))])
    assert info["hardware_id"] == "0x00000001"


def test_the_minor_field_carries_the_patch_only_towards_a_bootloader_that_announced_it():
    field = versioning.end_update_minor_field
    assert field(5, 9, False) == 5
    assert field(5, 9, True) == protocol.minor_field_pack(5, 9) == ((protocol.PATCH_FLAG | 9) << 8) | 5
    assert field(5, None, True) == 5
    assert field(5, 0, True) == (protocol.PATCH_FLAG << 8) | 5  # a patch of zero is a patch
    assert field(5, protocol.PATCH_MAX, True) >> 8 == 0xFF
    assert field(5, protocol.PATCH_MAX + 1, True) == 5
    assert field(5, -1, True) == 5
    assert field(5, protocol.PATCH_UNKNOWN, True) == 5


def test_compare_decides_by_major_and_minor_and_by_the_patch_only_when_both_have_one():
    compare = versioning.compare
    assert compare((1, 2, None), (1, 2, None)) == 0
    assert compare((1, 2, 3), (1, 2, None)) == 0
    assert compare((1, 2, None), (1, 2, 9)) == 0
    assert compare((1, 2, 3), (1, 2, 4)) == 1
    assert compare((1, 2, 4), (1, 2, 3)) == -1
    assert compare((1, 2, 9), (1, 3, 0)) == 1
    assert compare((1, 9, 9), (2, 0, 0)) == 1
    assert compare((2, 0, None), (1, 99, None)) == -1
    assert compare((1, 2, 0), (1, 2, 0)) == 0


# --- the slave application version -----------------------------------------


def _slave(major=3, minor_high=1, extra=b""):
    return (protocol.CAN_ID_SLAVE_REG_READ, bytes([protocol.RESPONDER_APPLICATION]) + (0x11223344).to_bytes(4, "big") + major.to_bytes(2, "big") + bytes([minor_high]) + extra)


def test_the_slave_request_asks_for_eight_bytes_of_the_version_register():
    assert versioning.slave_app_version_request() == protocol.encode_slave_reg_read_request(protocol.SLAVE_APP_REG_APP_VERSION, 8)


def test_no_slave_answer_or_a_short_one_is_none():
    assert versioning.parse_slave_app_version([]) is None
    assert versioning.parse_slave_app_version([(protocol.CAN_ID_SLAVE_REG_READ, bytes(7))]) is None
    assert versioning.parse_slave_app_version([(protocol.CAN_ID_SLAVE_APP_PATCH, bytes(8))]) is None


def test_an_eight_byte_slave_answer_leaves_the_low_byte_of_the_minor_unknown():
    info = versioning.parse_slave_app_version([_slave()])
    assert info["minor"] is None and info["minor_high"] == 1 and info["patch"] is None and info["patch_aware"] is False
    assert info["hardware_id"] == "0x11223344" and info["major"] == 3 and info["responder"] == "application"


def test_a_nine_byte_slave_answer_carries_the_whole_minor():
    code, data = _slave(minor_high=1, extra=b"\x07")
    info = versioning.parse_slave_app_version([(code, data)])
    assert info["minor"] == 0x0107 and info["minor_high"] == 1


def test_the_slave_patch_companion_for_another_register_is_ignored():
    other = protocol.encode_slave_app_patch(protocol.SLAVE_APP_REG_APP_STATUS, 5)
    own = protocol.encode_slave_app_patch(protocol.SLAVE_APP_REG_APP_VERSION, 5, 9)
    assert versioning.parse_slave_app_version([_slave(), other])["patch"] is None
    info = versioning.parse_slave_app_version([_slave(), own])
    assert info["patch"] == 5 and info["patch_aware"] is True and info["minor"] == 0x0109
    with pytest.raises(ValueError):
        protocol.encode_slave_app_patch(protocol.SLAVE_APP_REG_APP_VERSION, 0)  # the field starts at 1: zero is "none sent"
    zero = (protocol.CAN_ID_SLAVE_APP_PATCH, bytes([protocol.SLAVE_APP_REG_APP_VERSION, 0]))
    assert versioning.parse_slave_app_version([_slave(), zero])["patch"] is None
    above = (protocol.CAN_ID_SLAVE_APP_PATCH, bytes([protocol.SLAVE_APP_REG_APP_VERSION, versioning.SLAVE_APP_PATCH_MAX + 1]))
    assert versioning.parse_slave_app_version([_slave(), above])["patch"] is None


def test_the_slave_version_text_marks_what_the_frames_did_not_carry():
    text = versioning.slave_app_version_text
    assert text(None) == "?"
    assert text({"major": 3, "minor": None, "patch": None}) == "3.?"
    assert text({"major": 3, "minor": 0, "patch": None}) == "3.0"
    assert text({"major": 3, "minor": 4, "patch": 0}) == "3.4.0"
    assert text({"major": 3, "minor": None, "patch": 12}) == "3.?.12"


def test_the_largest_slave_patch_is_what_fits_in_seven_bits():
    assert versioning.SLAVE_APP_PATCH_MAX == protocol.PATCH_MAX == 127
