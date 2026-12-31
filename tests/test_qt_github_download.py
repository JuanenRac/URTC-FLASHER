# =============================================================================
# URTC Flasher - the Qt Quick deck lists a GitHub release, downloads the chosen image with its digest files
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
import hashlib
import os
import struct
import tempfile
import unittest
from unittest import mock

import pytest

try:
    import qt_flasher
except ImportError:  # PySide6 is not installed
    qt_flasher = None

import flasher_image_trust as trust
import flasher_protocol
from flasher_config import THIS_HARDWARE_ID
from urtc_can import ed25519

IMAGE = {"name": "URTC_MAIN_FIRMWARE_v9.9.9.bin", "download_url": "https://github.com/x", "size": 2048}
SHA = {"name": "URTC_MAIN_FIRMWARE_v9.9.9.bin.sha256", "download_url": "https://github.com/y", "size": 5}
MANIFEST = {"name": "URTC_MAIN_FIRMWARE_v9.9.9.bin.manifest.json", "download_url": "https://github.com/z", "size": 50}
OTHER = {"name": "URTC_SLAVE_APP_v9.9.9.bin", "download_url": "https://github.com/w", "size": 10}


class Inline:
    """Runs the thread body at once so the test needs no waiting."""

    def __init__(self, target=None, args=(), **kwargs):
        self.target, self.args = target, args

    def start(self):
        self.target(*self.args)


