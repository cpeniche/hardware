#!/usr/bin/env python3
"""Generate the KiCad schematic from design.py.

Each pin end gets a net label (or a no-connect flag), so connectivity comes
straight from design.PARTS. Symbols are copied from the stock KiCad libraries
into the schematic's lib_symbols block.
"""
import re
import sys
import uuid
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import design  # noqa: E402

SYMDIR = Path("/usr/share/kicad/symbols")
OUT = Path(__file__).resolve().parent.parent / f"{design.PROJECT}.kicad_sch"
ROOT_UUID = str(uuid.uuid5(uuid.NAMESPACE_URL, design.PROJECT + "/root"))


def uid(*key):
    return str(uuid.uuid5(uuid.NAMESPACE_URL, "/".join((design.PROJECT,) + key)))


_lib_cache = {}


def lib_symbol(lib_id):
    """Return (sexpr text renamed to lib_id, list of pins)."""
    lib, name = lib_id.split(":")
    if lib not in _lib_cache:
        _lib_cache[lib] = (SYMDIR / f"{lib}.kicad_sym").read_text()
    s = _lib_cache[lib]
    start = s.index(f'\n\t(symbol "{name}"')
    end = s.find('\n\t(symbol "', start + 10)
    if end < 0:
        end = s.rindex(")")
    blk = s[start:end].rstrip()
    if "(extends" in blk:
        raise SystemExit(f"{lib_id} uses extends; flatten not implemented")
    blk = blk.replace(f'(symbol "{name}"', f'(symbol "{lib_id}"', 1)
    pins = []
    for m in re.finditer(
            r'\(pin (\w+) (\w+)\s*\(at ([-\d.]+) ([-\d.]+) (\d+)\).*?\(name "([^"]*)".*?\(number "([^"]*)"',
            blk, re.S):
        pins.append(dict(num=m.group(7), name=m.group(6), x=float(m.group(3)),
                         y=float(m.group(4)), ang=int(m.group(5))))
    return blk, pins


# ---------------------------------------------------------------------------
# Placement on an A3 sheet (mm). Symbols are never rotated.
# ---------------------------------------------------------------------------
POS = {"U1": (215.9, 129.54), "J1": (88.9, 129.54)}
GROUPS = [
    ("RF match + antenna", 279.4, 63.5, ["C14", "R5", "C15", "J2"]),
    ("40 MHz crystal", 279.4, 109.22, ["R4", "Y1", "C12", "C13"]),
    ("3.3 V input + bulk", 279.4, 154.94, ["C1", "C2", "C3", "L1", "C4", "C5"]),
    ("Chip decoupling", 279.4, 200.66, ["C6", "C7", "C8", "C9", "C10"]),
    ("Reset / boot / LED", 279.4, 246.38, ["R1", "C11", "R2", "R3", "R6", "D1"]),
    ("Test pads (bottom side)", 38.1, 223.52, ["TP1", "TP2", "TP3", "TP4", "TP5", "TP6"]),
    ("Power flags", 38.1, 254.0, ["#FLG01", "#FLG02", "#FLG03", "#FLG04"]),
]
for _, gx, gy, refs in GROUPS:
    for i, r in enumerate(refs):
        POS[r] = (gx + i * 20.32, gy)

NOTES = [
    (38.1, 30.48, "ESP32-S3FH4R2 on a half-size PCI Express Mini Card (30 x 26.8 mm, 1.0 mm, 4 layers)"),
    (38.1, 35.56, "Host interface: native USB FS on USB_D+/D- (pins 38/36), 3.3Vaux power, UART on COEX1/2,"),
    (38.1, 40.64, "I2C on SMBus pins, spare GPIO on UIM / reserved pins, PERST# -> CHIP_PU. PCIe lanes and +1.5V unused."),
    (38.1, 45.72, "Antenna: U.FL (J2) via pi-match C14/R5/C15. Fit values after VNA tuning; 50 ohm CPWG on L1 over L2 GND."),
    (38.1, 50.8, "Strapping: GPIO0 pulled up (download mode via TP1 or USB-Serial/JTAG). GPIO45/46 left NC (internal pull-downs)."),
]


def fmt(v):
    return f"{v:.4f}".rstrip("0").rstrip(".")


