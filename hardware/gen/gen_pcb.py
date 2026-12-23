#!/usr/bin/env python3
"""Writes ../xmas_led_driver.kicad_pcb: placement, tracks, ground plane, outline and silkscreen.

Run with KiCad's own Python, giving the netlist exported from the schematic:
    kicad-cli sch export netlist -o /tmp/xmas.net ../xmas_led_driver.kicad_sch
    /Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 gen_pcb.py /tmp/xmas.net
The KiCad files are what counts; this script is kept so the board can be regenerated after a change.
All coordinates are millimetres in KiCad's frame: the plug end of the board is x = 100, its centre line y = 100.
"""
import os
import sys

import pcbnew
from pcbnew import FromMM, ToMM, VECTOR2I

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sexpr  # noqa: E402

OUT = os.path.join(HERE, "..", "xmas_led_driver.kicad_pcb")
FPDIR = "/Applications/KiCad/KiCad.app/Contents/SharedSupport/footprints"
X0, X1, Y0, Y1 = 100.0, 151.0, 92.5, 107.5        # board outline
RADIUS = 1.0

comps, nets = sexpr.netlist(sys.argv[1])
board = pcbnew.BOARD()


def pt(x, y):
    return VECTOR2I(FromMM(x), FromMM(y))


# ---- placement: reference -> (x, y, rotation) ------------------------------------------------
PLACE = {
    "J1": (94.7, 100.0, 180),      # the footprint's "PCB Edge" line (5.3 mm from its origin) lands on x = 100
    "C1": (111.0, 100.0, 90),
    "R1": (117.3, 98.6, 0),
    "R2": (117.3, 101.4, 0),
    "R5": (120.9, 101.0, -90),
    "U1": (124.8, 100.0, 90),
    "J2": (120.355, 94.3, 90),
    "R6": (118.6, 105.6, 0),
    "C2": (122.5, 105.6, 0),
    "SW1": (132.7, 100.0, 180),
    "R3": (137.1, 94.7, 180),
    "R4": (137.1, 105.3, 180),
    "Q1": (142.2, 96.5, 0),
    "Q2": (142.2, 103.5, 0),
    "J3": (149.0, 97.7, -90),
}
# reference text on the silkscreen: (x, y) or None to hide it
REFTEXT = {
    "J1": None, "J2": None, "J3": None,
    "C1": (111.0, 100.0), "R1": (117.3, 98.6), "R2": (117.3, 101.4), "U1": (124.8, 100.0), "SW1": (132.7, 100.0),
    "R5": (120.95, 98.3), "R6": (118.2, 103.75), "C2": (126.6, 105.9),
    "R3": (139.8, 93.9), "Q1": (142.6, 93.9), "R4": (139.8, 106.1), "Q2": (142.6, 106.1),
}

FP = {}
for ref, c in sorted(comps.items()):
    lib, name = c["footprint"].split(":")
    fp = pcbnew.FootprintLoad(os.path.join(FPDIR, lib + ".pretty"), name)
    fp.SetFPID(pcbnew.LIB_ID(lib, name))
    fp.SetReference(ref)
    fp.SetValue(c["value"])
    fp.SetPath(pcbnew.KIID_PATH("/" + c["uuid"]))
    fp.SetSheetname("/")
    fp.SetSheetfile("xmas_led_driver.kicad_sch")
    x, y, rot = PLACE[ref]
    fp.SetPosition(pt(x, y))
    fp.SetOrientationDegrees(rot)
    board.Add(fp)
    FP[ref] = fp
    r = fp.Reference()
    if REFTEXT[ref] is None:
        r.SetVisible(False)
    else:
        r.SetPosition(pt(*REFTEXT[ref]))
        r.SetTextAngleDegrees(0)
        r.SetTextSize(VECTOR2I(FromMM(0.8), FromMM(0.8)))
        r.SetTextThickness(FromMM(0.15))

NET = {}
for name, nodes in nets.items():
    net = pcbnew.NETINFO_ITEM(board, name)
    board.Add(net)
    NET[name] = net
    for ref, pin in nodes:
        hits = [p for p in FP[ref].Pads() if p.GetNumber() == pin]
        assert hits, (ref, pin)
        for p in hits:
            p.SetNet(net)


def pads(ref, num):
    return sorted(((ToMM(p.GetPosition().x), ToMM(p.GetPosition().y)) for p in FP[ref].Pads() if p.GetNumber() == str(num)))


def P(ref, num, which=0):
    x, y = pads(ref, num)[which]
    return (round(x, 4), round(y, 4))


def near(a, b):
    return abs(a[0] - b[0]) < 0.01 and abs(a[1] - b[1]) < 0.01


