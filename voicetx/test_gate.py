#!/usr/bin/env python3
"""Emulate the patched ICAP TX gate and arming code (needs: pip install unicorn).

    python3 voicetx/test_gate.py <official 705E141.dat>

Runs FUN_20373d38 (TX gate) for every profile / mode / DATA MOD / clock combination on
the v17 image and on the voicetx1 image, fails if profiles 0 (beacons) and 1 (APRS)
behave differently, and prints the timing the arming code picks per app name.
"""
import json
import struct
import sys
from pathlib import Path

from unicorn import Uc, UC_ARCH_ARM, UC_MODE_THUMB
from unicorn.arm_const import UC_ARM_REG_SP, UC_ARM_REG_LR, UC_ARM_REG_R0, UC_ARM_REG_R3, UC_ARM_REG_R5, UC_ARM_REG_R7

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import icom_patch  # noqa: E402

LOAD = 0x20005000
ST = 0x2037ED80          # ICAP loader state
MODE = 0x203E2100        # +0x2f mode<<4, +0x30 DATA bit
SET = 0x203EAA00         # +0xc9 DATA MOD (3 = WLAN)
CLK = 0x204E7000         # +0xe8c minute clock locked
RET = 0x20600000


def emu(img):
    u = Uc(UC_ARCH_ARM, UC_MODE_THUMB)
    u.mem_map(0x20000000, 0x00800000)
    u.mem_write(LOAD, img)
    u.mem_write(0x201F84EC, b"\x00\x20\x70\x47")      # stub of an external check: return 0
    u.mem_write(RET, b"\xfe\xe7")
    u.reg_write(UC_ARM_REG_SP, 0x20700000)
    u.reg_write(UC_ARM_REG_LR, RET | 1)
    return u


def gate(img, profile, mode, data, datamod, clock):
    u = emu(img)
    for a, v in ((ST + 0x234, 3), (ST + 0x228, 1), (ST + 0x238, 0), (CLK + 0xe8c, clock)):
        u.mem_write(a, struct.pack("<I", v))
    for a, v in ((ST + 0x400, profile), (MODE + 0x2f, mode << 4), (MODE + 0x30, data), (SET + 0xc9, datamod)):
        u.mem_write(a, bytes([v]))
    u.emu_start(0x20373d38 | 1, RET, count=2000)
    return u.reg_read(UC_ARM_REG_R0)


def arm(img, name):
    u = emu(img)
    buf = 0x20650000
    s = b"\\" + name.encode() + b"\x00"
    u.mem_write(buf, s)
    u.reg_write(UC_ARM_REG_R3, buf)
    u.reg_write(UC_ARM_REG_R0, buf + len(s) - 1)
    u.emu_start(0x2037cd38 | 1, 0x2037cd76, count=500)           # name -> table index
    idx = u.reg_read(UC_ARM_REG_R7)
    u.reg_write(UC_ARM_REG_R5, ST)
    u.reg_write(UC_ARM_REG_R3, 0)
    if img[0x2037ce6c - LOAD:0x2037ce6e - LOAD] != b"\x85\xf8":    # patched: bl vt_flag
        u.reg_write(UC_ARM_REG_LR, RET | 1)
        u.emu_start(0x20373750 | 1, RET, count=50)
    else:
        u.mem_write(ST + 0x400, b"\x00")
    u.emu_start(0x2037ceba | 1, 0x2037cee4, count=50)             # timing from the table
    rd = lambda a: struct.unpack("<I", u.mem_read(a, 4))[0]
    return idx, u.mem_read(ST + 0x400, 1)[0], rd(ST + 0x3e0), rd(ST + 0x3e4), rd(ST + 0x3dc)


def main(argv):
    raw = open(argv[1], "rb").read()
    stock, _ = icom_patch.extract(raw)
    v17 = icom_patch.apply_ops(stock, json.loads((ROOT / "patches/705E141_20261204v17.json").read_text()))
    vt = icom_patch.apply_ops(stock, json.loads((ROOT / "patches/705E141_20261204v17_voicetx1.json").read_text()))
    bad = 0
    print("gate: 0 = TX allowed, 7 = wrong mode, 10 = clock not locked")
    for prof in (0, 1, 2):
        for mode, mname in ((1, "USB"), (7, "FM")):
            for data in (0, 1):
                for dm in (3, 0):
                    for clk in (1, 0):
                        r = gate(vt, prof, mode, data, dm, clk)
                        if prof < 2:
                            r0 = gate(v17, prof, mode, data, dm, clk)
                            bad += r != r0
                        print(" profile %d %-5s DATAMOD=%-5s clock=%d -> %d"
                              % (prof, mname + ("-D" if data else ""), "WLAN" if dm == 3 else "other", clk, r))
    for n in ("FT8", "Q65", "JT4", "PI4", "WSPR", "FDV", "M17", "CAP"):
        a, b = arm(v17, n), arm(vt, n)
        print(" %-4s v17 %s  voicetx1 idx=%d profile=%d period=%dms offset=%dms txmax=%dms" % ((n, a[2:]) + b))
        if n not in ("FDV", "M17"):
            bad += a[2:] != b[2:]
    print("differences to v17 outside the voice profile:", bad)
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
