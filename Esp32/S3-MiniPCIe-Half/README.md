# ESP32-S3 Half-Mini PCIe Card

An ESP32-S3 chip-down design on a **half-size PCI Express Mini Card** (30 × 26.8 mm),
with a **U.FL** antenna connector. The host talks to it over the Mini PCIe connector's
native USB pins. The card's PCIe lanes are not used.

![top](docs/render_top.png) ![bottom](docs/render_bottom.png)

## Status (rev A)

| Item | State |
|---|---|
| Schematic | Done; ERC clean except one expected warning (see below) |
| Footprint for the card edge | Done, built from PCIe Mini CEM r1.2 fig. 2-4/2-5/2-6/2-8 |
| Board outline, stack-up, keep-outs | Done |
| Placement | Done (all parts on top, test pads on bottom) |
| Routing | **RF feed only** (LNA_IN → pi-match → U.FL). GND/3V3 planes and stitching/decoupling vias are in. **60 connections are still unrouted.** |
| DRC | 0 violations; schematic ↔ PCB parity clean; only the 60 unrouted connections remain |
| RF match values | **Not tuned.** Ships as 0 Ω series + DNP shunts |

## Key choices

- **U1 ESP32-S3FH4R2**: 4 MB flash and 2 MB PSRAM in the package, so there is no external
  flash and no flash routing on a small card. VDD_SPI is 3.3 V, so GPIO45 must stay low
  (it's left NC and has an internal pull-down).
- **Power** comes only from 3.3Vaux (pins 2, 24, 39, 41, 52), which the spec allows
  1.1 A normal / 2.75 A peak. The +1.5 V pins are unused.
- **Native USB** (GPIO19/20) goes to USB_D−/D+ (pins 36/38). Flashing and the console work
  over USB-Serial/JTAG with no bridge chip, and auto-download works over USB.
- **PERST#** drives CHIP_PU through R2 (0 Ω), so the host can reset the ESP32. Remove R2
  if the host holds PERST# low.
- **Stack-up**: 4 layers, **1.0 mm** (the spec says 1.00 ± 0.10). L1 is signals + RF,
  L2 is solid GND, L3 is +3V3, L4 is signals + test pads.

## Edge pinout

| Pin | Spec name | Card net | ESP32-S3 |
|---|---|---|---|
| 1 | WAKE# | WAKE_N | GPIO21 |
| 3 / 5 | COEX1 / COEX2 | UART_TX / UART_RX | U0TXD (GPIO43) / U0RXD (GPIO44) |
| 8, 10, 12, 14, 16 | UIM_PWR, DATA, CLK, RESET, VPP | IO4..IO7, IO15 | GPIO4, 5, 6, 7, 15 |
| 17 / 19 | Reserved (UIM_C8 / C4) | IO16 / IO17 | GPIO16 / GPIO17 |
| 20 | W_DISABLE# | W_DISABLE_N | GPIO18 |
| 22 | PERST# | PERST_N → R2 → CHIP_PU | CHIP_PU |
| 30 / 32 | SMB_CLK / SMB_DATA | I2C_SCL / I2C_SDA | GPIO9 / GPIO8 |
| 36 / 38 | USB_D− / USB_D+ | USB_DN / USB_DP | GPIO19 / GPIO20 |
| 42 / 44 / 46 | LED_WWAN# / WLAN# / WPAN# | LED_*_N | GPIO1 / GPIO2 / GPIO42 |
| 45, 47, 49, 51 | Reserved | IO10..IO13 | GPIO10..13 |
| 2, 24, 39, 41, 52 | 3.3Vaux | +3V3 | |
| 4, 9, 15, 18, 21, 26, 27, 29, 34, 35, 37, 40, 43, 50 | GND | GND | |
| 6, 28, 48 | +1.5V | NC | |
| 7, 11, 13, 23, 25, 31, 33 | CLKREQ#, REFCLK, PERn/p, PETn/p | NC | |

On the card: a status LED on GPIO48 (D1). Test pads on the bottom: TP1 GPIO0/BOOT,
TP2 CHIP_PU, TP3 TX, TP4 RX, TP5 3V3, TP6 GND.

> In a laptop slot, only USB, power, the LED pins and (often) SMBus/W_DISABLE#/PERST# are
> wired. The UIM and reserved pins are meant for a custom carrier board.

## Files

```
S3-MiniPCIe-Half.kicad_pro / .kicad_sch / .kicad_pcb / .kicad_dru
lib/MiniPCIe.pretty/MiniPCIe_Half_Card_Edge.kicad_mod   card-edge fingers, holes, keep-out courtyards
tools/design.py          parts, values, pin -> net map (single source of truth)
tools/gen_footprint.py   card-edge footprint from spec dimensions
tools/gen_schematic.py   design.py -> .kicad_sch
tools/gen_pcb.py         netlist -> placed board, outline, planes, RF route
tools/build.sh           regenerate everything + ERC + DRC (reports in build/)
docs/design-chat.md      the Claude Code conversation that produced this design
```

**Warning:** `tools/build.sh` overwrites the .kicad_sch and .kicad_pcb. When you start
routing or editing by hand in KiCad, treat the KiCad files as the master copy and stop
regenerating them.

## Still to do

1. **Route the remaining 60 connections** in KiCad, mainly the edge fingers to U1, the
   3V3 fingers to the C1–C3 plane taps, the crystal and the LED. Keep USB_DP/DN as a
   short, matched pair (full-speed only, 12 Mbit/s).
2. **Check the CPWG width** with your fab's calculator for the real stack-up. It's set to
   0.16 mm track / 0.20 mm gap over L2 GND (netclass `RF_50R`), sized for roughly 0.1 mm
   prepreg (JLC 3313).
3. **Tune the pi-match** (C14 / R5 / C15) on a VNA with the antenna and cable you'll
   actually use. Tune the crystal load caps C12/C13 so the clock is 40.000 MHz. R4 can
   take a 24 nH inductor if 2.4 GHz harmonics show up.
4. **Check the card fit** before ordering: print the board 1:1 and try it in a real
   socket. Check the key at 3.85 mm off centre toward pin 1, odd pins on top, and the
   Ø2.6 holes at ±12.1 / 23.9 mm.
5. **Fab notes**: 1.0 mm, 4 layers, **hard gold fingers with a 45° bevel** (spec fig. 2-6),
   ENIG elsewhere. Component height is ≤ 1.35 mm on the top side (the U.FL is 1.25 mm).

## Known warnings

- ERC `pin_to_pin`: the KiCad Mini PCIe symbol types UIM_PWR/UIM_VPP as power outputs.
  On this card they're plain GPIOs, so the warning is expected.
