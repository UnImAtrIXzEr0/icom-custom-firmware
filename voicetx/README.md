# Voice-TX profile for ICAP apps (IC-705 E 1.41, on top of 20261204v17)

Test build `patches/705E141_20261204v17_voicetx1.json`: SQ6EMM's v17 patch plus 7 small
ops. **Not tested on hardware yet. First transmissions into a dummy load.**

## What changes

The ICAP loader arms TX per app from a fixed table (FT8, Q65, JT4, PI4, WSPR, else a 60 s
default). Each entry gives the slot period, slot offset and max TX length, and only USB-D
with DATA MOD = WLAN and a locked minute clock are accepted (APRS from the cold runtime
uses a separate FM-only flag).

This patch moves the table into an unused gap (0x20373700) and adds two entries:

| app | slot period | max TX | modes allowed | clock lock |
|-----|-------------|--------|---------------|------------|
| `FDV.APP` | 200 ms (keys within ~0.2 to 0.6 s) | 180 s (`txmax=` in the CFG can lower it) | FM, FM-D, USB-D (USB-D still needs DATA MOD = WLAN) | not needed |
| `M17.APP` | same | same | same | not needed |

Everything else behaves exactly like v17 (checked in an emulator: `test_gate.py`).

TX is still armed by `beacon=1` in the app's CFG (`Apps\FDV.CFG`, `Apps\M17.CFG`), and
the app still uses `icap_tx_begin()` / `icap_tx_write()` / `icap_tx_end()`. The loader's
guards stay: STOP ends TX, a change of frequency or mode ends TX, audio must start within
300 ms after keying, and TX cannot start while the radio is already transmitting.

## Patch sites

| address | was | now |
|---------|-----|-----|
| 0x20373700 | zero padding | new table + `vt_flag`, `vt_mode`, `vt_clk` (`cave.S`) |
| 0x20373d7a | clock-lock check | `bl vt_clk` |
| 0x20373d8a | mode check 0x110 / 0x70 | `bl vt_mode` |
| 0x2037cd72 | `cmp r7,#5` | `cmp r7,#7` (table length) |
| 0x2037ce6c | `strb r3,[r5,#0x400]` (=0) | `bl vt_flag` (2 for FDV/M17, else 0) |
| 0x2037cf84 / 0x2037cfa8 | table pointers | new table |

## Build and check

    python3 voicetx/build.py  <official 705E141.dat>   # needs arm-none-eabi binutils
    python3 voicetx/test_gate.py <official 705E141.dat> # needs: pip install unicorn
    python3 icom_patch.py patches/705E141_20261204v17_voicetx1.json 705E141.dat 705E_voicetx1.dat

`build.py` refuses to build if any patch site no longer holds the v17 bytes, so a rebase on
a newer SQ6EMM release fails loudly instead of producing a broken image.

## Open points

- Whether ICAP audio is modulated in FM-D the same way as in FM (APRS proves FM only).
- Handing the microphone PTT to the app (press PTT, app transmits) is the next step.
