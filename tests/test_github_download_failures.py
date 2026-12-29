# =============================================================================
# URTC Flasher - tests/test_github_download_failures.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Failures and cuts of the GitHub download path: every kind of network or server failure is a readable GitHubDownloadError, a cut transfer leaves no
file behind, hostile listings are filtered, and the messages exist in the eight languages. Nothing here reaches the network, and the random inputs
come from a generator with a fixed seed."""
from __future__ import annotations

import http.client
import io
import json
import random
import re
import urllib.error
from email.message import Message
from pathlib import Path

import pytest

import flasher_github
from flasher_github import GitHubDownloadError, download_file, fetch_release, is_sidecar, sidecars_for

ASSET = "https://github.com/JuanenRac/URTC/releases/download/v0.3.5/"
STORAGE = "https://objects.githubusercontent.com/github-production-release-asset/1/x.bin"
LANGUAGES = Path(__file__).resolve().parent.parent / "language"


class Response(io.BytesIO):
    def __init__(self, body, url=STORAGE, length="auto"):
        super().__init__(body)
        self.headers = Message()
        if length == "auto":
            length = len(body)
        if length is not None:
            self.headers["Content-Length"] = str(length)
        self._url = url

    def geturl(self):
        return self._url


class CutResponse(Response):
    """Gives the first bytes and then fails the way a dropped connection does."""

    def __init__(self, body, error, url=STORAGE):
        super().__init__(body, url=url, length=len(body) + 100)
        self._error = error
        self._given = False

    def read(self, size=-1):
        if not self._given:
            self._given = True
            return super().read(5)
        raise self._error


def _listing(assets, tag="v0.3.5"):
    return json.dumps({"tag_name": tag, "assets": assets}).encode()


def _asset(name, **extra):
    return {"name": name, "size": 3, "state": "uploaded", "browser_download_url": ASSET + name, **extra}


def _opener(monkeypatch, result):
    def urlopen(request, timeout=0):
        if isinstance(result, BaseException):
            raise result
        return result
    monkeypatch.setattr(flasher_github.urllib.request, "urlopen", urlopen)


def _http_error(code, **headers):
    message = Message()
    for key, value in headers.items():
        message[key.replace("_", "-")] = value
    return urllib.error.HTTPError("https://api.github.com/x", code, "err", message, None)


# --- the listing -------------------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("code", [404, 429, 500, 502, 503])
def test_every_http_status_of_the_listing_is_a_readable_error(monkeypatch, code):
    _opener(monkeypatch, _http_error(code))
    with pytest.raises(GitHubDownloadError) as caught:
        fetch_release()
    assert caught.value.not_found is (code == 404)
    assert str(caught.value)


def test_a_429_is_a_rate_limit_and_a_5xx_names_its_code(monkeypatch):
    _opener(monkeypatch, _http_error(429))
    with pytest.raises(GitHubDownloadError) as limited:
        fetch_release()
    _opener(monkeypatch, _http_error(502))
    with pytest.raises(GitHubDownloadError) as server:
        fetch_release()
    assert str(limited.value) != str(server.value)


def test_a_403_without_headers_is_a_refusal_and_not_a_rate_limit(monkeypatch):
    error = _http_error(403)
    error.headers = None
    assert flasher_github._is_rate_limited(error) is False
    _opener(monkeypatch, error)
    with pytest.raises(GitHubDownloadError):
        fetch_release()


def test_a_retry_after_header_alone_is_a_rate_limit():
    assert flasher_github._is_rate_limited(_http_error(403, Retry_After="30")) is True
    assert flasher_github._is_rate_limited(_http_error(403, X_RateLimit_Remaining="5")) is False


@pytest.mark.parametrize("failure", [
    urllib.error.URLError("no route"),
    TimeoutError(),
    http.client.IncompleteRead(b"par"),
    http.client.RemoteDisconnected("closed"),
    ConnectionResetError("reset"),
    OSError("unreachable"),
])
def test_a_failure_of_the_network_never_escapes_as_its_own_type(monkeypatch, failure):
    _opener(monkeypatch, failure)
    with pytest.raises(GitHubDownloadError):
        fetch_release()


@pytest.mark.parametrize("body", [b"", b"{", b"not json", b"\xff\xfe", b"[" * 5000 + b"]" * 5000])
def test_a_body_that_is_not_json_is_a_bad_response(monkeypatch, body):
    _opener(monkeypatch, Response(body))
    with pytest.raises(GitHubDownloadError):
        fetch_release()


@pytest.mark.parametrize("document", [None, 3, "text", [], {"assets": None}, {"assets": {}}, {"tag_name": "v1"}])
def test_a_listing_of_the_wrong_shape_is_refused(monkeypatch, document):
    _opener(monkeypatch, Response(json.dumps(document).encode()))
    with pytest.raises(GitHubDownloadError):
        fetch_release()


def test_hostile_assets_are_dropped_and_good_ones_stay(monkeypatch):
    assets = [
        _asset("good.bin"),
        "a string",
        None,
        7,
        {"name": 5, "browser_download_url": ASSET + "x"},
        {"name": "no-url.bin"},
        {"name": "", "browser_download_url": ASSET + "x"},
        {"name": "empty-url.bin", "browser_download_url": ""},
        _asset("../escape.bin"),
        _asset("sub/dir.bin"),
        _asset(".."),
        _asset("half.bin", state="starter"),
        _asset("other.sha256"),
    ]
    _opener(monkeypatch, Response(_listing(assets)))
    tag, entries = fetch_release()
    assert tag == "v0.3.5"
    assert [e["name"] for e in entries] == ["good.bin", "other.sha256"]


def test_a_listing_without_a_tag_name_and_without_a_size_still_works(monkeypatch):
    asset = {"name": "a.bin", "browser_download_url": ASSET + "a.bin"}
    _opener(monkeypatch, Response(json.dumps({"assets": [asset]}).encode()))
    logged = []
    tag, entries = fetch_release(log=logged.append)
    assert tag == ""
    assert entries == [{"name": "a.bin", "size": 0, "download_url": ASSET + "a.bin"}]
    assert len(logged) == 3


def test_the_log_is_optional_and_silent_failures_do_not_change_the_result(monkeypatch):
    _opener(monkeypatch, Response(_listing([_asset("a.bin")])))
    assert fetch_release(log=None)[1][0]["name"] == "a.bin"


# --- tags --------------------------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("tag", [None, "", "   ", "\t\n"])
def test_a_blank_tag_means_the_latest_release(tag):
    assert flasher_github._release_url(tag).endswith("/releases/latest")


def test_a_version_and_its_v_form_name_the_same_release():
    assert flasher_github._release_url("0.3.5") == flasher_github._release_url("v0.3.5") == flasher_github.GITHUB_API_BASE + "/tags/v0.3.5"
    assert flasher_github._release_url("  0.3.5  ").endswith("/tags/v0.3.5")


@pytest.mark.parametrize("tag", ["-x", ".x", "a/b", "a b", "a?b", "a#b", "../x", "x" * 65, "ü", "a\nb", "a%2fb"])
def test_a_tag_with_a_character_that_changes_the_address_is_refused(tag):
    with pytest.raises(GitHubDownloadError):
        flasher_github._release_url(tag)


def test_the_longest_tag_that_is_allowed_is_accepted():
    assert flasher_github._release_url("v" + "1" * 63).endswith("1" * 63)


def test_random_tags_never_give_an_address_outside_the_releases_of_the_project():
    rng = random.Random(20260101)
    alphabet = "abcXYZ019._-/ ?#%:@\\\n\u00fc"
    for _ in range(500):
        tag = "".join(rng.choice(alphabet) for _ in range(rng.randint(0, 70)))
        try:
            url = flasher_github._release_url(tag)
        except GitHubDownloadError:
            continue
        assert url.startswith(flasher_github.GITHUB_API_BASE + "/")
        assert "?" not in url and "#" not in url and " " not in url
        assert url.count("/tags/") <= 1


# --- the download ------------------------------------------------------------------------------------------------------------------------------
@pytest.mark.parametrize("url", [
    "http://github.com/JuanenRac/URTC/releases/download/v1/a.bin",
    "https://evil.example/JuanenRac/URTC/releases/download/v1/a.bin",
    "https://github.com.evil.example/JuanenRac/URTC/releases/download/v1/a.bin",
    "https://notgithub.com/JuanenRac/URTC/releases/download/v1/a.bin",
    "https://objects.githubusercontent.com.evil.example/x",
    "ftp://github.com/JuanenRac/URTC/releases/download/v1/a.bin",
    "file:///C:/x.bin",
    "//github.com/x",
    "",
    "github.com/JuanenRac/URTC/releases/download/v1/a.bin",
])
def test_an_address_outside_the_allowed_hosts_is_refused_before_any_request(monkeypatch, tmp_path, url):
    called = []
    monkeypatch.setattr(flasher_github.urllib.request, "urlopen", lambda *a, **k: called.append(a))
    with pytest.raises(GitHubDownloadError):
        download_file(url, str(tmp_path / "a.bin"))
    assert called == []
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("path", ["/other/repo/releases/download/v1/a.bin", "/JuanenRac/URTC/archive/main.zip", "/JuanenRac/URTC-FLASHER/releases/download/v1/a.bin", "/"])
def test_on_github_only_an_asset_of_this_project_is_downloaded(monkeypatch, tmp_path, path):
    monkeypatch.setattr(flasher_github.urllib.request, "urlopen", lambda *a, **k: pytest.fail("the request must not be made"))
    with pytest.raises(GitHubDownloadError):
        download_file("https://github.com" + path, str(tmp_path / "a.bin"))


def test_a_redirect_to_a_host_that_is_not_allowed_discards_the_download(monkeypatch, tmp_path):
    _opener(monkeypatch, Response(b"abc", url="https://evil.example/a.bin"))
    with pytest.raises(GitHubDownloadError):
        download_file(ASSET + "a.bin", str(tmp_path / "a.bin"))
    assert list(tmp_path.iterdir()) == []


@pytest.mark.parametrize("error", [
    urllib.error.URLError("dns"),
    TimeoutError(),
    http.client.IncompleteRead(b"x"),
    ConnectionAbortedError("cut"),
])
def test_a_transfer_cut_in_the_middle_leaves_neither_the_file_nor_a_part_file(monkeypatch, tmp_path, error):
    dest = tmp_path / "a.bin"
    _opener(monkeypatch, CutResponse(b"abcdefghij", error))
    with pytest.raises(GitHubDownloadError):
        download_file(ASSET + "a.bin", str(dest))
    assert list(tmp_path.iterdir()) == []


def test_an_http_error_while_opening_is_a_readable_error(monkeypatch, tmp_path):
    _opener(monkeypatch, _http_error(500))
    with pytest.raises(GitHubDownloadError):
        download_file(ASSET + "a.bin", str(tmp_path / "a.bin"))
    assert list(tmp_path.iterdir()) == []


def test_a_destination_that_cannot_be_written_is_a_write_failure(monkeypatch, tmp_path):
    _opener(monkeypatch, Response(b"abc"))
    with pytest.raises(GitHubDownloadError):
        download_file(ASSET + "a.bin", str(tmp_path / "missing-folder" / "a.bin"))


def test_a_stale_part_file_is_replaced_and_never_reused(monkeypatch, tmp_path):
    dest = tmp_path / "a.bin"
    (tmp_path / "a.bin.part").write_bytes(b"old and longer than the new body")
    _opener(monkeypatch, Response(b"new"))
    assert download_file(ASSET + "a.bin", str(dest)) == 3
    assert dest.read_bytes() == b"new"
    assert not (tmp_path / "a.bin.part").exists()


@pytest.mark.parametrize("header", ["abc", "", "-", "1.5"])
def test_a_content_length_that_is_not_a_number_is_ignored_and_the_listing_size_still_counts(monkeypatch, tmp_path, header):
    response = Response(b"abcd", length=None)
    response.headers["Content-Length"] = header
    _opener(monkeypatch, response)
    assert download_file(ASSET + "a.bin", str(tmp_path / "a.bin"), expected_size=4) == 4
    _opener(monkeypatch, Response(b"abcd", length=None))
    with pytest.raises(GitHubDownloadError):
        download_file(ASSET + "b.bin", str(tmp_path / "b.bin"), expected_size=5)
    assert not (tmp_path / "b.bin").exists()


def test_a_file_without_any_announced_size_is_accepted_as_it_comes(monkeypatch, tmp_path):
    _opener(monkeypatch, Response(b"abcd", length=None))
    assert download_file(ASSET + "a.bin", str(tmp_path / "a.bin")) == 4


def test_a_padded_body_is_discarded_too(monkeypatch, tmp_path):
    _opener(monkeypatch, Response(b"abcdef", length=4))
    with pytest.raises(GitHubDownloadError):
        download_file(ASSET + "a.bin", str(tmp_path / "a.bin"))
    assert list(tmp_path.iterdir()) == []


def test_progress_only_rises_and_ends_at_one_hundred(monkeypatch, tmp_path):
    body = bytes(range(256)) * 100
    _opener(monkeypatch, Response(body))
    seen = []
    download_file(ASSET + "a.bin", str(tmp_path / "a.bin"), progress_cb=seen.append)
    assert seen == sorted(seen)
    assert seen[-1] == 100
    assert all(0 <= value <= 100 for value in seen)


def test_the_log_names_the_file_and_the_size_written(monkeypatch, tmp_path):
    _opener(monkeypatch, Response(b"abc"))
    logged = []
    download_file(ASSET + "a.bin", str(tmp_path / "a.bin"), log=logged.append)
    assert len(logged) == 2


def test_an_empty_file_is_written_when_nothing_was_announced(monkeypatch, tmp_path):
    _opener(monkeypatch, Response(b"", length=None))
    assert download_file(ASSET + "a.bin", str(tmp_path / "a.bin")) == 0
    assert (tmp_path / "a.bin").read_bytes() == b""


# --- sidecars ----------------------------------------------------------------------------------------------------------------------------------
def test_the_files_that_travel_with_an_image_are_its_sidecars():
    assert all(is_sidecar("a.bin" + suffix) for suffix in (".sha256", ".manifest.json", ".sig", ".imgsig"))
    assert not any(is_sidecar(name) for name in ("a.bin", "a.sha256.bak", "sha256", "", "a.bin.sigx"))


def test_the_sidecars_of_an_image_come_in_a_fixed_order_and_only_its_own():
    entries = [{"name": n} for n in ("b.bin.sha256", "a.bin.manifest.json", "a.bin", "a.bin.sha256", "ab.bin.sha256")]
    assert [e["name"] for e in sidecars_for(entries, "a.bin")] == ["a.bin.sha256", "a.bin.manifest.json"]
    signed = entries + [{"name": "a.bin.imgsig"}, {"name": "a.bin.sig"}, {"name": "b.bin.sig"}]
    assert [e["name"] for e in sidecars_for(signed, "a.bin")][2:] == ["a.bin.sig", "a.bin.imgsig"]
    assert sidecars_for(entries, "none.bin") == []
    assert sidecars_for([], "a.bin") == []


# --- the messages exist in the eight languages ---------------------------------------------------------------------------------------------------
def _messages(path):
    found = {}
    for line in path.read_text(encoding="utf-8").splitlines():
        if line.startswith(("ERR_GITHUB_", "LOG_GITHUB_")) and "=" in line:
            key, _, value = line.partition("=")
            found[key] = value
    return found


def test_every_message_of_this_module_exists_in_every_language_with_the_same_fields():
    source = Path(flasher_github.__file__).read_text(encoding="utf-8")
    used = set(re.findall(r'_\("((?:ERR|LOG)_GITHUB_[A-Z_]+)"', source))
    assert used
    english = _messages(LANGUAGES / "english.lng")
    files = sorted(LANGUAGES.glob("*.lng"))
    assert len(files) == 8
    for key in used:
        assert key in english, key
    for path in files:
        found = _messages(path)
        for key in used:
            assert key in found, f"{path.name}: {key}"
            assert found[key].strip(), f"{path.name}: {key} is empty"
            assert sorted(re.findall(r"\{(\w+)\}", found[key])) == sorted(re.findall(r"\{(\w+)\}", english[key])), f"{path.name}: {key}"
