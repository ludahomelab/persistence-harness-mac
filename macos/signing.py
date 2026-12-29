"""Signatures over the curve P-256 for app/push.py, by macOS's own openssl program (LibreSSL).

A key is kept as this: the letters ECS2, the length 32, then x, y and the private number, 32 bytes
each. That is how Windows writes it, so app/push.py reads it as it always did."""

import re
import struct
import subprocess

OPENSSL = "/usr/bin/openssl"
HEAD = struct.pack("<4sI", b"ECS2", 32)


def _run(*words: str, given: bytes = b"") -> bytes:
    done = subprocess.run([OPENSSL, *words], input=given, capture_output=True, timeout=20, check=False)
    if done.returncode:
        raise OSError(f"openssl could not do {words[0]}")
    return done.stdout


def new() -> bytes:
    return kept(_run("ecparam", "-name", "prime256v1", "-genkey", "-noout", "-outform", "DER"))


def kept(der: bytes) -> bytes:
    """A private number that begins with zeros can be written shorter: about one key in 256."""
    begun = re.match(rb"\x30.\x02\x01\x01\x04([\x01-\x20])", der, re.S)
    private = der[begun.end() : begun.end() + begun[1][0]] if begun else b""
    public = re.search(rb"\x03\x42\x00\x04(.{64})", der[len(private) :], re.S)
    if not private or not public:
        raise OSError("openssl made a key of another form")
    return HEAD + public[1] + private.rjust(32, b"\0")


def _der(blob: bytes) -> bytes:
    """The key as RFC 5915 writes it."""
    if not blob.startswith(HEAD) or len(blob) != len(HEAD) + 96:
        raise OSError("this is no key of this program")
    public, private = blob[8:72], blob[72:]
    curve = bytes.fromhex("a00a06082a8648ce3d030107")
    inside = b"\x02\x01\x01\x04\x20" + private + curve + b"\xa1\x44\x03\x42\x00\x04" + public
    return b"\x30" + bytes([len(inside)]) + inside


def _number(der: bytes, at: int) -> tuple[bytes, int]:
    size = der[at + 1]
    return der[at + 2 : at + 2 + size].lstrip(b"\0").rjust(32, b"\0"), at + 2 + size


def sign(blob: bytes, digest: bytes) -> bytes:
    """r and s, 32 bytes each. The key goes to openssl through a pipe, never onto the disk."""
    import os

    reader, writer = os.pipe()
    try:
        os.write(writer, _der(blob))
        os.close(writer)
        writer = -1
        done = subprocess.run(
            # (the form of the key first: LibreSSL reads the key as soon as it is named)
            [OPENSSL, "pkeyutl", "-sign", "-keyform", "DER", "-inkey", f"/dev/fd/{reader}"],
            input=digest, capture_output=True, timeout=20, pass_fds=(reader,), check=False,
        )  # fmt: skip
    finally:
        os.close(reader)
        if writer >= 0:
            os.close(writer)
    if done.returncode:
        raise OSError(f"openssl could not sign: {done.stderr[-200:]!r}")
    r, at = _number(done.stdout, 2)
    s, _ = _number(done.stdout, at)
    return r + s
