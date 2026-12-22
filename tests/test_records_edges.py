# =============================================================================
# URTC Flasher - tests/test_records_edges.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Edges and failures of the session logs, the update report and the choice of a recovery image: folders that cannot be written, logs that cannot be
removed, reports with odd contents, manifests that are broken or name another board. Nothing here reaches the network or a board."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import flasher_records
from flasher_config import THIS_HARDWARE_ID
from flasher_records import (
    _user_state_folder, _version_key, build_update_report, find_recovery_image, prune_session_logs, seal_evidence, verify_update_report,
    write_update_report,
)


def _report(**over):
    args = dict(tool_version="0.2.8", image_path="x/a.bin", image_sha256="ab" * 32, image_size=1, target="master", installed=(0, 2), new=(0, 3),
                hardware_id=THIS_HARDWARE_ID, signing_key_kind="dev", result="success", operator="bench", timestamp="T")
    args.update(over)
    return build_update_report(**args)


# -- where the logs go when the program folder is read-only ---------------------------------------------------------------------------------------

def test_the_per_user_folder_on_windows_uses_the_local_application_data(monkeypatch):
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.setenv("LOCALAPPDATA", os.path.join("base", "local"))
    assert _user_state_folder() == os.path.join("base", "local", "URTC-Flasher", "logs")


def test_the_per_user_folder_on_windows_without_the_variable_falls_back_to_the_home(monkeypatch):
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.delenv("LOCALAPPDATA", raising=False)
    monkeypatch.setattr(os.path, "expanduser", lambda text: os.path.join("home", "user") if text == "~" else text)
    assert _user_state_folder() == os.path.join("home", "user", "AppData", "Local", "URTC-Flasher", "logs")


def test_the_per_user_folder_elsewhere_follows_the_state_home(monkeypatch):
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setenv("XDG_STATE_HOME", os.path.join("state"))
    assert _user_state_folder() == os.path.join("state", "urtc-flasher", "logs")


def test_the_per_user_folder_elsewhere_without_the_variable_falls_back_to_the_home(monkeypatch):
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.delenv("XDG_STATE_HOME", raising=False)
    monkeypatch.setattr(os.path, "expanduser", lambda text: os.path.join("home", "user") if text == "~" else text)
    assert _user_state_folder() == os.path.join("home", "user", ".local", "state", "urtc-flasher", "logs")


def test_an_empty_state_variable_counts_as_missing(monkeypatch):
    monkeypatch.setattr(sys, "platform", "linux")
    monkeypatch.setenv("XDG_STATE_HOME", "")
    monkeypatch.setattr(os.path, "expanduser", lambda text: "H" if text == "~" else text)
    assert _user_state_folder() == os.path.join("H", ".local", "state", "urtc-flasher", "logs")


def test_the_default_fallback_is_the_per_user_folder(tmp_path, monkeypatch):
    blocked = tmp_path / "f"
    blocked.write_text("x")
    monkeypatch.setattr(flasher_records, "_user_state_folder", lambda: str(tmp_path / "state"))
    assert flasher_records.writable_logs_folder(str(blocked / "logs")) == str(tmp_path / "state")


def test_a_folder_that_exists_but_refuses_the_probe_file_is_not_writable(tmp_path, monkeypatch):
    real_open = open

    def refuse(path, *args, **kwargs):
        if str(path).endswith(".write_test"):
            raise PermissionError("read-only")
        return real_open(path, *args, **kwargs)

    monkeypatch.setattr("builtins.open", refuse)
    assert flasher_records._is_writable_folder(str(tmp_path)) is False
    assert not (tmp_path / ".write_test").exists()


def test_the_probe_file_never_stays_behind(tmp_path):
    assert flasher_records._is_writable_folder(str(tmp_path / "new" / "deep")) is True
    assert list((tmp_path / "new" / "deep").iterdir()) == []


# -- pruning --------------------------------------------------------------------------------------------------------------------------------------

def _logs(folder, count):
    for n in range(count):
        log = folder / f"urtc_flasher_{n:04d}.log"
        log.write_text("x")
        os.utime(log, (1000 + n, 1000 + n))


