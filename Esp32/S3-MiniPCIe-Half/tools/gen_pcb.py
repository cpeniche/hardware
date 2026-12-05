#!/usr/bin/env python3
"""Build the PCB from the schematic netlist.

    kicad-cli sch export netlist --format kicadsexpr -o build/netlist.net S3-MiniPCIe-Half.kicad_sch
    python3 tools/gen_pcb.py build/netlist.net

Creates a 4-layer, 1.0 mm half-size Mini PCIe card: outline per spec, every
footprint placed, RF feed routed (U1 LNA_IN -> pi-match -> U.FL as 50 ohm
CPWG), GND/3V3 planes, GND stitching and decoupling vias. All other nets are
left as ratsnest for routing in KiCad.

Layer stack (JLCPCB JLC04101H-3313 class, 1.0 mm):
  F.Cu   signals + RF, GND pour
  In1.Cu solid GND (RF reference, ~0.1 mm below F.Cu)
  In2.Cu +3V3 plane
  B.Cu   signals, GND pour, test pads
"""
import math
import re
import sys
from pathlib import Path

import pcbnew

HERE = Path(__file__).resolve().parent
PROJ = HERE.parent
sys.path.insert(0, str(HERE))
import design  # noqa: E402

BOARD_FILE = PROJ / f"{design.PROJECT}.kicad_pcb"
FPDIRS = {"MiniPCIe": PROJ / "lib/MiniPCIe.pretty"}
STOCK = Path("/usr/share/kicad/footprints")

OX, OY = 100.0, 130.0           # card insertion edge, centre line
mm = pcbnew.FromMM


def V(x, y):
    return pcbnew.VECTOR2I(mm(x), mm(y))


# ---------------------------------------------------------------------------
# netlist
# ---------------------------------------------------------------------------
def parse_sexpr(text):
    tokens = re.findall(r'\(|\)|"(?:[^"\\]|\\.)*"|[^\s()]+', text)
    stack, cur = [], []
    for t in tokens:
        if t == "(":
            stack.append(cur)
            cur = []
        elif t == ")":
            done = cur
            cur = stack.pop()
            cur.append(done)
        else:
            cur.append(t[1:-1] if t.startswith('"') else t)
    return cur[0]


def find(node, key):
    return [c for c in node if isinstance(c, list) and c and c[0] == key]


def val(node, key):
    r = find(node, key)
    return r[0][1] if r else None


def read_netlist(path):
    root = parse_sexpr(Path(path).read_text())
    comps = {}
    for c in find(find(root, "components")[0], "comp"):
        comps[val(c, "ref")] = dict(value=val(c, "value"), footprint=val(c, "footprint"))
    nets = {}
    for n in find(find(root, "nets")[0], "net"):
        name = val(n, "name")
        for node in find(n, "node"):
            nets[(val(node, "ref"), val(node, "pin"))] = name
    return comps, nets


# ---------------------------------------------------------------------------
# helpers
# ---------------------------------------------------------------------------
def load_fp(fpid):
    lib, name = fpid.split(":")
    path = FPDIRS.get(lib, STOCK / f"{lib}.pretty")
    fp = pcbnew.FootprintLoad(str(path), name)
    if fp is None:
        raise SystemExit(f"footprint {fpid} not found in {path}")
    return fp


def pad_pos(fp, num):
    for p in fp.Pads():
        if p.GetNumber() == num:
            q = p.GetPosition()
            return pcbnew.ToMM(q.x), pcbnew.ToMM(q.y)
    raise KeyError(num)


def place(fp, x, y, rot=0, bottom=False):
    if bottom and fp.GetLayer() != pcbnew.B_Cu:
        fp.Flip(fp.GetPosition(), pcbnew.FLIP_DIRECTION_TOP_BOTTOM)
    fp.SetPosition(V(x, y))
    fp.SetOrientationDegrees(rot)


def track(board, net, pts, width=0.16, layer=pcbnew.F_Cu):
    for (x1, y1), (x2, y2) in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(V(x1, y1))
        t.SetEnd(V(x2, y2))
        t.SetWidth(mm(width))
        t.SetLayer(layer)
        t.SetNet(net)
        board.Add(t)


def via(board, net, x, y, d=0.45, drill=0.25):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(V(x, y))
    v.SetWidth(mm(d))
    v.SetDrill(mm(drill))
    v.SetNet(net)
    board.Add(v)
    return v


def edge_seg(board, a, b):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(V(OX + a[0], OY + a[1]))
    s.SetEnd(V(OX + b[0], OY + b[1]))
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(mm(0.05))
    board.Add(s)


def edge_arc(board, a, m, b):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_ARC)
    s.SetArcGeometry(V(OX + a[0], OY + a[1]), V(OX + m[0], OY + m[1]), V(OX + b[0], OY + b[1]))
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(mm(0.05))
    board.Add(s)


