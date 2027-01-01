# =============================================================================
# URTC-COMMON - src/urtc_common/update_service.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""What a program needs on top of ``self_update`` to offer "Check for updates": the options, the key it trusts and the steps.

``self_update`` has the rules (versions, hosts, size, SHA-256, signature, safe extraction, rollback) and no opinion about
the person. This module adds the part every window of the family shares, so the flasher, the tester and the updater
say the same thing and none of them can be made to update by itself:

* **Options** (``UpdatePolicy``), all conservative by default. ``auto_check`` is off: the program never contacts the
  network until the person asks. ``require_confirmation`` is on: ``install`` refuses unless the caller says the person
  confirmed, after seeing the version and the notes. There is no option to skip the
  checksum or the signature, and none to add a host: the signed package of a release is the only thing installed.
  Each option can come from the saved settings or from the environment (``URTC_UPDATE_AUTO_CHECK=1``, ``URTC_UPDATE_REQUIRE_CONFIRMATION=0``);
  the environment wins, and ``lowering_warnings`` says in words when a run lowers a protection the settings had on.
* **The pinned key.** ``RELEASE_PUBLIC_KEY_HEX`` is the Ed25519 key of the releases (the one that also signs the
  firmware images), ``RELEASE_KEY_ID`` its identifier (the first sixteen hex digits of the SHA-256 of the key).
* **The steps** (``UpdateService``): ``check`` (one request, nothing downloaded), ``prepare`` (download and verify, nothing
  installed), ``install`` (needs the confirmation), ``rollback``, and ``mark_started`` for the program to call once its
  window is up, so a release that cannot start is replaced by the previous one by the launcher (``launcher.py``).