def test_pruning_a_folder_that_does_not_exist_removes_nothing(tmp_path):
    assert prune_session_logs(str(tmp_path / "missing")) == 0


def test_pruning_keeps_everything_when_there_are_fewer_logs_than_the_limit(tmp_path):
    _logs(tmp_path, 3)
    assert prune_session_logs(str(tmp_path), keep=3) == 0
    assert prune_session_logs(str(tmp_path), keep=50) == 0
    assert len(list(tmp_path.glob("urtc_flasher_*.log"))) == 3


@pytest.mark.parametrize("keep", [0, -5])
def test_a_limit_below_one_still_keeps_the_newest_log(tmp_path, keep):
    _logs(tmp_path, 4)
    assert prune_session_logs(str(tmp_path), keep=keep) == 3
    assert [p.name for p in tmp_path.glob("urtc_flasher_*.log")] == ["urtc_flasher_0003.log"]


def test_a_log_that_cannot_be_removed_is_skipped_and_not_counted(tmp_path, monkeypatch):
    _logs(tmp_path, 4)
    real_remove = os.remove

    def stubborn(path):
        if path.endswith("urtc_flasher_0000.log"):
            raise PermissionError("in use")
        real_remove(path)

    monkeypatch.setattr(os, "remove", stubborn)
    assert prune_session_logs(str(tmp_path), keep=1) == 2
    assert sorted(p.name for p in tmp_path.glob("urtc_flasher_*.log")) == ["urtc_flasher_0000.log", "urtc_flasher_0003.log"]


def test_a_listing_that_fails_while_sorting_removes_nothing(tmp_path, monkeypatch):
    _logs(tmp_path, 3)

    def broken(path):
        raise OSError("gone")

    monkeypatch.setattr(os.path, "getmtime", broken)
    assert prune_session_logs(str(tmp_path), keep=1) == 0
    assert len(list(tmp_path.glob("urtc_flasher_*.log"))) == 3


# -- the report -----------------------------------------------------------------------------------------------------------------------------------

def test_the_hardware_id_is_null_when_it_is_not_a_number():
    assert _report(hardware_id=None)["hardware_id"] is None
    assert _report(hardware_id="0x0303CB01")["hardware_id"] is None
    assert _report(hardware_id=0x1)["hardware_id"] == "0x00000001"


def test_the_report_without_an_operator_asks_the_setting(monkeypatch):
    import flasher_config

    monkeypatch.setattr(flasher_config, "load_config", lambda: {"report_operator": "x" * 200})
    args = dict(tool_version="1", image_path="a.bin", image_sha256="00", image_size=0, target="t", installed=None, new=None, hardware_id=1,
                signing_key_kind="dev", result="ok", timestamp="T")
    assert build_update_report(**args)["operator"] == "x" * 64
    assert build_update_report(**args, operator="")["operator"] == ""  # an explicit empty name is kept, not replaced by the setting


def test_the_version_pair_is_written_as_text_even_when_it_has_a_zero():
    report = _report(installed=(0, 0), new=(10, 0))
    assert report["version_before"] == "0.0" and report["version_after"] == "10.0"


def test_the_digest_does_not_depend_on_the_order_of_the_keys():
    report = _report()
    shuffled = {key: report[key] for key in reversed(list(report))}
    assert verify_update_report(shuffled)


def test_a_signature_block_does_not_change_the_digest():
    report = _report()
    assert verify_update_report(dict(report, signature={"algorithm": "x"}))


@pytest.mark.parametrize("value", [None, [], "text", 7, {}, {"report_sha256": ""}])
def test_what_is_not_a_report_does_not_verify(value):
    assert verify_update_report(value) is False


def test_an_edit_to_any_field_is_noticed():
    report = _report()
    for key in ("tool", "target", "result", "operator", "timestamp_utc", "version_before"):
        assert not verify_update_report(dict(report, **{key: "changed"})), key
    assert not verify_update_report(dict(report, image=dict(report["image"], sha256="cd" * 32)))