def outline(board):
    """Half-Mini card outline, PCIe Mini CEM r1.2 fig 2-4/2-5 (relative to OX,OY)."""
    k, r, h = -3.85, 0.75, 4.00        # key centre, half width, depth
    f = 0.5                            # concave fillet at shoulder (spec R0.80 max)
    c = f * (1 - 1 / math.sqrt(2))
    edge_seg(board, (-12.85, 0), (k - r, 0))
    edge_seg(board, (k - r, 0), (k - r, -(h - r)))
    edge_arc(board, (k - r, -(h - r)), (k, -h), (k + r, -(h - r)))
    edge_seg(board, (k + r, -(h - r)), (k + r, 0))
    edge_seg(board, (k + r, 0), (12.85, 0))
    edge_seg(board, (12.85, 0), (12.85, -3.2 + f))
    edge_arc(board, (12.85, -3.2 + f), (12.85 + c, -3.2 + c), (12.85 + f, -3.2))
    edge_seg(board, (12.85 + f, -3.2), (15, -3.2))
    edge_seg(board, (15, -3.2), (15, -26.8))
    edge_seg(board, (15, -26.8), (-15, -26.8))
    edge_seg(board, (-15, -26.8), (-15, -3.2))
    edge_seg(board, (-15, -3.2), (-12.85 - f, -3.2))
    edge_arc(board, (-12.85 - f, -3.2), (-12.85 - c, -3.2 + c), (-12.85, -3.2 + f))
    edge_seg(board, (-12.85, -3.2 + f), (-12.85, 0))


def poly_pts(pts):
    chain = pcbnew.SHAPE_LINE_CHAIN()
    for x, y in pts:
        chain.Append(mm(OX + x), mm(OY + y))
    chain.SetClosed(True)
    return chain


CARD = [(-15, -26.8), (15, -26.8), (15, -3.2), (12.85, -3.2), (12.85, 0),
        (-12.85, 0), (-12.85, -3.2), (-15, -3.2)]


def zone(board, net, layer, pts=CARD, name="", priority=0):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    z.SetNet(net)
    z.Outline().AddOutline(poly_pts(pts))
    z.SetLocalClearance(mm(0.2))
    z.SetMinThickness(mm(0.15))
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(mm(0.2))
    z.SetThermalReliefSpokeWidth(mm(0.25))
    z.SetAssignedPriority(priority)
    z.SetIslandRemovalMode(pcbnew.ISLAND_REMOVAL_MODE_ALWAYS)
    z.SetZoneName(name)
    board.Add(z)
    return z


def keepout(board, pts, layers, name, tracks=True, vias=True, pour=True, fps=False):
    z = pcbnew.ZONE(board)
    z.SetIsRuleArea(True)
    ls = pcbnew.LSET()
    for l in layers:
        ls.AddLayer(l)
    z.SetLayerSet(ls)
    z.Outline().AddOutline(poly_pts(pts))
    z.SetDoNotAllowTracks(tracks)
    z.SetDoNotAllowVias(vias)
    z.SetDoNotAllowZoneFills(pour)
    z.SetDoNotAllowPads(False)
    z.SetDoNotAllowFootprints(fps)
    z.SetZoneName(name)
    board.Add(z)


def text(board, s, x, y, layer, size=0.8, mirror=False):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s)
    t.SetPosition(V(x, y))
    t.SetLayer(layer)
    t.SetTextSize(pcbnew.VECTOR2I(mm(size), mm(size)))
    t.SetTextThickness(mm(size * 0.15))
    t.SetMirrored(mirror)
    board.Add(t)


