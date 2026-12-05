#!/usr/bin/env python3
"""Generate the half-size Mini PCIe card-edge footprint.

Dimensions from the PCI Express Mini Card Electromechanical Spec r1.2:
  Fig 2-4  Half-Mini card: 30.00 x 26.80, shoulder 25.70 wide / 3.20 min deep,
           R0.80 max, 2x dia 2.60 holes at +/-12.10 (24.20), 23.90 from edge.
  Fig 2-5  Contacts 0.60 +/-0.05 wide, 2.55 +/-0.05 long, 0.80 pitch per side,
           key 1.50 +/-0.10 wide, 4.00 +/-0.10 deep, full radius, key centre
           (datum C) 3.85 from card centre toward pin 1. Pin 17 is 1.65 and
           pin 18 is 2.05 from datum C. Odd pins top side, even pins bottom.
  Fig 2-6  Card thickness 1.00 +/-0.10, 45 deg edge bevel.
  Fig 2-8  Keep-outs: top components >= 4.20 from edge, bottom >= 5.10,
           5.80 x 5.80 component + routing keep-out (all layers) at the holes.

Origin: card centre line on the insertion edge. The card extends toward -Y.
The board outline itself is drawn on Edge.Cuts by gen_pcb.py; this footprint
carries the contacts, holes and courtyards that enforce the keep-outs.
"""
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "lib/MiniPCIe.pretty/MiniPCIe_Half_Card_Edge.kicad_mod"

PAD_W, PAD_L, PAD_EDGE = 0.60, 2.55, 0.15   # pad starts 0.15 from the edge (spec: 0.25 max)
HOLE_X, HOLE_Y, HOLE_D, HOLE_PAD = 12.10, -23.90, 2.60, 4.20
KEY_X = -3.85


def pin_x(n):
    return -11.8 + 0.4 * (n - 1) if n <= 16 else -2.2 + 0.4 * (n - 17)


def f(v):
    return f"{v:.4f}".rstrip("0").rstrip(".")


def rect(x1, y1, x2, y2, layer, w=0.05):
    return (f'\t(fp_rect (start {f(x1)} {f(y1)}) (end {f(x2)} {f(y2)})'
            f' (stroke (width {w}) (type solid)) (fill no) (layer "{layer}"))')


def poly(pts, layer, w=0.05):
    xy = " ".join(f"(xy {f(x)} {f(y)})" for x, y in pts)
    return f'\t(fp_poly (pts {xy}) (stroke (width {w}) (type solid)) (fill no) (layer "{layer}"))'


def text(kind, val, x, y, layer, hide=False, size=1.0):
    return (f'\t(property "{kind}" "{val}" (at {f(x)} {f(y)} 0) (layer "{layer}")'
            f'{" (hide yes)" if hide else ""} (effects (font (size {size} {size}) (thickness 0.15))))')


def build():
    L = ['(footprint "MiniPCIe_Half_Card_Edge" (version 20240108) (generator "gen_footprint.py")',
         '\t(layer "F.Cu")',
         '\t(descr "PCI Express Mini Card, half size (30x26.8mm), card-edge contacts, '
         'mounting holes and keep-out courtyards. Per PCIe Mini CEM r1.2 fig 2-4/2-5/2-8. '
         'Odd pins top, even pins bottom. Order with hard gold fingers and 45 deg bevel, 1.0mm board.")',
         '\t(tags "mini pcie card edge half gold finger")',
         text("Reference", "REF**", 0, -6.0, "F.SilkS", hide=True),
         text("Value", "MiniPCIe_Half_Card_Edge", 0, -13.4, "F.Fab"),
         text("Footprint", "", 0, 0, "F.Fab", hide=True),
         text("Datasheet", "", 0, 0, "F.Fab", hide=True),
         text("Description", "", 0, 0, "F.Fab", hide=True),
         '\t(attr smd board_only)']

    yc = -(PAD_EDGE + PAD_L / 2)
    for n in range(1, 53):
        layers = '"F.Cu" "F.Mask"' if n % 2 else '"B.Cu" "B.Mask"'
        L.append(f'\t(pad "{n}" smd rect (at {f(pin_x(n))} {f(yc)}) (size {PAD_W} {PAD_L})'
                 f' (layers {layers}) (solder_mask_margin 0.05))')
    for sx in (-1, 1):
        L.append(f'\t(pad "MP" thru_hole circle (at {f(sx * HOLE_X)} {f(HOLE_Y)}) (size {HOLE_PAD} {HOLE_PAD})'
                 f' (drill {HOLE_D}) (layers "*.Cu" "*.Mask"))')

    # Fab: full card outline + key for reference
    L.append(poly([(-12.85, 0), (KEY_X - 0.75, 0), (KEY_X - 0.75, -3.25), (KEY_X + 0.75, -3.25),
                   (KEY_X + 0.75, 0), (12.85, 0), (12.85, -3.2), (15, -3.2), (15, -26.8),
                   (-15, -26.8), (-15, -3.2), (-12.85, -3.2)], "F.Fab", 0.1))
    L.append('\t(fp_text user "Odd pins TOP" (at 6 -6.2 0) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))))')
    L.append('\t(fp_text user "Even pins BOTTOM" (at 6 -6.2 0) (layer "B.Fab") (effects (font (size 0.8 0.8) (thickness 0.12)) (justify mirror)))')
    L.append(f'\t(fp_text user "1" (at {f(pin_x(1))} -3.4 0) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.12))))')
    L.append(f'\t(fp_text user "51" (at {f(pin_x(51))} -3.4 0) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.12))))')
    L.append(f'\t(fp_text user "2" (at {f(pin_x(2))} -3.4 0) (layer "B.SilkS") (effects (font (size 0.8 0.8) (thickness 0.12)) (justify mirror)))')
    L.append(f'\t(fp_text user "52" (at {f(pin_x(52))} -3.4 0) (layer "B.SilkS") (effects (font (size 0.8 0.8) (thickness 0.12)) (justify mirror)))')

    # Courtyards enforce the spec keep-outs via DRC courtyard-overlap checks:
    # connector zone (top 4.20, bottom 5.10 from the edge) and 5.80 squares at the holes.
    for layer, depth in (("F.CrtYd", 4.20), ("B.CrtYd", 5.10)):
        L.append(rect(-12.85, 0, 12.85, -depth, layer))
        for sx in (-1, 1):
            x0 = sx * 15.0
            L.append(rect(x0, -26.8, x0 - sx * 5.8, -26.8 + 5.8, layer))
    L.append(")")
    OUT.write_text("\n".join(L) + "\n")
    print(f"wrote {OUT}")


if __name__ == "__main__":
    build()