def test_non_ascii_text_in_the_report_is_written_as_it_is(tmp_path):
    report = _report(operator="Jose Maria - ñandú - 日本")
    path = write_update_report(report, str(tmp_path))
    text = Path(path).read_text(encoding="utf-8")
    assert "ñandú" in text and "\\u" not in text
    assert verify_update_report(json.loads(text))


def test_the_report_goes_into_a_folder_that_does_not_exist_yet(tmp_path):
    path = write_update_report(_report(), str(tmp_path / "a" / "b"))
    assert Path(path).parent == tmp_path / "a" / "b" and Path(path).exists()


def test_three_reports_in_the_same_second_get_three_names(tmp_path, monkeypatch):
    monkeypatch.setattr(flasher_records.time, "strftime", lambda *args: "20260102_030405")
    names = [Path(write_update_report(_report(), str(tmp_path))).name for _ in range(3)]
    assert names == ["urtc_update_report_20260102_030405.json", "urtc_update_report_20260102_030405_2.json",
                     "urtc_update_report_20260102_030405_3.json"]


# -- the evidence record --------------------------------------------------------------------------------------------------------------------------

def test_signing_that_fails_raises_and_never_returns_the_record_unsigned(tmp_path):
    record = {"schema": "urtc-evidence/1"}
    with pytest.raises(ValueError, match="could not be signed"):
        seal_evidence(record, True, str(tmp_path / "missing" / "no.key"))


def test_a_key_file_that_is_not_a_key_is_refused(tmp_path):
    key = tmp_path / "junk.key"
    key.write_text("not a key", encoding="utf-8")
    with pytest.raises(ValueError, match="could not be signed"):
        seal_evidence({"schema": "urtc-evidence/1"}, True, str(key))


def test_the_message_of_a_failed_signature_never_holds_the_key_text(tmp_path):
    key = tmp_path / "junk.key"
    key.write_text("SECRET-LOOKING-TEXT-123", encoding="utf-8")
    with pytest.raises(ValueError) as caught:
        seal_evidence({}, True, str(key))
    assert "SECRET-LOOKING-TEXT-123" not in str(caught.value)


# -- version keys ---------------------------------------------------------------------------------------------------------------------------------

@pytest.mark.parametrize("text, expected", [
    ("0.3.10", (0, 3, 10)), ("v1.2", (1, 2)), ("V4", (4,)), ("1.x.3", (1,)), ("", ()), ("beta", ()), ("2.-1", (2,)), (None, ()), (7, (7,)),
    ("1..2", (1,)),
])
def test_version_keys(text, expected):
    assert _version_key(text) == expected


def test_a_longer_version_with_the_same_start_is_newer():
    assert _version_key("0.3.10") > _version_key("0.3.9") and _version_key("1.0.0") > _version_key("1.0")


# -- the recovery image ---------------------------------------------------------------------------------------------------------------------------

def _image(folder, name, manifest=None, raw=None, mtime=None):
    path = Path(folder) / name
    path.write_bytes(b"\x01" * 8)
    if raw is not None:
        Path(str(path) + ".manifest.json").write_text(raw, encoding="utf-8")
    elif manifest is not None:
        Path(str(path) + ".manifest.json").write_text(json.dumps(manifest), encoding="utf-8")
    if mtime is not None:
        os.utime(path, (mtime, mtime))
    return str(path)


MAIN = {"component": "main_application"}


@pytest.mark.parametrize("raw", ["", "{", "not json", "\x00\x00"])
def test_a_broken_manifest_leaves_the_image_out(tmp_path, raw):
    _image(tmp_path, "a.bin", raw=raw)
    assert find_recovery_image(str(tmp_path)) is None


@pytest.mark.parametrize("manifest", [[], "text", 3, None, [MAIN]])
def test_a_manifest_that_is_not_an_object_leaves_the_image_out(tmp_path, manifest):
    _image(tmp_path, "a.bin", raw=json.dumps(manifest))
    assert find_recovery_image(str(tmp_path)) is None