# ---------------------------------------------------------------------------
def main(netlist):
    comps, pinnets = read_netlist(netlist)
    board = pcbnew.NewBoard(str(BOARD_FILE))
    board.SetCopperLayerCount(4)
    ds = board.GetDesignSettings()
    ds.SetBoardThickness(mm(1.0))

    netinfo = {}

    def net(name):
        if name not in netinfo:
            ni = pcbnew.NETINFO_ITEM(board, name)
            board.Add(ni)
            netinfo[name] = ni
        return netinfo[name]

    fps = {}
    for ref, c in sorted(comps.items()):
        fp = load_fp(c["footprint"])
        fp.SetReference(ref)
        fp.SetValue(c["value"])
        lib, name = c["footprint"].split(":")
        fp.SetFPID(pcbnew.LIB_ID(lib, name))
        for k, v in design.PARTS[ref]["fields"].items():
            fp.SetField(k, v)
            fld = fp.GetField(k)
            fld.SetVisible(False)
            fld.SetLayer(pcbnew.F_Fab)
        board.Add(fp)
        fps[ref] = fp
        for p in fp.Pads():
            n = pinnets.get((ref, p.GetNumber()))
            if n:
                p.SetNet(net(n))
        # Reference designators go on the Fab layer (assembly drawing); the board
        # is too dense for silkscreen refs.
        if ref == "J1":
            for pd in fp.Pads():
                pd.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
        rf = fp.Reference()
        rf.SetLayer(pcbnew.F_Fab)
        rf.SetTextSize(pcbnew.VECTOR2I(mm(0.5), mm(0.5)))
        rf.SetTextThickness(mm(0.08))
        if design.PARTS[ref]["value"] == "DNP":
            fp.SetDNP(True)

    GND = net("/GND")

    # ------------------------------------------------------------- placement
    place(fps["J1"], OX, OY)
    cx, cy = 98.0, 117.0
    # Rotate U1 so pin 1 (LNA_IN) sits at the right end of the top row, toward J2.
    for rot in (0, 90, 180, 270):
        place(fps["U1"], cx, cy, rot)
        x1, y1 = pad_pos(fps["U1"], "1")
        if y1 < cy - 3 and x1 > cx:
            break
    p1x, p1y = pad_pos(fps["U1"], "1")
    x0 = p1x

    def side_of(pin):
        x, y = pad_pos(fps["U1"], pin)
        if abs(x - cx) > abs(y - cy):
            return (1 if x > cx else -1, 0), x, y
        return (0, 1 if y > cy else -1), x, y

    def radial(ref, pin, dist):
        """Place a 2-pin part on the outward normal of a U1 pin, pad 1 facing the chip."""
        (nx, ny), x, y = side_of(pin)
        rot = {(1, 0): 0, (-1, 0): 180, (0, -1): 90, (0, 1): 270}[(nx, ny)]
        place(fps[ref], x + nx * dist, y + ny * dist, rot)

    # RF chain straight up from LNA_IN: C14 shunt, R5 series, C15 shunt, J2
    place(fps["C14"], x0 + 0.48, p1y - 1.75, 0)
    place(fps["R5"], x0, p1y - 3.35, 90)
    if pad_pos(fps["R5"], "1")[1] < pad_pos(fps["R5"], "2")[1]:
        place(fps["R5"], x0, p1y - 3.35, 270)
    place(fps["C15"], x0 + 0.48, p1y - 4.95, 0)
    jy = p1y - 6.55 - 1.525
    place(fps["J2"], x0, jy, 90)
    if abs(pad_pos(fps["J2"], "1")[0] - x0) > 0.01 or pad_pos(fps["J2"], "1")[1] < jy:
        place(fps["J2"], x0, jy, 270)

    # RF supply filter, just left of the RF chain
    place(fps["C5"], x0 - 1.45, p1y - 1.75, 180)
    place(fps["C4"], x0 - 2.3, p1y - 3.35, 180)
    place(fps["L1"], x0 - 2.3, p1y - 4.95, 0)

    # VDDA / crystal / CPU on the right side of U1
    place(fps["C6"], cx + 5.1, cy - 3.3, 0)
    place(fps["C7"], cx + 7.7, cy - 3.3, 0)
    place(fps["R4"], cx + 5.1, cy - 1.9, 0)
    place(fps["Y1"], cx + 7.7, cy + 0.6, 0)
    place(fps["C12"], cx + 11.0, cy - 0.9, 90)
    place(fps["C13"], cx + 11.0, cy + 2.1, 270)
    place(fps["C9"], cx + 5.1, cy + 3.3, 0)

    radial("C8", "20", 1.9)      # VDD3P3_RTC
    radial("C10", "29", 2.7)     # VDD_SPI

    # reset / boot
    for ref, (x, y) in {"R1": (92.0, 110.4), "C11": (92.0, 111.8),
                        "R2": (94.4, 110.4), "R3": (94.4, 111.8)}.items():
        place(fps[ref], x, y, 0)
    # status LED
    place(fps["D1"], 89.0, 116.4, 90)
    place(fps["R6"], 89.0, 118.8, 90)
    # bulk caps near the 3.3Vaux contacts (top-side keep-out ends 4.2 mm from the edge)
    for ref, x in (("C1", 103.6), ("C2", 106.8), ("C3", 110.0)):
        place(fps[ref], x, 124.4, 0)
    # bottom-side test pads
    for ref, (x, y) in {"TP1": (88.0, 112.0), "TP2": (88.0, 114.5), "TP3": (88.0, 117.0),
                        "TP4": (88.0, 119.5), "TP5": (112.0, 112.0), "TP6": (112.0, 114.5)}.items():
        place(fps[ref], x, y, 0, bottom=True)

    # ---------------------------------------------------------------- outline
    outline(board)

    # ------------------------------------------------------------- RF routing
    lna = fps["U1"].FindPadByNumber("1").GetNet()
    ant = fps["J2"].FindPadByNumber("1").GetNet()
    r5a, r5b = pad_pos(fps["R5"], "1"), pad_pos(fps["R5"], "2")
    j2 = pad_pos(fps["J2"], "1")
    track(board, lna, [(p1x, p1y), (x0, r5a[1])])
    track(board, ant, [(x0, r5b[1]), (x0, j2[1])])

    # GND stitching beside the CPWG and around the U.FL shell
    for y in (p1y - 2.55, p1y - 4.15, p1y - 5.75):
        via(board, GND, x0 - 0.8, y)
    for ref in ("C14", "C15"):
        gx, gy = pad_pos(fps[ref], "2")
        via(board, GND, gx + 0.6, gy)
    for dx in (-1, 1):
        for p in fps["J2"].Pads():
            if p.GetNumber() == "2":
                q = p.GetPosition()
                px, py = pcbnew.ToMM(q.x), pcbnew.ToMM(q.y)
                if (px - x0) * dx > 0.5:
                    via(board, GND, px + dx * 0.95, py - 0.5)
                    via(board, GND, px + dx * 0.95, py + 0.5)

    # GND via next to every decoupling / load cap ground pad
    for ref in ("C1", "C2", "C3", "C4", "C5", "C6", "C7", "C8", "C9", "C10",
                "C11", "C12", "C13"):
        a, b = pad_pos(fps[ref], "1"), pad_pos(fps[ref], "2")
        if fps[ref].FindPadByNumber("2").GetNetname() != "/GND":
            continue
        dx, dy = b[0] - a[0], b[1] - a[1]
        d = math.hypot(dx, dy)
        off = 0.25 + (0.45 if ref in ("C1", "C2", "C4") else 0.25)
        via(board, GND, b[0] + dx / d * off + (0 if dx else 0), b[1] + dy / d * off)

    # +3V3 plane taps at the bulk caps (fingers -> caps are routed by hand)
    P3V3 = net("/+3V3")
    for ref in ("C1", "C2", "C3"):
        ax, ay = pad_pos(fps[ref], "1")
        vy = ay - (1.0 if ref != "C3" else 0.85)
        via(board, P3V3, ax, vy, d=0.6, drill=0.3)
        track(board, P3V3, [(ax, ay), (ax, vy)], width=0.4)
    # GND stitching along both long card edges
    for y in (110.5, 113.0, 115.5, 118.0, 120.5, 123.0, 125.0):
        via(board, GND, 85.8, y)
        via(board, GND, 114.2, y)

    # ------------------------------------------------------------------ planes
    zone(board, GND, pcbnew.In1_Cu, name="GND_L2")
    zone(board, net("/+3V3"), pcbnew.In2_Cu, name="3V3_L3")
    zone(board, GND, pcbnew.F_Cu, name="GND_TOP")
    zone(board, GND, pcbnew.B_Cu, name="GND_BOT")

    # no pour between the gold fingers
    # Pours stop 0.3 mm into the finger area so GND fingers get a thermal tie
    # at their inner end but no copper runs between the fingers.
    finger = [(-12.85, -2.4), (12.85, -2.4), (12.85, 0), (-12.85, 0)]
    keepout(board, finger, [pcbnew.F_Cu, pcbnew.B_Cu], "fingers", tracks=False, vias=True)
    # spec fig 2-8: routing keep-out around the hold-down holes (all layers)
    for sx in (-1, 1):
        x0k = sx * 15.0
        sq = [(x0k, -26.8), (x0k - sx * 5.8, -26.8), (x0k - sx * 5.8, -21.0), (x0k, -21.0)]
        keepout(board, sq, [pcbnew.F_Cu, pcbnew.In1_Cu, pcbnew.In2_Cu, pcbnew.B_Cu],
                f"holddown_{'L' if sx < 0 else 'R'}", tracks=True, vias=True, pour=False)

    # --------------------------------------------------------------- markings
    text(board, "ESP32-S3 mPCIe", 100.0, 107.2 + 16.0 - 2.0, pcbnew.B_SilkS, 0.9, mirror=True)
    text(board, f"Half-Mini rev {design.REV}", 100.0, 107.2 + 16.0 - 0.6, pcbnew.B_SilkS, 0.8, mirror=True)
    text(board, "ANT", x0 + 3.4, jy, pcbnew.F_SilkS, 0.8)

    # zones are filled by `kicad-cli pcb drc --refill-zones --save-board` (build.sh),
    # which applies the project's clearance rules.
    board.Save(str(BOARD_FILE))
    print(f"wrote {BOARD_FILE}: {len(fps)} footprints, {board.GetNetCount()} nets")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else PROJ / "build/netlist.net")
