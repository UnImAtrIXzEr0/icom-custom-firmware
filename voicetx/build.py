#!/usr/bin/env python3
"""Build patches/705E141_20261204v17_voicetx1.json (v17 + voice-TX profile).

    python3 voicetx/build.py <official 705E141.dat>

Needs arm-none-eabi binutils. Assembles cave.S/sites.S, checks every patch site still
holds the expected v17 bytes (so a rebase onto a newer SQ6EMM release fails loudly), appends
the ops to the v17 patch and records the resulting MD5s.
"""
import json
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT))
import icom_patch  # noqa: E402
from ic_rza1_repack import repack  # noqa: E402

BASE_PATCH = ROOT / "patches" / "705E141_20261204v17.json"
OUT_PATCH = ROOT / "patches" / "705E141_20261204v17_voicetx1.json"

# (address, section, bytes that must be there in v17 before patching; None = must be zero)
SITES = [
    (0x20373700, "cave", None),
    (0x20373d7a, "s_clk", "204bd3f88c3e012b2ad1"),
    (0x20373d8a, "s_mode", "94f80024019b002a03f4f873"
                           "0cbf4ff48872702293421fd1"),
    (0x2037cd72, "s_cnt", "052f"),
    (0x2037ce6c, "s_flag", "85f80034"),
    (0x2037cf84, "s_lit1", "2ceb3720"),
    (0x2037cfa8, "s_lit2", "acea3720"),
]


def sh(*a):
    subprocess.run(a, check=True)


def main(argv):
    if len(argv) != 2:
        print(__doc__.strip().splitlines()[2])
        return 2
    base = json.loads(BASE_PATCH.read_text())
    raw = open(argv[1], "rb").read()
    if icom_patch.md5(raw) != base["input"]["md5"]:
        print("ERROR: not the official 705E141.dat")
        return 1
    stock, boot = icom_patch.extract(raw)
    v17 = icom_patch.apply_ops(stock, base)
    load = base["load_address"]

    with tempfile.TemporaryDirectory() as t:
        t = Path(t)
        for s in ("cave", "sites"):
            sh("arm-none-eabi-as", "-mcpu=cortex-a9", "-mthumb", str(HERE / (s + ".S")), "-o", str(t / (s + ".o")))
        sh("arm-none-eabi-ld", "-T", str(HERE / "voicetx.ld"), str(t / "cave.o"), str(t / "sites.o"), "-o", str(t / "vt.elf"))
        ops = []
        for at, sec, expect in SITES:
            sh("arm-none-eabi-objcopy", "-O", "binary", "-j", "." + sec, str(t / "vt.elf"), str(t / (sec + ".bin")))
            new = (t / (sec + ".bin")).read_bytes()
            cur = v17[at - load:at - load + len(new)]
            want = bytes(len(new)) if expect is None else bytes.fromhex(expect)
            if cur != want:
                print("ERROR: %s @ %#x is %s, expected %s" % (sec, at, cur.hex(), want.hex()))
                return 1
            ops.append({"at": hex(at), "hex": new.hex()})

    out = dict(base)
    out["name"] = "705E141_20261204v17_voicetx1"
    out["description"] = ("IC-705 E 1.41 custom firmware 20261204v17 + voice-TX profile for the "
                          "FDV/M17 apps (test build, not hardware-tested)")
    out["ops"] = base["ops"] + ops
    image = icom_patch.apply_ops(stock, out)
    new_boot = icom_patch.apply_ops(boot, base["bootstrap"]) if "bootstrap" in base else None
    dat = repack(raw, image, new_bootstrap=new_boot)
    out["output"] = {"md5": icom_patch.md5(dat), "main_md5": icom_patch.md5(image)}
    OUT_PATCH.write_text(json.dumps(out, separators=(",", ":")))
    print("wrote", OUT_PATCH.name, out["output"])
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv))