def test_an_image_without_a_manifest_is_never_chosen(tmp_path):
    _image(tmp_path, "a.bin")
    assert find_recovery_image(str(tmp_path)) is None


def test_the_bootloader_is_left_out_whatever_the_case_of_its_name(tmp_path):
    _image(tmp_path, "urtc_bootloader_v9.bin", dict(MAIN, version="9.0"))
    _image(tmp_path, "BootLoader.bin", dict(MAIN, version="9.1"))
    assert find_recovery_image(str(tmp_path)) is None


def test_only_the_main_application_component_counts(tmp_path):
    _image(tmp_path, "a.bin", {"component": "slave_application", "version": "9.0"})
    _image(tmp_path, "b.bin", {"component": "Main_Application", "version": "9.0"})
    _image(tmp_path, "c.bin", {"version": "9.0"})
    assert find_recovery_image(str(tmp_path)) is None


def test_another_board_is_refused_when_a_hardware_id_is_asked(tmp_path):
    _image(tmp_path, "other.bin", dict(MAIN, version="9.0", hardware_id="0x0303CB01"))
    assert find_recovery_image(str(tmp_path), THIS_HARDWARE_ID) is None
    assert find_recovery_image(str(tmp_path)) is not None  # no board asked: no check


def test_a_manifest_that_names_no_board_fits_any_board(tmp_path):
    for n, declared in enumerate((None, "")):
        folder = tmp_path / str(n)
        folder.mkdir()
        manifest = dict(MAIN, version="1.0")
        if declared is not None:
            manifest["hardware_id"] = declared
        path = _image(folder, "a.bin", manifest)
        assert find_recovery_image(str(folder), THIS_HARDWARE_ID) == path


def test_a_hardware_id_that_is_not_a_number_leaves_the_image_out(tmp_path):
    _image(tmp_path, "a.bin", dict(MAIN, version="1.0", hardware_id="not-a-number"))
    assert find_recovery_image(str(tmp_path), THIS_HARDWARE_ID) is None


@pytest.mark.parametrize("declared", [str(THIS_HARDWARE_ID), f"0x{THIS_HARDWARE_ID:08x}", f"0X{THIS_HARDWARE_ID:08X}", THIS_HARDWARE_ID])
def test_the_hardware_id_may_be_written_in_decimal_or_hexadecimal(tmp_path, declared):
    path = _image(tmp_path, "a.bin", dict(MAIN, version="1.0", hardware_id=declared))
    assert find_recovery_image(str(tmp_path), THIS_HARDWARE_ID) == path


def test_the_version_in_the_name_is_used_when_the_manifest_has_none(tmp_path):
    older = _image(tmp_path, "URTC_MAIN_v0.3.3.bin", MAIN)
    newer = _image(tmp_path, "URTC_MAIN_V0.3.10.bin", MAIN)
    assert find_recovery_image(str(tmp_path)) == newer and older != newer


def test_the_manifest_version_wins_over_the_name(tmp_path):
    named_high = _image(tmp_path, "URTC_v9.9.bin", dict(MAIN, version="0.1"))
    declared_high = _image(tmp_path, "URTC_v0.2.bin", dict(MAIN, version="5.0"))
    assert find_recovery_image(str(tmp_path)) == declared_high and named_high != declared_high


def test_a_version_that_cannot_be_read_anywhere_ranks_last(tmp_path):
    unknown = _image(tmp_path, "firmware.bin", MAIN)
    known = _image(tmp_path, "firmware_v0.0.1.bin", MAIN)
    assert find_recovery_image(str(tmp_path)) == known and unknown != known


def test_the_newest_file_breaks_a_tie_of_versions(tmp_path):
    old = _image(tmp_path, "a.bin", dict(MAIN, version="1.0"), mtime=1000)
    new = _image(tmp_path, "b.bin", dict(MAIN, version="1.0"), mtime=2000)
    assert find_recovery_image(str(tmp_path)) == new and old != new


def test_a_folder_without_images_gives_none(tmp_path):
    (tmp_path / "notes.txt").write_text("x")
    assert find_recovery_image(str(tmp_path)) is None
