#!/usr/bin/env python3
"""Recreate halium-overlay/vendor/bin/vndservicemanager from the stock HyperOS file.

vndservicemanager quits at startup if SELinux is not active, and it never is on
Ubuntu Touch. The checks are in the Access constructor (Android 11 source,
frameworks/native/cmds/servicemanager/Access.cpp):

    CHECK(selinux_status_open(true /*fallback*/) >= 0);
    CHECK(getcon(&mThisProcessContext) == 0);

This replaces the "if it failed, quit" instruction after each call with a nop.

The stock file is /bin/vndservicemanager in the vendor partition, which is part of
super.img in the fastboot ROM. Do not copy it from a running Ubuntu Touch: the
patched file is mounted over it there.

Usage: patch-vndservicemanager.py <stock file> <output file>
"""
import hashlib
import os
import sys

# HyperOS OS2.0.15.0.UMZRUXM
STOCK_SHA256 = "a6ad7a43eb91a5cd87e511f609a3671537eff7e39cfb5bd148f716b0779f9b4d"

NOP = bytes.fromhex("1f2003d5")
PATCHES = [
    # offset, original instruction, meaning
    (0x50A4, bytes.fromhex("8001f837"), "tbnz w0, #31 (selinux_status_open() < 0)"),
    (0x50B0, bytes.fromhex("c0030035"), "cbnz w0 (getcon() != 0)"),
]


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    source, output = sys.argv[1:]

    with open(source, "rb") as f:
        data = bytearray(f.read())

    sha256 = hashlib.sha256(data).hexdigest()
    if sha256 != STOCK_SHA256:
        sys.exit(
            f"{source}: not the file from HyperOS OS2.0.15.0.UMZRUXM\n"
            f"  expected SHA-256 {STOCK_SHA256}\n"
            f"  actual SHA-256   {sha256}\n"
            "For another version, find both instructions with a disassembler, then update "
            "STOCK_SHA256 and PATCHES."
        )

    for offset, original, meaning in PATCHES:
        found = bytes(data[offset:offset + 4])
        if found != original:
            sys.exit(f"{offset:#x}: expected {original.hex()}, found {found.hex()}")
        data[offset:offset + 4] = NOP
        print(f"{offset:#x}: {meaning} -> nop")

    with open(output, "wb") as f:
        f.write(data)
    os.chmod(output, 0o755)
    print(f"Wrote {output}")


if __name__ == "__main__":
    main()
