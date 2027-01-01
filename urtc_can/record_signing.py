# =============================================================================
# URTC-COMMON - src/urtc_common/record_signing.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""Sign the records a program writes (a saved session, an update report) with a key that stays on this computer.

The programs already name a log or an image by its SHA-256, which shows that a record and its log belong together.
That does not show who wrote the record, nor that nobody rewrote both. A signature with a key that only this user holds
adds that: whoever has the public key of the user can check that the record was written by a program running with the
user's key and was not changed afterwards.

What it proves, and what it does not:

* it proves the record and the key belong together, and that the record was not edited after it was signed;
* it does not prove who the person behind the key is: the key is made on the first use, there is no authority above it.
  A reader decides to trust a public key (by its key id) the same way he trusts an SSH key.

The key is a 32-byte seed in a text file (hexadecimal), by default ``~/.urtc-keys/records_ed25519.key``, or the file
named by ``URTC_RECORD_KEY_FILE``. It is made the first time a record is signed and is never printed or logged. The
signature is Ed25519 (RFC 8032), standard library only; the browser program makes the same signature with WebCrypto.

The signed message is ``urtc-record/1`` + a line break + the kind + a line break + the payload, where the payload of a
saved session is ``log_file``, ``log_sha256`` and ``log_bytes`` one per line, and the one of an update report is its
``report_sha256``, and the one of an evidence record (``urtc-evidence/1``) is its ``evidence_sha256``: the digest already covers every other
field, so signing the digest signs the whole record.
"""
from __future__ import annotations

import hashlib
import os
import re
from collections.abc import Mapping
from pathlib import Path

from . import self_update as _su

ALGORITHM = "Ed25519"
KIND_SESSION = "session"
KIND_REPORT = "update-report"
KIND_EVIDENCE = "evidence"
KEY_ENV = "URTC_RECORD_KEY_FILE"
_PREFIX = "urtc-record/1"


class SigningError(Exception):
    """The key file cannot be read, or the key in it is not usable."""


def _clamp(seed: bytes) -> tuple[int, bytes]:
    digest = hashlib.sha512(seed).digest()
    scalar = int.from_bytes(digest[:32], "little")
    scalar &= (1 << 254) - 8
    scalar |= 1 << 254
    return scalar, digest[32:]


def _compress(point) -> bytes:
    x, y, z, _ = point
    inverse = pow(z, _su._P - 2, _su._P)
    x, y = x * inverse % _su._P, y * inverse % _su._P
    return (y | ((x & 1) << 255)).to_bytes(32, "little")


def public_key(seed: bytes) -> bytes:
    """The 32-byte public key of a 32-byte seed."""
    if len(seed) != 32:
        raise SigningError("the seed of a key has 32 bytes")
    return _compress(_su._mul(_clamp(seed)[0], _su.BASE_POINT))


def sign(seed: bytes, message: bytes) -> bytes:
    """The 64-byte Ed25519 signature of ``message`` (RFC 8032, pure)."""
    scalar, prefix = _clamp(seed)
    public = public_key(seed)
    r = int.from_bytes(hashlib.sha512(prefix + message).digest(), "little") % _su._Q
    r_bytes = _compress(_su._mul(r, _su.BASE_POINT))
    h = int.from_bytes(hashlib.sha512(r_bytes + public + message).digest(), "little") % _su._Q
    return r_bytes + ((r + h * scalar) % _su._Q).to_bytes(32, "little")


def key_id(public: bytes) -> str:
    """Sixteen hexadecimal digits that name a public key (the start of its SHA-256)."""
    return hashlib.sha256(public).hexdigest()[:16]


def default_key_path() -> Path:
    named = os.environ.get(KEY_ENV)
    return Path(named) if named else Path.home() / ".urtc-keys" / "records_ed25519.key"


def load_seed(path: str | Path | None = None, create: bool = True) -> bytes:
    """The seed in the key file; with ``create`` a new random one is written when the file is not there."""
    target = Path(path) if path is not None else default_key_path()
    if target.is_file():
        text = target.read_text(encoding="ascii", errors="replace").strip()
        try:
            seed = bytes.fromhex(text)
        except ValueError as exc:
            raise SigningError(f"{target.name}: the key file does not hold a hexadecimal seed") from exc
        if len(seed) != 32:
            raise SigningError(f"{target.name}: the seed must have 32 bytes")
        return seed
    if not create:
        raise SigningError(f"{target.name}: there is no key file")
    seed = os.urandom(32)
    target.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    descriptor = os.open(str(target), os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(descriptor, "w", encoding="ascii") as stream:
        stream.write(seed.hex() + "\n")
    return seed


def message(kind: str, payload: str) -> bytes:
    return f"{_PREFIX}\n{kind}\n{payload}".encode()


def session_payload(manifest: dict) -> str:
    return f"{manifest['log_file']}\n{manifest['log_sha256']}\n{manifest['log_bytes']}"


def report_payload(report: dict) -> str:
    return str(report.get("report_sha256", ""))


def make_signature(seed: bytes, kind: str, payload: str) -> dict:
    """The block that goes into a record: algorithm, key id, public key and signature (hexadecimal)."""
    public = public_key(seed)
    return {
        "algorithm": ALGORITHM,
        "key_id": key_id(public),
        "public_key": public.hex(),
        "signature": sign(seed, message(kind, payload)).hex(),
    }


def check_signature(block: object, kind: str, payload: str) -> bool:
    """True when ``block`` is a well-formed signature block that matches the payload (it says nothing about trusting the key)."""
    if not isinstance(block, dict) or block.get("algorithm") != ALGORITHM:
        return False
    try:
        public = bytes.fromhex(str(block["public_key"]))
        signature = bytes.fromhex(str(block["signature"]))
    except (KeyError, ValueError):
        return False
    if block.get("key_id") != key_id(public):
        return False
    return _su.ed25519_verify(public, message(kind, payload), signature)


def sign_session(manifest: dict, seed: bytes | None = None) -> dict:
    """A copy of a session record with its ``signature`` block."""
    body = {key: value for key, value in manifest.items() if key != "signature"}
    body["signature"] = make_signature(seed or load_seed(), KIND_SESSION, session_payload(body))
    return body


def verify_session(record: dict) -> bool:
    """True when the record carries a signature that matches its log name, hash and size."""
    try:
        return check_signature(record.get("signature"), KIND_SESSION, session_payload(record))
    except (KeyError, AttributeError):
        return False


def sign_report(report: dict, seed: bytes | None = None) -> dict:
    """A copy of an update report with its ``signature`` block (the report must carry ``report_sha256``)."""
    body = {key: value for key, value in report.items() if key != "signature"}
    body["signature"] = make_signature(seed or load_seed(), KIND_REPORT, report_payload(body))
    return body


def verify_report(report: dict) -> bool:
    try:
        return check_signature(report.get("signature"), KIND_REPORT, report_payload(report))
    except AttributeError:
        return False


def evidence_payload(record: dict) -> str:
    return str(record.get("evidence_sha256", ""))


def sign_evidence(record: dict, seed: bytes | None = None) -> dict:
    """A copy of an evidence record with its ``signature`` block.

    The record must be a valid ``urtc-evidence/1`` record whose digest matches (a record that is already wrong is never signed: the signature would
    vouch for it). The signature is not part of the digest, so a signed record keeps the digest it had.
    """
    from . import evidence

    body = {key: value for key, value in record.items() if key != "signature"}
    problems = evidence.verify(body)
    if problems:
        raise SigningError("the record is not valid and was not signed: " + "; ".join(problems[:3]))
    body["signature"] = make_signature(seed or load_seed(), KIND_EVIDENCE, evidence_payload(body))
    return body


def verify_evidence(record: dict, public: bytes | None = None) -> bool:
    """True when the record carries a signature that matches its digest AND the digest matches the record.

    With ``public`` (the 32-byte public key the reader trusts) the signature must also be made by that key; without it the check only shows that the
    record and the key inside the block belong together.
    """
    from . import evidence

    try:
        block = record.get("signature")
        if evidence.verify(record):
            return False
        if public is not None and (not isinstance(block, dict) or block.get("public_key") != public.hex()):
            return False
        return check_signature(block, KIND_EVIDENCE, evidence_payload(record))
    except AttributeError:
        return False


STATE_UNSIGNED = "unsigned"
STATE_VALID = "valid"
STATE_OTHER_KEY = "other_key"
STATE_INVALID = "invalid"
STATE_TRUSTED = "trusted"          # a good signature by a key of the trust store (the alias says whose)
STATE_UNKNOWN_KEY = "unknown_key"  # a good signature, but the key is not in the trust store
TRUST_KEY = "trusted_keys"         # the setting of a program that holds the store: {alias: public key in hexadecimal}
_ALIAS = re.compile(r"^[A-Za-z0-9][A-Za-z0-9 ._@-]{0,39}\Z")


def signing_settings(config: object) -> tuple[bool, str]:
    """(enabled, key file) for signing the evidence records a program writes, from its configuration.

    ``sign_evidence`` is on only when it is exactly ``true`` (a text, a number or anything else keeps it off); ``record_key_file`` names the file with the key
    seed (empty: the default of the family). The key is not read here."""
    if not isinstance(config, dict):
        return False, ""
    key_file = config.get("record_key_file")
    return config.get("sign_evidence") is True, key_file if isinstance(key_file, str) and key_file.strip() else ""


def trust_store_from_config(config: object) -> tuple[dict[str, bytes], list[str]]:
    """The trust store of a program: ``(aliases -> public keys, problems)`` from the ``trusted_keys`` object of its configuration.

    The store holds PUBLIC keys only, written in hexadecimal (64 digits), each under an alias of 1 to 40 characters (letters, digits, space and ``._@-``).
    An entry that is not like that is left out and named in the problems (a key that is left out is simply not trusted, which is the safe side); the
    problem says the alias, never the value. A private seed is also 32 bytes and cannot be told from a public key by looking: keep seeds in the key file."""
    problems: list[str] = []
    store: dict[str, bytes] = {}
    entries = config.get(TRUST_KEY) if isinstance(config, dict) else None
    if entries is None:
        return store, problems
    if not isinstance(entries, dict):
        return store, [f"{TRUST_KEY} must be an object of alias: public key"]
    for alias, value in entries.items():
        if not isinstance(alias, str) or not _ALIAS.match(alias):
            problems.append(f"{TRUST_KEY}: an alias must be 1 to 40 letters, digits, spaces or ._@- ({str(alias)[:20]!r} was left out)")
            continue
        try:
            store[alias] = parse_public_key(value if isinstance(value, str) else "")
        except SigningError:
            problems.append(f"{TRUST_KEY}: the key of {alias!r} is not 64 hexadecimal digits and was left out")
    return store, problems


def signer_alias(record: dict, trusted: Mapping[str, bytes] | None) -> str:
    """The alias (first in alphabetical order) of the trusted key that is written in the signature of ``record``, or an empty text.

    It only compares the key written in the block with the store; whether the signature is good is ``evidence_state``'s question."""
    block = record.get("signature") if isinstance(record, dict) else None
    if not trusted or not isinstance(block, dict) or not isinstance(block.get("public_key"), str):
        return ""
    for alias in sorted(trusted):
        if block["public_key"] == trusted[alias].hex():
            return alias
    return ""