@unittest.skipIf(qt_flasher is None, "PySide6 is not available")
class QtGithubDownloadTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.addCleanup(self.folder.cleanup)
        self.bridge = qt_flasher.FlasherQtBridge()
        self.logs = []
        self.bridge._log = self.logs.append
        self.asked, self.written = [], []

        def fake_fetch(tag=None, log=None, only_firmware=True):
            self.asked.append(tag)
            if self.fetch_error:
                raise self.fetch_error
            return "v9.9.9", self.entries

        def fake_download(url, dest, log=None, progress_cb=None, expected_size=None):
            self.written.append(os.path.basename(dest))
            if progress_cb:
                progress_cb(100)
            with open(dest, "wb") as stream:
                stream.write(b"x")

        self.fetch_error = None
        self.entries = [IMAGE, SHA, MANIFEST, OTHER]
        for patch in (
            mock.patch.object(qt_flasher, "FIRMWARE_FOLDER", self.folder.name),
            mock.patch.object(qt_flasher, "fetch_release", fake_fetch),
            mock.patch.object(qt_flasher, "download_file", fake_download),
            mock.patch.object(qt_flasher.threading, "Thread", Inline),
        ):
            patch.start()
            self.addCleanup(patch.stop)

    def test_the_listing_shows_the_images_with_a_readable_size_and_hides_their_digest_files(self):
        self.bridge.loadRelease("")
        names = [item["name"] for item in self.bridge.releaseImages]
        self.assertEqual(names, [IMAGE["name"], OTHER["name"]])
        self.assertEqual(self.bridge.releaseImages[0]["size"], "2.0 KiB")
        self.assertEqual(self.asked, [None])
        self.assertIn("v9.9.9", self.bridge.releaseStatus)

    def test_a_typed_tag_is_asked_for_and_an_empty_one_means_the_newest(self):
        self.bridge.loadRelease(" v0.3.6 ")
        self.bridge.loadRelease("")
        self.assertEqual(self.asked, ["v0.3.6", None])

    def test_a_failed_lookup_is_reported_not_raised_and_clears_the_list(self):
        self.bridge.loadRelease("")
        self.fetch_error = qt_flasher.GitHubDownloadError("offline")
        self.bridge.loadRelease("")
        self.assertEqual(self.bridge.releaseImages, [])
        self.assertIn("offline", self.bridge.releaseStatus)
        self.assertFalse(self.bridge.releaseBusy)
        self.assertTrue(any(line.startswith("GITHUB_FAILED") for line in self.logs))

    def test_an_empty_release_says_so(self):
        self.entries = []
        self.bridge.loadRelease("")
        self.assertEqual(self.bridge.releaseImages, [])
        self.assertTrue(self.bridge.releaseStatus)

    def test_only_the_chosen_image_and_its_own_digest_files_are_downloaded(self):
        self.bridge.loadRelease("")
        self.bridge.downloadReleaseFile(IMAGE["name"])
        self.assertEqual(sorted(self.written), sorted([IMAGE["name"], SHA["name"], MANIFEST["name"]]))
        self.assertNotIn(OTHER["name"], self.written)
        self.assertEqual(self.bridge.releaseProgress, 100)
        self.assertFalse(self.bridge.releaseBusy)
        self.assertTrue(any(line.startswith("GITHUB_DOWNLOADED") for line in self.logs))

    def test_the_downloaded_image_shows_up_in_the_firmware_list(self):
        self.bridge.loadRelease("")
        with mock.patch.object(self.bridge, "scanFirmware") as rescan:
            self.bridge.downloadReleaseFile(IMAGE["name"])
        rescan.assert_called_once()

    def test_an_existing_file_waits_for_a_yes_before_it_is_replaced(self):
        path = os.path.join(self.folder.name, IMAGE["name"])
        with open(path, "wb") as stream:
            stream.write(b"mine")
        self.bridge.loadRelease("")
        self.bridge.downloadReleaseFile(IMAGE["name"])
        self.assertEqual(self.written, [])
        self.assertEqual(self.bridge.releaseOverwriteName, IMAGE["name"])
        self.assertIn(IMAGE["name"], self.bridge.releaseOverwriteQuestion)
        self.bridge.cancelReleaseOverwrite()
        self.assertEqual(self.bridge.releaseOverwriteName, "")
        with open(path, "rb") as stream:
            self.assertEqual(stream.read(), b"mine")
        self.bridge.downloadReleaseFile(IMAGE["name"])
        self.bridge.confirmReleaseOverwrite()
        self.assertIn(IMAGE["name"], self.written)

    def test_a_name_that_leaves_the_firmware_folder_or_is_not_listed_is_never_written(self):
        evil = {"name": "../evil.bin", "download_url": "https://github.com/x", "size": 1}
        self.entries = [evil]
        self.bridge.loadRelease("")
        self.bridge.downloadReleaseFile("../evil.bin")
        self.bridge.downloadReleaseFile("never_listed.bin")
        self.assertEqual(self.written, [])

    def test_a_digest_file_cannot_be_downloaded_on_its_own(self):
        self.bridge.loadRelease("")
        self.bridge.downloadReleaseFile(SHA["name"])
        self.assertEqual(self.written, [])

    def test_a_failed_download_is_reported(self):
        self.bridge.loadRelease("")

        def broken(url, dest, **kwargs):
            raise qt_flasher.GitHubDownloadError("size differs")

        with mock.patch.object(qt_flasher, "download_file", broken):
            self.bridge.downloadReleaseFile(IMAGE["name"])
        self.assertIn("size differs", self.bridge.releaseStatus)
        self.assertFalse(self.bridge.releaseBusy)

    def _download_failing_at(self, failing: str, error=None):
        working = qt_flasher.download_file

        def flaky(url, dest, **kwargs):
            if os.path.basename(dest) == failing:
                raise error or qt_flasher.GitHubDownloadError("cut")
            working(url, dest, **kwargs)

        with mock.patch.object(qt_flasher, "download_file", flaky):
            self.bridge.downloadReleaseFile(IMAGE["name"])

    def test_an_image_is_not_left_behind_when_one_of_its_files_fails_to_download(self):
        for failing in (SHA["name"], MANIFEST["name"]):
            for error in (None, RuntimeError("odd")):
                self.bridge.loadRelease("")
                self._download_failing_at(failing, error)
                self.assertEqual(os.listdir(self.folder.name), [], failing)
                self.assertFalse(self.bridge.releaseBusy)
        self.assertFalse(any(line.startswith("GITHUB_DOWNLOADED") for line in self.logs))

    def test_an_earlier_copy_survives_a_download_that_fails_half_way(self):
        for name in (IMAGE["name"], SHA["name"]):
            with open(os.path.join(self.folder.name, name), "wb") as stream:
                stream.write(b"mine")
        self.bridge.loadRelease("")
        self.bridge.downloadReleaseFile(IMAGE["name"])
        self._download_failing_at(SHA["name"])
        self.assertEqual(sorted(os.listdir(self.folder.name)), sorted([IMAGE["name"], SHA["name"]]))
        for name in (IMAGE["name"], SHA["name"]):
            with open(os.path.join(self.folder.name, name), "rb") as stream:
                self.assertEqual(stream.read(), b"mine")

    def test_the_image_is_moved_into_the_folder_after_its_files_and_nothing_else_stays(self):
        moved = []
        replace = os.replace

        def noting(source, target):
            moved.append(os.path.basename(target))
            replace(source, target)

        self.bridge.loadRelease("")
        with mock.patch.object(qt_flasher.os, "replace", noting):
            self.bridge.downloadReleaseFile(IMAGE["name"])
        self.assertEqual(moved, [SHA["name"], MANIFEST["name"], IMAGE["name"]])
        self.assertEqual(sorted(os.listdir(self.folder.name)), sorted([IMAGE["name"], SHA["name"], MANIFEST["name"]]))

    def test_a_file_that_cannot_be_moved_into_place_is_reported_and_the_image_stays_out(self):
        self.bridge.loadRelease("")
        with mock.patch.object(qt_flasher.os, "replace", side_effect=OSError("locked")):
            self.bridge.downloadReleaseFile(IMAGE["name"])
        self.assertIn("locked", self.bridge.releaseStatus)
        self.assertEqual(os.listdir(self.folder.name), [])