def build():
    out = []
    lib_blocks = {}
    labels, ncs = [], []
    symbols = []

    for ref, p in design.PARTS.items():
        blk, pins = lib_symbol(p["lib_id"])
        lib_blocks[p["lib_id"]] = blk
        sx, sy = POS[ref]
        pinmap = p["pins"]
        known = {pp["num"] for pp in pins}
        missing = set(pinmap) - known
        if missing:
            raise SystemExit(f"{ref}: pins {missing} not in symbol {p['lib_id']}")
        seen = set()
        for pp in pins:
            if pp["num"] not in pinmap:
                raise SystemExit(f"{ref}: pin {pp['num']} ({pp['name']}) not assigned")
            px, py = sx + pp["x"], sy - pp["y"]
            key = (round(px, 3), round(py, 3))
            if key in seen:
                continue  # stacked pins share one label
            seen.add(key)
            net = pinmap[pp["num"]]
            if net is None:
                ncs.append((px, py, ref + pp["num"]))
            else:
                labels.append((net, px, py, (pp["ang"] + 180) % 360, ref + pp["num"]))

        is_power = p["lib_id"].startswith("power:")
        props = [("Reference", ref, sx + 2.54, sy - 2.54, is_power),
                 ("Value", p["value"], sx + 2.54, sy + 2.54, False),
                 ("Footprint", p["footprint"], sx, sy, True),
                 ("Datasheet", "", sx, sy, True)]
        for k, v in p["fields"].items():
            props.append((k, v, sx, sy, True))
        if p["lib_id"] == "Device:C" or p["lib_id"] == "Device:R" or p["lib_id"] == "Device:L":
            props[0] = ("Reference", ref, sx + 2.54, sy - 1.27, False)
            props[1] = ("Value", p["value"], sx + 2.54, sy + 1.27, False)
        dnp = "yes" if p["value"] == "DNP" else "no"
        lines = [f'\t(symbol (lib_id "{p["lib_id"]}") (at {fmt(sx)} {fmt(sy)} 0) (unit 1)',
                 f'\t\t(exclude_from_sim no) (in_bom {"no" if is_power or ref.startswith("TP") else "yes"}) (on_board {"no" if is_power else "yes"}) (dnp {dnp})',
                 f'\t\t(uuid "{uid("sym", ref)}")']
        for name, val, x, y, hide in props:
            val = val.replace('"', '\\"')
            just = "(justify left)" if name in ("Reference", "Value") else ""
            lines.append(f'\t\t(property "{name}" "{val}" (at {fmt(x)} {fmt(y)} 0)'
                         f' (effects (font (size 1.27 1.27)) {just} {"(hide yes)" if hide else ""}))')
        for pp in pins:
            lines.append(f'\t\t(pin "{pp["num"]}" (uuid "{uid("pin", ref, pp["num"])}"))')
        lines.append(f'\t\t(instances (project "{design.PROJECT}" (path "/{ROOT_UUID}"'
                     f' (reference "{ref}") (unit 1))))')
        lines.append("\t)")
        symbols.append("\n".join(lines))

    out.append("(kicad_sch (version 20231120) (generator \"eeschema\") (generator_version \"8.0\")")
    out.append(f'\t(uuid "{ROOT_UUID}")')
    out.append('\t(paper "A3")')
    out.append(f'\t(title_block (title "{design.TITLE}") (date "2026-12-04") (rev "{design.REV}")'
               ' (comment 1 "Generated by tools/gen_schematic.py from tools/design.py"))')
    out.append("\t(lib_symbols")
    for blk in lib_blocks.values():
        out.append(blk)
    out.append("\t)")
    for x, y, text in NOTES:
        out.append(f'\t(text "{text}" (exclude_from_sim no) (at {fmt(x)} {fmt(y)} 0)'
                   f' (effects (font (size 1.524 1.524)) (justify left)) (uuid "{uid("note", text)}"))')
    for title, gx, gy, _ in GROUPS:
        out.append(f'\t(text "{title}" (exclude_from_sim no) (at {fmt(gx - 5.08)} {fmt(gy - 15.24)} 0)'
                   f' (effects (font (size 2 2) (bold yes)) (justify left)) (uuid "{uid("grp", title)}"))')
    for net, x, y, ang, key in labels:
        just = {0: "left", 90: "left", 180: "right", 270: "right"}[ang]
        out.append(f'\t(label "{net}" (at {fmt(x)} {fmt(y)} {ang}) (fields_autoplaced yes)'
                   f' (effects (font (size 1.016 1.016)) (justify {just} bottom)) (uuid "{uid("lbl", key)}"))')
    for x, y, key in ncs:
        out.append(f'\t(no_connect (at {fmt(x)} {fmt(y)}) (uuid "{uid("nc", key)}"))')
    out.extend(symbols)
    out.append('\t(sheet_instances (path "/" (page "1")))')
    out.append(")")
    OUT.write_text("\n".join(out) + "\n")
    print(f"wrote {OUT} ({len(design.PARTS)} symbols, {len(labels)} labels, {len(ncs)} NC)")


if __name__ == "__main__":
    build()