def evidence_state(record: dict, public: bytes | None = None, trusted: Mapping[str, bytes] | None = None) -> str:
    """The state of the signature of a record.

    ``unsigned`` (no block), ``invalid``, and for a good signature: ``valid`` (no key to compare with), ``other_key`` (a ``public`` key was given and it is not
    that one) or, with a trust store, ``trusted`` (the key is in the store) / ``unknown_key`` (it is not). A ``public`` key given explicitly always wins over
    the store: the reader said exactly which key to believe."""
    if not isinstance(record, dict) or "signature" not in record:
        return STATE_UNSIGNED
    return classify_evidence(record, verify_evidence(record), public, trusted)


def classify_evidence(record: dict, good: bool, public: bytes | None = None, trusted: Mapping[str, bytes] | None = None) -> str:
    """``evidence_state`` when the (slow) check of the signature was already made: ``good`` is what ``verify_evidence(record)`` answered.

    A caller that shows the same record many times keeps ``good`` and asks again with another key or store at no cost."""
    if not isinstance(record, dict) or "signature" not in record:
        return STATE_UNSIGNED
    if not good:
        return STATE_INVALID
    if public is not None:
        block = record.get("signature")
        return STATE_VALID if isinstance(block, dict) and block.get("public_key") == public.hex() else STATE_OTHER_KEY
    if trusted:
        return STATE_TRUSTED if signer_alias(record, trusted) else STATE_UNKNOWN_KEY
    return STATE_VALID


def parse_public_key(text: str) -> bytes:
    """A public key written as 64 hexadecimal digits (spaces around it allowed); ``SigningError`` for anything else."""
    try:
        key = bytes.fromhex(text.strip())
    except ValueError as exc:
        raise SigningError("a public key is 64 hexadecimal digits") from exc
    if len(key) != 32:
        raise SigningError("a public key has 32 bytes")
    return key