# --- the signatures of a downloaded image ------------------------------------------------------------------------------------------------
RECORD_NAME = "URTC_MAIN_FIRMWARE_v0.8.0.1.bin"
RECORD_IMAGE = bytes(range(256)) * 3
SEED = hashlib.sha256(b"urtc public development image key v1").digest()


def _record() -> bytes:
    kid = trust.key_id(ed25519.public_key(SEED))
    counter = struct.pack(">I", 7)
    message = b"URTC-IMG-SIG-V1\x00" + trust.header28(RECORD_IMAGE, THIS_HARDWARE_ID, (0, 8, 0, 1)) + hashlib.sha256(RECORD_IMAGE).digest() + counter + kid
    return kid + counter + ed25519.sign(SEED, message)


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
    monkeypatch.setattr(qt_flasher.threading, "Thread", Inline)
    bridge.loadRelease("")
    with mock.patch.object(bridge, "scanFirmware"):
        bridge.downloadReleaseFile(RECORD_NAME)
    return bridge, logs


@unittest.skipIf(qt_flasher is None, "PySide6 is not available")
def test_a_downloaded_image_passes_the_check_made_before_flashing(monkeypatch, tmp_path):
    record = _record().hex().encode() + b"\n"
    bridge, logs = _download(monkeypatch, tmp_path, {RECORD_NAME: RECORD_IMAGE, RECORD_NAME + ".sig": b"s", RECORD_NAME + ".imgsig": record})
    assert not any(line.startswith("GITHUB_FAILED") for line in logs)
    assert ".imgsig" not in bridge.releaseStatus

    monkeypatch.setattr(flasher_protocol, "IMGSIG_PRECHECK", "refuse")
    flash = flasher_protocol.URTCFlasher(object(), log=lambda _line: None)
    path = str(tmp_path / RECORD_NAME)
    found = flash._record_for(path)
    assert flash._check_record_signature(path, (tmp_path / RECORD_NAME).read_bytes(), found, THIS_HARDWARE_ID) == trust.OK


@pytest.mark.parametrize("absent", [".imgsig", ".sig"])
@unittest.skipIf(qt_flasher is None, "PySide6 is not available")
def test_a_release_without_one_of_the_signatures_is_said_in_the_window(monkeypatch, tmp_path, absent):
    files = {RECORD_NAME: RECORD_IMAGE, RECORD_NAME + ".sig": b"s", RECORD_NAME + ".imgsig": b"00"}
    del files[RECORD_NAME + absent]
    bridge, logs = _download(monkeypatch, tmp_path, files)
    assert f"GITHUB_FAILED {RECORD_NAME}{absent}" in logs
    assert RECORD_NAME + absent in bridge.releaseStatus


if __name__ == "__main__":
    unittest.main()
