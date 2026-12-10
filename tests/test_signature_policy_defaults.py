# =============================================================================
# URTC Flasher - tests/test_signature_policy_defaults.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""As shipped, an image with no release signature and a record that does not verify are refused; both can be switched off. The reports carry no account name, and
a signing key can be named by file so that it is not written in the settings."""
from __future__ import annotations

import importlib.util
import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

import flasher_config  # noqa: E402
import flasher_records  # noqa: E402
import flasher_release_signature  # noqa: E402
import urtc_flasher  # noqa: E402


def test_the_module_requires_a_release_signature_as_shipped():
    found = importlib.util.spec_from_file_location("urtc_release_signature_as_shipped", ROOT / "flasher_release_signature.py")
    fresh = importlib.util.module_from_spec(found)
    sys.modules[found.name] = fresh
    try:
        found.loader.exec_module(fresh)
    finally:
        sys.modules.pop(found.name, None)
    assert fresh.REQUIRE_RELEASE_SIGNATURE is True
    why = fresh.refusal(fresh.SignatureStatus("unsigned", "x.bin has no release signature"))
    assert "--allow-unsigned" in why and "require_release_signature" in why


def test_a_record_that_does_not_verify_is_refused_unless_the_settings_say_otherwise():
    assert flasher_config.imgsig_precheck_mode({}) == "refuse"
    assert flasher_config.imgsig_precheck_mode({"imgsig_precheck": "warn"}) == "warn"
    assert flasher_config.imgsig_precheck_mode({"imgsig_precheck": "OFF"}) == "off"
    assert flasher_config.imgsig_precheck_mode({"imgsig_precheck": "yes"}) == "refuse"


def unsigned_image(tmp_path):
    path = tmp_path / "URTC_MAIN_FIRMWARE_v0.5.0.bin"
    path.write_bytes(bytes((i * 11 + 5) & 0xFF for i in range(2048)))
    return str(path)


def test_the_command_line_refuses_an_unsigned_image_and_takes_it_only_when_told_to(tmp_path, monkeypatch):
    monkeypatch.setattr(flasher_release_signature, "REQUIRE_RELEASE_SIGNATURE", True)
    check = ["--check-only", "--force", "--file", unsigned_image(tmp_path)]
    assert urtc_flasher.run_cli(check) == 2
    assert urtc_flasher.run_cli([*check, "--allow-unsigned"]) == 0
    assert flasher_release_signature.REQUIRE_RELEASE_SIGNATURE is True      # it was for that run only
    assert urtc_flasher.run_cli(check) == 2


def _report(**extra):
    return flasher_records.build_update_report(tool_version="1", image_path="a.bin", image_sha256="0" * 64, image_size=1, target="master", installed=(0, 1),
                                               new=(0, 2), hardware_id=1, signing_key_kind=None, result="success", **extra)


def test_a_report_carries_no_user_name_by_default(monkeypatch):
    monkeypatch.setattr("getpass.getuser", lambda: "the-account-name")
    report = _report()
    assert report["operator"] == "" and "the-account-name" not in json.dumps(report)
    assert flasher_records.verify_update_report(report)


def test_an_alias_set_by_the_user_is_written(monkeypatch):
    monkeypatch.setattr(flasher_config, "load_config", lambda: {"report_operator": "  bench 2  "})
    assert _report()["operator"] == "bench 2"
    monkeypatch.setattr(flasher_config, "load_config", lambda: {"report_operator": 7})
    assert _report()["operator"] == ""


def _load(settings: dict):
    Path(flasher_config.CONFIG_FILE_PATH).write_text(json.dumps(settings), encoding="utf-8")
    said: list[str] = []
    return flasher_config._load_config_overrides(said.append), "\n".join(said)


def test_a_key_is_read_from_the_file_the_settings_name(tmp_path):
    main_key, slave_key = bytes(range(1, 33)), bytes(range(64, 96))
    (tmp_path / "main.key").write_text(main_key.hex() + "\n", encoding="utf-8")
    elsewhere = tmp_path / "keys"
    elsewhere.mkdir()
    (elsewhere / "slave.key").write_text(slave_key.hex(), encoding="utf-8")
    values, said = _load({"hmac_key_file": "main.key", "slave_hmac_key_file": str(elsewhere / "slave.key")})
    assert values[1] == main_key and values[2] == slave_key      # a relative path is next to the settings file
    assert main_key.hex() not in said and slave_key.hex() not in said


def test_a_bad_or_missing_key_file_is_said_without_showing_what_it_holds(tmp_path):
    (tmp_path / "bad.key").write_text("deadbeef-not-a-key", encoding="utf-8")
    values, said = _load({"hmac_key_file": "bad.key", "slave_hmac_key_file": "nowhere.key"})
    assert "hmac_key_file" in said and "slave_hmac_key_file" in said and "deadbeef" not in said
    assert values[2] is None or values[2] != bytes(32)