No window, no thread and no global state: the program calls the steps from its own worker and draws the result.
Standard library only.
"""
from __future__ import annotations

import hashlib
import http.client
import json
import os
import platform as _platform
import re
import urllib.request
from collections.abc import Callable, Mapping
from dataclasses import dataclass
from typing import Any
from pathlib import Path

from . import self_update as su

RELEASE_PUBLIC_KEY_HEX = "4020c46d76c8ebacb64c5c7b9f3e7c62475afeb133d7421591988174e0f5dc90"
RELEASE_KEY_ID = hashlib.sha256(bytes.fromhex(RELEASE_PUBLIC_KEY_HEX)).hexdigest()[:16]
GITHUB_OWNER = "JuanenRac"
USER_AGENT = "urtc-self-update/1"
PENDING_FILE = "first_start_pending.txt"
_PACKAGE_NAME = re.compile(r"^(?P<app>[a-z][a-z0-9-]*?)-(?P<version>\d{1,4}(?:\.\d{1,4}){2,3})-(?P<platform>(?:windows|linux|macos)-(?:x64|arm64))\.(?:zip|tar\.gz)\Z", re.ASCII)

ENV_AUTO_CHECK = "URTC_UPDATE_AUTO_CHECK"
ENV_REQUIRE_CONFIRMATION = "URTC_UPDATE_REQUIRE_CONFIRMATION"
ENV_ROOT = "URTC_UPDATE_ROOT"


# --- options ----------------------------------------------------------------------------------------------------
@dataclass(frozen=True)
class UpdatePolicy:
    """The options of the update. The defaults are the conservative ones."""

    auto_check: bool = False
    require_confirmation: bool = True


def _env_flag(environ: Mapping[str, str], name: str) -> bool | None:
    value = str(environ.get(name, "")).strip().lower()
    if value in {"1", "true", "yes", "on"}:
        return True
    if value in {"0", "false", "no", "off"}:
        return False
    return None


def policy_from(settings: Mapping[str, object] | None = None, environ: Mapping[str, str] | None = None) -> UpdatePolicy:
    """Saved settings (``update_auto_check`` ...) first, the environment over them; anything not a boolean falls back to the default."""
    settings = settings or {}
    environ = os.environ if environ is None else environ
    defaults = UpdatePolicy()

    def pick(key: str, env: str, default: bool) -> bool:
        flag = _env_flag(environ, env)
        if flag is not None:
            return flag
        value = settings.get(key)
        return value if isinstance(value, bool) else default

    return UpdatePolicy(
        auto_check=pick("update_auto_check", ENV_AUTO_CHECK, defaults.auto_check),
        require_confirmation=pick("update_require_confirmation", ENV_REQUIRE_CONFIRMATION, defaults.require_confirmation),
    )


def lowering_warnings(saved: UpdatePolicy, effective: UpdatePolicy) -> list[str]:
    """Codes of the protections that ``effective`` (a run) lowers below ``saved``: confirmation off, check on its own on."""
    found = []
    if saved.require_confirmation and not effective.require_confirmation:
        found.append("confirmation_off")
    if not saved.auto_check and effective.auto_check:
        found.append("auto_check_on")
    return found


def is_lowering(old: UpdatePolicy, new: UpdatePolicy) -> bool:
    """True when saving ``new`` over ``old`` lowers a protection (the window asks before saving it)."""
    return bool(lowering_warnings(old, new))


# --- places and the network -------------------------------------------------------------------------------------
def default_root(app: str, environ: Mapping[str, str] | None = None, system: str | None = None) -> Path:
    """Where the releases of ``app`` are kept: ``URTC_UPDATE_ROOT``, or the data folder of the person."""
    environ = os.environ if environ is None else environ
    explicit = str(environ.get(ENV_ROOT, "")).strip()
    if explicit:
        return Path(explicit) / app
    system = (system or _platform.system()).lower()
    if system == "windows":
        base = Path(environ.get("LOCALAPPDATA") or Path.home() / "AppData" / "Local")
    elif system == "darwin":
        base = Path.home() / "Library" / "Application Support"
    else:
        base = Path(environ.get("XDG_DATA_HOME") or Path.home() / ".local" / "share")
    return base / "URTC" / app


class _CheckedRedirects(urllib.request.HTTPRedirectHandler):
    """Follows a redirect only when its target is also https on an allowed host (a release asset is served from another
    GitHub host, but never from plain http or from a host outside the list)."""

    def redirect_request(self, req, fp, code, msg, headers, newurl):  # type: ignore[no-untyped-def]
        su.check_host(newurl)
        return super().redirect_request(req, fp, code, msg, headers, newurl)


def urllib_fetch(url: str, timeout: float = 20.0):
    """The default ``fetch``: https only, on the allowed hosts, also after every redirect (the caller of ``self_update``
    checks the first address again)."""
    su.check_host(url)
    request = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept": "application/vnd.github+json, application/octet-stream"})
    opener = urllib.request.build_opener(_CheckedRedirects)
    return opener.open(request, timeout=timeout)  # noqa: S310 - the scheme and the host were checked above


@dataclass(frozen=True)
class Prepared:
    """A package that was downloaded and verified and has not been installed."""

    offer: su.Offer
    path: Path
    sha256: str


class UpdateService:
    """The steps of "Check for updates" for one program.

    ``busy`` returns the text of an operation that must not be interrupted (or ``None``); ``fetch`` and ``platform`` are
    parameters so the tests need neither the network nor a given system.
    """

    def __init__(
        self,
        app: str,
        installed: str,
        root: str | Path | None = None,
        policy: UpdatePolicy | None = None,
        public_key_hex: str = RELEASE_PUBLIC_KEY_HEX,
        key_id: str = RELEASE_KEY_ID,
        repo: str | None = None,
        fetch: Callable[[str], Any] = urllib_fetch,
        platform: str | None = None,
        busy: Callable[[], str | None] | None = None,
    ) -> None:
        su.parse_version(installed)
        self.app = app
        self.installed = installed
        self.root = Path(root) if root is not None else default_root(app)
        self.policy = policy or UpdatePolicy()
        self.public_key_hex = public_key_hex
        self.key_id = key_id
        self.repo = repo or f"{GITHUB_OWNER}/{app.upper()}"
        self.fetch = fetch
        self.platform = platform or su.platform_tag(_platform.system(), _platform.machine())
        self.busy = busy

    # -- steps -----------------------------------------------------------------------------------------------
    def release_url(self) -> str:
        return f"https://api.github.com/repos/{self.repo}/releases/latest"

    def check(self) -> su.Offer | None:
        """One request. Returns the offer, or None when this version is the latest (or the newest has no package for this system)."""
        try:
            with self.fetch(self.release_url()) as stream:
                raw = stream.read(2 * 1024 * 1024 + 1)
        except http.client.HTTPException as error:      # cut in the middle, or not an HTTP answer: a network error like the others
            raise OSError(f"the answer was cut short: {error!r}") from error
        if len(raw) > 2 * 1024 * 1024:
            raise su.UpdateError("too_big", "release listing")
        try:
            release = json.loads(raw.decode("utf-8"))
        except (ValueError, RecursionError) as error:
            raise su.UpdateError("bad_release_listing", "the release listing is not JSON") from error
        offer = su.find_update(release, self.app, self.installed, self.platform)
        newer = None if offer else su.newer_release(release, self.installed)
        self._note(event="check", result="offer" if offer else "none", offered=offer.version if offer else None)
        if newer and not su.has_package(release, self.app, newer, self.platform):
            raise su.UpdateError("unsupported_platform", f"{newer} has no package for {self.platform}")
        if offer:
            self._refuse_installed(offer.version)
        return offer

    def _refuse_installed(self, version: str) -> None:
        """A program started from another folder (the code folder) must not be offered the release that is already installed next to it."""
        current = su.current_version(self.root)
        if current is not None and current != self.installed and not su.is_newer(current, version):
            raise su.UpdateError("already_installed", f"{version} is already installed: start it with python -m urtc_common.launcher {self.root}")

    def prepare(self, offer: su.Offer, progress: Callable[[int, int], None] | None = None) -> Prepared:
        """Downloads and verifies; installs nothing. The package never reaches ``install`` unless it passed the checksum and the signature."""
        folder = self.root / "downloads"
        try:
            path, sha, signature = su.download_package(offer, self.fetch, folder, progress)
        except http.client.HTTPException as error:
            raise OSError(f"the download was cut short: {error!r}") from error
        try:
            su.verify_package(offer, path, sha, signature, self.public_key_hex, self.key_id)
        except BaseException:
            try:
                path.unlink()
            except OSError:
                pass
            self._note(event="verify", result="refused", offered=offer.version)
            raise
        self._note(event="verify", result="ok", offered=offer.version, sha256=sha)
        return Prepared(offer, path, sha)

    def prepare_local(self, package: str | Path) -> Prepared:
        """Verifies a package file the person has on disk, next to its ``.sha256`` and ``.sig`` (for a machine without network). The name must be
        ``<app>-<version>-<platform>.zip`` / ``.tar.gz`` for this program and this system, and the version strictly higher than the installed one;
        the checksum and the signature are held to the same pinned key as a download."""
        path = Path(package)
        match = _PACKAGE_NAME.match(path.name)
        if match is None:
            raise su.UpdateError("bad_package_name", path.name)
        app, version, platform = match.group("app"), match.group("version"), match.group("platform")
        if app != self.app:
            raise su.UpdateError("app_info_mismatch", f"{path.name} is for {app}, not for {self.app}")
        if platform != self.platform:
            raise su.UpdateError("unsupported_platform", f"{path.name} is for {platform}, this system is {self.platform}")
        if not su.is_newer(self.installed, version):
            raise su.UpdateError("not_newer", f"{version} is not higher than the installed {self.installed}")
        self._refuse_installed(version)
        try:
            sha = path.with_name(path.name + ".sha256").read_text(encoding="ascii").split()[0].lower()
            signature = bytes.fromhex(path.with_name(path.name + ".sig").read_text(encoding="ascii").strip())
        except (OSError, IndexError, ValueError) as error:
            raise su.UpdateError("incomplete_release", f"{path.name} needs its .sha256 and .sig next to it") from error
        asset = su.Asset(path.name, "", path.stat().st_size)
        offer = su.Offer(app, version, platform, "v" + version, "", "", asset, asset, asset, "")
        su.verify_package(offer, path, sha, signature, self.public_key_hex, self.key_id)
        self._note(event="verify", result="ok", offered=version, sha256=sha, source="file")
        return Prepared(offer, path, sha)

    def install(self, prepared: Prepared, confirmed: bool = False) -> Path:
        """Installs a prepared package. Without ``confirmed`` (and while the policy asks for it) nothing is touched."""
        if self.policy.require_confirmation and not confirmed:
            raise su.UpdateError("confirmation_required", "the person has not confirmed this update")
        reason = self.busy() if self.busy else None
        # the protection of the first start is written BEFORE current.txt changes: a cut between the two must not leave a new release active without it
        # (the launcher drops a mark that is not about the release it ran)
        pending = self.root / PENDING_FILE
        before = pending.read_bytes() if pending.is_file() else None
        self.root.mkdir(parents=True, exist_ok=True)
        pending.write_text(prepared.offer.version + "\n", encoding="utf-8")
        try:
            final = su.install_package(prepared.path, self.root, prepared.offer, reason, prepared.sha256)
        except BaseException:
            if before is None:
                pending.unlink(missing_ok=True)
            else:
                pending.write_bytes(before)
            raise
        if prepared.path.parent == self.root / "downloads":  # a package picked by hand from another folder is the person's file: it stays
            try:
                prepared.path.unlink()
            except OSError:
                pass
        return final

    def rollback(self) -> str:
        return su.rollback(self.root)

    def history(self) -> list[dict]:
        return su.read_history(self.root)

    def current(self) -> str | None:
        return su.current_version(self.root)

    def _note(self, **entry) -> None:
        try:
            su._history(self.root, app=self.app, **entry)
        except OSError:
            pass  # a history that cannot be written must not stop a check


def mark_started(root: str | Path) -> bool:
    """For the program to call once its window is up: clears the pending first start of a new release. Returns True when one was pending."""
    path = Path(root) / PENDING_FILE
    if not path.is_file():
        return False
    try:
        path.unlink()
    except OSError:
        return False
    su.finish_first_start(root, True)
    return True


def pending_first_start(root: str | Path) -> str | None:
    path = Path(root) / PENDING_FILE
    try:
        text = path.read_text(encoding="utf-8").strip()
    except OSError:
        return None
    return text or None