# the layout below was drawn for these pad positions: stop if a rotation or a library footprint differs
for (ref, num, which), want in {
    ("J1", 1, 0): (105.25, 103.5), ("J1", 4, 0): (105.25, 96.5), ("J1", "SH", 0): (103.0, 94.15),
    ("C1", 1, 0): (111.0, 102.7), ("R1", 1, 0): (115.75, 98.6), ("R5", 1, 0): (120.9, 100.0),
    ("U1", 1, 0): (122.895, 102.475), ("U1", 5, 0): (126.705, 97.525), ("J2", 3, 0): (125.435, 94.3),
    ("SW1", 1, 0): (128.72, 102.25), ("SW1", 2, 1): (136.68, 97.75), ("R3", 1, 0): (138.1, 94.7),
    ("Q1", 1, 0): (141.0625, 95.55), ("Q2", 4, 0): (143.3375, 104.45), ("J3", 2, 0): (149.0, 102.3),
}.items():
    assert near(P(ref, num, which), want), (ref, num, P(ref, num, which), want)


def track(net, width, *pts):
    for a, b in zip(pts, pts[1:]):
        t = pcbnew.PCB_TRACK(board)
        t.SetStart(pt(*a))
        t.SetEnd(pt(*b))
        t.SetWidth(FromMM(width))
        t.SetLayer(pcbnew.F_Cu)
        t.SetNet(NET[net])
        board.Add(t)


def via(net, x, y, size=0.8, drill=0.4):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pt(x, y))
    v.SetViaType(pcbnew.VIATYPE_THROUGH)
    v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu)
    v.SetDrill(FromMM(drill))
    v.SetWidth(pcbnew.F_Cu, FromMM(size))
    v.SetNet(NET[net])
    board.Add(v)


# ---- +5 V: plug -> C1 -> ballast resistors, with thin branches to the header and the chip's filter ----
track("+5V", 1.5, P("J1", 1), (111.0, 103.5), (115.75, 103.5))
track("+5V", 1.2, (115.75, 103.5), P("R2", 1), P("R1", 1))
track("+5V", 0.4, P("R1", 1), (115.75, 94.3), P("J2", 1))
track("+5V", 0.4, (115.75, 103.5), (115.75, 105.6), P("R6", 1))

# ---- ground on the top side; everything else returns through the plane on the bottom ----------------
track("GND", 1.5, P("J1", 4), (111.0, 96.5))
via("GND", 107.6, 96.5)
via("GND", 109.2, 96.5)
track("GND", 1.0, P("J1", 4), (105.25, 94.15), P("J1", "SH", 0))
track("GND", 0.4, P("U1", 8), P("J2", 2))
track("GND", 0.5, P("C2", 2), (125.0, 105.6))
via("GND", 125.0, 105.6)
track("GND", 0.5, P("SW1", 2, 0), (128.72, 95.9))
via("GND", 128.72, 95.9)
track("GND", 0.5, (134.6, 94.7), P("R3", 2), (136.1, 97.75))
via("GND", 134.6, 94.7)
track("GND", 0.5, (134.6, 105.3), P("R4", 2))
via("GND", 134.6, 105.3)
for q, y in (("Q1", 96.5), ("Q2", 103.5)):
    track("GND", 0.6, P(q, 5), (145.0, y))
    via("GND", 145.0, y)

# ---- VBR: ballast -> under the chip and the button -> both P-channel sources ------------------------
track("/VBR", 1.2, P("R1", 2), (118.85, 100.0), P("R2", 2))
track("/VBR", 1.2, (118.85, 100.0), P("R5", 1), (139.3, 100.0))
track("/VBR", 1.0, (139.3, 96.5), (139.3, 100.0), (139.3, 103.5))
track("/VBR", 0.5, (139.3, 96.5), P("Q1", 2))
track("/VBR", 0.5, (139.3, 103.5), P("Q2", 2))

# ---- small signals ---------------------------------------------------------------------------------
track("/SENSE", 0.25, P("R5", 2), (121.85, 101.05), (124.165, 101.05), P("U1", 2))
track("/VDD", 0.4, P("R6", 2), P("C2", 1), (122.895, 104.1675), P("U1", 1))
track("/BTN", 0.3, P("U1", 3), (125.435, 104.0), (128.72, 104.0), (136.68, 104.0), P("SW1", 1, 1))
track("/BTN", 0.3, (128.72, 104.0), P("SW1", 1, 0))
track("/UPDI", 0.3, P("U1", 6), P("J2", 3))

