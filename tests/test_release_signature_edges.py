# =============================================================================
# URTC-FLASHER - tests/test_release_signature_edges.py
# Copyright (C) 2026 JuanenRac (Electro Hobby 3D) <electrohobby3d@gmail.com>
# GPL-3.0-or-later - see LICENSE
# =============================================================================
"""The Ed25519 verifier fails closed: wrong lengths, a scalar that is not reduced, points that are not on the curve, a flipped bit anywhere and a
different message are all refused. The random choices come from a generator with a fixed seed."""
import random

import pytest

import flasher_release_signature as sig

# RFC 8032 section 7.1, test 2 (one-byte message).
PUBLIC = bytes.fromhex("3d4017c3e843895a92b70aa74d1b7ebc9c982ccf2ec4968cc0cd55f12af4660c")
MESSAGE = bytes.fromhex("72")
SIGNATURE = bytes.fromhex(
    "92a009a9f0d4cab8720e820b5f642540a2b27b5416503f8fb3762223ebdb69da085ac1e43e15996e458f3613d0f11d8c387b2eaeb4302aeeb00d291612bb0c00")
Q = 2**252 + 27742317777372353535851937790883648493


def test_the_vector_of_the_standard_verifies():
    assert sig.ed25519_verify(PUBLIC, MESSAGE, SIGNATURE)


@pytest.mark.parametrize("length", [0, 1, 31, 33, 64])
def test_a_key_that_is_not_32_bytes_is_refused(length):
    assert not sig.ed25519_verify(bytes(length), MESSAGE, SIGNATURE)


@pytest.mark.parametrize("length", [0, 1, 63, 65, 128])
def test_a_signature_that_is_not_64_bytes_is_refused(length):
    assert not sig.ed25519_verify(PUBLIC, MESSAGE, bytes(length))


def test_every_prefix_of_the_signature_is_refused():
    for cut in range(0, 64):
        assert not sig.ed25519_verify(PUBLIC, MESSAGE, SIGNATURE[:cut])


def test_a_scalar_that_is_not_reduced_is_refused_even_if_it_is_congruent():
    s = int.from_bytes(SIGNATURE[32:], "little")
    assert s < Q
    malleable = SIGNATURE[:32] + (s + Q).to_bytes(32, "little")
    assert not sig.ed25519_verify(PUBLIC, MESSAGE, malleable)
    assert not sig.ed25519_verify(PUBLIC, MESSAGE, SIGNATURE[:32] + b"\xff" * 32)


def test_a_different_message_is_refused():
    for message in (b"", b"\x73", MESSAGE + b"\x00", b"\x00" + MESSAGE):
        assert not sig.ed25519_verify(PUBLIC, message, SIGNATURE)


def test_a_key_or_a_commitment_that_is_not_a_point_of_the_curve_is_refused():
    p = 2**255 - 19
    not_reduced = (p + 1).to_bytes(32, "little")
    assert not sig.ed25519_verify(not_reduced, MESSAGE, SIGNATURE)
    assert not sig.ed25519_verify(PUBLIC, MESSAGE, not_reduced + SIGNATURE[32:])
    assert not sig.ed25519_verify(b"\xff" * 32, MESSAGE, SIGNATURE)


def test_the_identity_key_with_a_zero_signature_is_refused():
    identity = (1).to_bytes(32, "little")
    assert not sig.ed25519_verify(identity, MESSAGE, bytes(64))
    assert not sig.ed25519_verify(bytes(32), MESSAGE, bytes(64))


def test_a_flipped_bit_anywhere_is_refused():
    rng = random.Random(20260101)
    for bit in sorted(rng.sample(range(512), 24)):
        tampered = bytearray(SIGNATURE)
        tampered[bit // 8] ^= 1 << (bit % 8)
        assert not sig.ed25519_verify(PUBLIC, MESSAGE, bytes(tampered)), bit
    for bit in sorted(rng.sample(range(256), 12)):
        key = bytearray(PUBLIC)
        key[bit // 8] ^= 1 << (bit % 8)
        assert not sig.ed25519_verify(bytes(key), MESSAGE, SIGNATURE), bit


def test_random_bytes_are_never_a_valid_signature():
    rng = random.Random(7)
    for _ in range(20):
        assert not sig.ed25519_verify(rng.randbytes(32), rng.randbytes(rng.randint(0, 40)), rng.randbytes(64))


def test_it_agrees_with_the_library_on_signatures_made_with_a_fixed_seed():
    primitives = pytest.importorskip("cryptography.hazmat.primitives.asymmetric.ed25519")
    from cryptography.hazmat.primitives import serialization
    rng = random.Random(99)
    for _ in range(4):
        key = primitives.Ed25519PrivateKey.from_private_bytes(rng.randbytes(32))
        public = key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
        message = rng.randbytes(rng.randint(0, 300))
        signature = key.sign(message)
        assert sig.ed25519_verify(public, message, signature)
        assert not sig.ed25519_verify(public, message + b"!", signature)