track("/GATE_A", 0.25, P("U1", 5), (126.705, 98.5), (127.105, 98.9), (138.1, 98.9), (138.1, 95.55), P("R3", 1))
track("/GATE_A", 0.25, (138.1, 95.55), P("Q1", 1), (142.2, 95.55), (142.2, 97.45), P("Q1", 3))
track("/GATE_B", 0.25, P("U1", 4), (126.705, 101.5), (127.105, 101.1), (138.1, 101.1), (138.1, 104.45), P("R4", 1))
track("/GATE_B", 0.25, (138.1, 104.45), P("Q2", 3), (142.2, 104.45), (142.2, 102.55), P("Q2", 1))

# ---- outputs: the two drains of each pair joined around the ground pin, then to the wire pads --------
track("/OUT_A", 0.5, P("Q1", 6), (146.3, 95.55))
track("/OUT_A", 0.5, P("Q1", 4), (146.3, 97.45))
track("/OUT_A", 1.0, (146.3, 95.55), (146.3, 97.7), P("J3", 1))
track("/OUT_B", 0.5, P("Q2", 6), (146.3, 102.55))
track("/OUT_B", 0.5, P("Q2", 4), (146.3, 104.45))
track("/OUT_B", 1.0, (146.3, 104.45), (146.3, 102.3), P("J3", 2))

# ---- ground plane on the bottom --------------------------------------------------------------------
zone = pcbnew.ZONE(board)
zone.SetLayer(pcbnew.B_Cu)
zone.SetNet(NET["GND"])
zone.SetZoneName("GND")
outline = zone.Outline()
outline.NewOutline()
for x, y in ((X0, Y0), (X1, Y0), (X1, Y1), (X0, Y1)):
    outline.Append(FromMM(x), FromMM(y))
zone.SetLocalClearance(FromMM(0.3))
zone.SetMinThickness(FromMM(0.25))
zone.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
zone.SetThermalReliefGap(FromMM(0.3))
zone.SetThermalReliefSpokeWidth(FromMM(0.6))
board.Add(zone)

# ---- outline ---------------------------------------------------------------------------------------
def edge_line(a, b):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_SEGMENT)
    s.SetStart(pt(*a))
    s.SetEnd(pt(*b))
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(FromMM(0.1))
    board.Add(s)


def edge_arc(a, mid, b):
    s = pcbnew.PCB_SHAPE(board)
    s.SetShape(pcbnew.SHAPE_T_ARC)
    s.SetArcGeometry(pt(*a), pt(*mid), pt(*b))
    s.SetLayer(pcbnew.Edge_Cuts)
    s.SetWidth(FromMM(0.1))
    board.Add(s)


R, K = RADIUS, RADIUS * (1 - 0.70710678)
edge_line((X0 + R, Y0), (X1 - R, Y0))
edge_arc((X1 - R, Y0), (X1 - K, Y0 + K), (X1, Y0 + R))
edge_line((X1, Y0 + R), (X1, Y1 - R))
edge_arc((X1, Y1 - R), (X1 - K, Y1 - K), (X1 - R, Y1))
edge_line((X1 - R, Y1), (X0 + R, Y1))
edge_arc((X0 + R, Y1), (X0 + K, Y1 - K), (X0, Y1 - R))
edge_line((X0, Y1 - R), (X0, Y0 + R))
edge_arc((X0, Y0 + R), (X0 + K, Y0 + K), (X0 + R, Y0))


# ---- silkscreen ------------------------------------------------------------------------------------
def text(s, x, y, size=1.0, back=False, angle=0):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(s)
    t.SetPosition(pt(x, y))
    t.SetLayer(pcbnew.B_SilkS if back else pcbnew.F_SilkS)
    t.SetTextSize(VECTOR2I(FromMM(size), FromMM(size)))
    t.SetTextThickness(FromMM(0.15))
    t.SetTextAngleDegrees(angle)
    if back:
        t.SetMirrored(True)
    board.Add(t)


text("MODE", 131.8, 95.3, 1.0)
text("5V", 117.3, 95.9, 0.9)
text("UPDI", 129.0, 93.6, 0.8)
text("LED", 149.0, 100.0, 0.9, angle=90)
text("XMAS LED DRIVER  rev A", 124.0, 100.8, 1.2, back=True)
text("USB 5 V in, 2 x 1 A out", 124.0, 103.0, 1.0, back=True)
text("JLCJLCJLCJLC", 116.0, 105.4, 1.0, back=True)
for (x, y), s in zip(pads("J2", 1) + pads("J2", 2) + pads("J2", 3), ("+5V", "GND", "UPDI")):
    text(s, x, y + 3.0, 0.8, back=True, angle=90)
text("LED", 146.6, 100.0, 1.0, back=True, angle=90)

pcbnew.ZONE_FILLER(board).Fill(board.Zones())
board.BuildConnectivity()
print("unrouted connections:", board.GetConnectivity().GetUnconnectedCount(False))
pcbnew.SaveBoard(OUT, board)
print("wrote", os.path.normpath(OUT))
