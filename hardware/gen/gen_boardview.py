#!/usr/bin/env python3
"""Writes ../../docs/boardview.html: the board's top side with every part drawn where it is soldered.

Part positions, pads and outlines are read from ../xmas_led_driver.kicad_pcb, so the picture follows
the board. The soldering order and the notes per part are the STEPS table below.
Run with KiCad's own Python (hardware/gen/build.sh does).
"""
import html
import os

import pcbnew
from pcbnew import ToMM

HERE = os.path.dirname(os.path.abspath(__file__))
BOARD = os.path.join(HERE, "..", "xmas_led_driver.kicad_pcb")
OUT = os.path.join(HERE, "..", "..", "docs", "boardview.html")

# Soldering order: references, name, colour in the picture, how to recognise the part, how it goes on.
STEPS = [
    (("J1",), "USB-A plug", "#c9ced6", "The metal plug.",
     "Flat on the board, pointing off the left edge. Its two pegs and two tabs drop into the holes. "
     "Solder the four small pads and both tabs, then do the 5 V check below."),
    (("Q1", "Q2"), "AO6608 transistor pair", "#f2a03d", "The two small parts with 6 legs.",
     "Pin 1 mark at the upper left, at the small triangle on the board. Both the same way round."),
    (("U1",), "ATtiny402 microcontroller", "#5b6470", "The chip with 8 legs.",
     "Pin 1 dot at the lower left, at the small triangle on the board."),
    (("R1", "R2"), "1 Ω resistor", "#e8554e", "The two large resistors, marked 1R00.", "Either way round."),
    (("R3", "R4"), "100 kΩ resistor", "#4aa3df", "Small, marked 1003.", "Either way round."),
    (("R5",), "10 kΩ resistor", "#9b7fe6", "Small, marked 1002.",
     "Either way round. It stands upright between R2 and the chip."),
    (("R6",), "10 Ω resistor", "#e77fb3", "Small, marked 10R0.", "Either way round."),
    (("C2",), "1 µF capacitor", "#d9bd8f", "Small, tan, no marking.", "Either way round."),
    (("SW1",), "Mode button", "#e3e6ea", "The 6 mm push button.", "Either way round; it only fits two ways."),
    (("C1",), "100 µF capacitor", "#aeb4bd", "The aluminium can.",
     "Polarised. The black mark on top is minus and points to the top edge (the header side); "
     "the cut corners of its base point to the + mark."),
    (("J2",), "Programming header, 3 pins", "#3c4148", "Only needed for programming.",
     "Short pins through the board from this side, solder underneath."),
    (("J3",), "LED string wires", "#8d949e", "The string's two wires.",
     "Either way round. Push through from this side, solder underneath, add a drop of hot glue."),
]
SHORT = {"J1": "USB plug", "Q1": "AO6608", "Q2": "AO6608", "U1": "ATtiny402", "R1": "1 Ω", "R2": "1 Ω",
         "R3": "100 k", "R4": "100 k", "R5": "10 k", "R6": "10 Ω", "C2": "1 µF", "SW1": "button",
         "C1": "100 µF", "J2": "header", "J3": "LED wires"}
# Labels outside the board: reference -> (label x, points the leader runs through from the part)
TOP_Y, BOTTOM_Y, EDGE = 89.3, 110.7, 0.9
LABELS = {
    "R1": (114.5, [(118.55, 98.6)]), "J2": (122.5, [(122.9, 94.3)]), "R3": (135.3, [(137.1, 94.7)]),
    "Q1": (142.0, [(142.65, 96.5)]), "J3": (149.3, [(149.0, 97.7)]),
    "R2": (107.5, [(116.4, 101.4)]), "R6": (114.0, [(118.6, 105.6)]), "R5": (120.5, [(120.9, 102.0), (120.53, 103.6)]),
    "C2": (127.0, [(122.5, 105.6)]), "R4": (136.5, [(137.1, 105.3)]), "Q2": (143.0, [(142.65, 103.5)]),
}

board = pcbnew.LoadBoard(BOARD)
STEP_OF = {ref: i for i, s in enumerate(STEPS) for ref in s[0]}
COLOUR = {ref: s[2] for s in STEPS for ref in s[0]}


def f(v):
    return f"{v:.3f}".rstrip("0").rstrip(".")


def box(b, shrink=0.0):
    return (ToMM(b.GetX()) + shrink, ToMM(b.GetY()) + shrink, ToMM(b.GetWidth()) - 2 * shrink, ToMM(b.GetHeight()) - 2 * shrink)


def rect(b, cls, rx=0.0):
    x, y, w, h = b
    return f'<rect class="{cls}" x="{f(x)}" y="{f(y)}" width="{f(w)}" height="{f(h)}" rx="{f(rx)}"/>'


edge = box(board.GetBoardEdgesBoundingBox(), 0.05)
pads_svg, parts_svg, labels_svg, marks_svg = [], [], [], []

for fp in sorted(board.GetFootprints(), key=lambda p: STEP_OF[p.GetReference()]):
    ref, name = fp.GetReference(), str(fp.GetFPID().GetLibItemName())
    step, colour = STEP_OF[ref], COLOUR[ref]
    body = None
    for g in fp.GraphicalItems():
        if g.GetLayer() == pcbnew.F_Fab and g.GetClass() == "PCB_SHAPE":
            bb = g.GetBoundingBox()
            if body is None:
                body = pcbnew.BOX2I(bb.GetPosition(), bb.GetSize())
            else:
                body.Merge(bb)
    bx, by, bw, bh = box(body, 0.05)
    cx, cy = bx + bw / 2, by + bh / 2
    pad1 = None
    for p in fp.Pads():
        px, py, pw, ph = box(p.GetBoundingBox())
        shape = p.GetShape(pcbnew.F_Cu)
        rx = min(pw, ph) / 2 if shape in (pcbnew.PAD_SHAPE_CIRCLE, pcbnew.PAD_SHAPE_OVAL) else \
            0 if shape == pcbnew.PAD_SHAPE_RECT else min(pw, ph) / 4
        if p.GetAttribute() != pcbnew.PAD_ATTRIB_NPTH:
            pads_svg.append(rect((px, py, pw, ph), "pad", rx))
        d = p.GetDrillSize()
        if d.x:
            dw, dh = ToMM(d.x), ToMM(d.y)
            if round(p.GetOrientationDegrees()) % 180 == 90:
                dw, dh = dh, dw
            pads_svg.append(rect((px + pw / 2 - dw / 2, py + ph / 2 - dh / 2, dw, dh), "hole", min(dw, dh) / 2))
        if p.GetNumber() == "1" and pad1 is None:
            pad1 = (px + pw / 2, py + ph / 2)

    for g in fp.GraphicalItems():
        if g.GetLayer() == pcbnew.F_SilkS and g.GetClass() == "PCB_SHAPE" and g.GetShape() == pcbnew.SHAPE_T_POLY:
            o = g.GetPolyShape().Outline(0)
            pts = " ".join(f"{f(ToMM(o.CPoint(i).x))},{f(ToMM(o.CPoint(i).y))}" for i in range(o.PointCount()))
            marks_svg.append(f'<polygon class="silkmark" points="{pts}"/>')

    s = [f'<g class="part" data-step="{step}" style="--c:{colour}"><title>{ref}: {html.escape(STEPS[step][1])}</title>']
    inside = None                                   # (text size, second line) when the label fits on the part
    if name.startswith(("R_", "C_")):
        s.append(rect((bx, by, bw, bh), "body", 0.15))
        cap = 0.35 if name.startswith("R_0805") or name.startswith("C_") else 0.5
        for ex, ey, ew, eh in ((bx, by, cap, bh), (bx + bw - cap, by, cap, bh)) if bw > bh else \
                              ((bx, by, bw, cap), (bx, by + bh - cap, bw, cap)):
            s.append(rect((ex, ey, ew, eh), "metal"))
    elif name.startswith("CP_Elec"):
        s.append(rect((bx, by, bw, bh), "base", 0.4))
        r = min(bw, bh) / 2 - 0.2
        minus = 1 if pad1[1] < cy else -1               # the minus pad is on the other side from pad 1
        s.append(f'<circle class="body" cx="{f(cx)}" cy="{f(cy)}" r="{f(r)}"/>')
        hx, hy = r * 0.954, cy + minus * r * 0.3        # chord of the black mark on the minus side
        s.append(f'<path class="mark" d="M{f(cx - hx)} {f(hy)} A{f(r)} {f(r)} 0 0 {1 if minus < 0 else 0} {f(cx + hx)} {f(hy)} Z"/>')
        s.append(f'<text class="plus" x="{f(bx - 0.9)}" y="{f(pad1[1] + 0.9)}">+</text>')
        s.append(f'<text class="minus" x="{f(bx - 0.9)}" y="{f(2 * cy - pad1[1] + 0.4)}">−</text>')
        inside = (1.15, SHORT[ref], cy - minus * 0.9)
    elif name.startswith(("SOIC", "SOT")):
        s.append(rect((bx, by, bw, bh), "body", 0.2))
        dx = bx + 0.55 if pad1[0] < cx else bx + bw - 0.55
        dy = by + 0.55 if pad1[1] < cy else by + bh - 0.55
        s.append(f'<circle class="dot" cx="{f(dx)}" cy="{f(dy)}" r="0.28"/>')
        if bw > 4:
            inside = (1.0, SHORT[ref], cy - 0.45)
    elif name.startswith("SW_"):
        s.append(rect((bx, by, bw, bh), "body", 0.4))
        s.append(f'<circle class="cap" cx="{f(cx)}" cy="{f(cy)}" r="1.75"/>')
        inside = (0.95, None, cy)
    elif name.startswith("USB_A"):
        s.append(rect((bx, by, bw, bh), "body", 0.5))
        inside = (1.3, SHORT[ref], cy)
        cx = bx + 7.3                                   # the part that hangs off the board
    elif name.startswith("PinHeader"):
        s.append(rect((bx, by, bw, bh), "body see", 0.2))
        for p in fp.Pads():
            px, py, pw, ph = box(p.GetBoundingBox())
            s.append(rect((px + pw / 2 - 0.32, py + ph / 2 - 0.32, 0.64, 0.64), "pin"))
    else:                                               # the wire pads
        for p in fp.Pads():
            px, py, pw, ph = box(p.GetBoundingBox())
            s.append(f'<path class="wire" d="M{f(px + pw / 2)} {f(py + ph / 2)} h4.2"/>')
            s.append(f'<circle class="body see" cx="{f(px + pw / 2)}" cy="{f(py + ph / 2)}" r="1.25"/>')
    if inside:
        size, second, ty = inside
        cls = "in light" if name.startswith("SOIC") else "in"
        if second:
            s.append(f'<text class="{cls}" x="{f(cx)}" y="{f(ty - 0.15)}" font-size="{size}"><tspan class="ref">{ref}</tspan></text>')
            s.append(f'<text class="{cls}" x="{f(cx)}" y="{f(ty + size * 0.95)}" font-size="{f(size * 0.8)}">{second}</text>')
        else:
            s.append(f'<text class="{cls}" x="{f(cx)}" y="{f(ty)}" font-size="{size}"><tspan class="ref">{ref}</tspan></text>')
    s.append("</g>")
    parts_svg.append("".join(s))

    if ref in LABELS:
        lx, via = LABELS[ref]
        top = via[0][1] < 100 and ref != "R2"
        if ref in ("R2", "R5"):
            top = False
        ey = edge[1] - EDGE if top else edge[1] + edge[3] + EDGE
        ly = TOP_Y if top else BOTTOM_Y
        pts = via + [(via[-1][0], ey), (lx, ly + (0.5 if top else -1.6))]
        d = "M" + " L".join(f"{f(x)} {f(y)}" for x, y in pts)
        ty = ly - 1.3 if top else ly
        labels_svg.append(
            f'<g class="lbl" data-step="{step}" style="--c:{colour}"><path class="halo" d="{d}"/><path class="lead" d="{d}"/>'
            f'<circle class="end" cx="{f(via[0][0])}" cy="{f(via[0][1])}" r="0.3"/>'
            f'<rect class="chip" x="{f(lx - 2.6)}" y="{f(ty - 1.05)}" width="0.9" height="0.9" rx="0.15"/>'
            f'<text class="ref" x="{f(lx - 1.4)}" y="{f(ty)}">{ref}</text>'
            f'<text class="val" x="{f(lx - 2.6)}" y="{f(ty + 1.35)}">{SHORT[ref]}</text></g>')

silk = []
for d in board.GetDrawings():
    if d.GetClass() == "PCB_TEXT" and d.GetLayer() == pcbnew.F_SilkS:
        x, y, size, a = ToMM(d.GetPosition().x), ToMM(d.GetPosition().y), ToMM(d.GetTextHeight()), d.GetTextAngleDegrees()
        silk.append(f'<text class="silk" x="{f(x)}" y="{f(y)}" font-size="{f(size * 1.15)}" '
                    f'transform="rotate({f(-a)} {f(x)} {f(y)})">{html.escape(d.GetText())}</text>')

rows = []
for i, (refs, name, colour, look, how) in enumerate(STEPS):
    rows.append(
        f'<tr data-step="{i}"><td><input type="checkbox" aria-label="step {i + 1} done"></td><td class="n">{i + 1}</td>'
        f'<td><span class="sw" style="background:{colour}"></span><b>{", ".join(refs)}</b></td>'
        f'<td>{html.escape(name)}</td><td>{html.escape(look)}</td><td>{html.escape(how)}</td></tr>')

PAGE = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Christmas light driver: what to solder where</title>
<style>
  body { font: 15px/1.45 system-ui, -apple-system, "Segoe UI", sans-serif; color: #1b1f24; background: #f6f7f9; margin: 0; }
  main { max-width: 1180px; margin: 0 auto; padding: 22px 20px 40px; }
  h1 { font-size: 22px; margin: 0 0 4px; }
  p.lead { margin: 0 0 14px; color: #4a5361; max-width: 70ch; }
  .card { background: #fff; border: 1px solid #dde1e7; border-radius: 10px; padding: 10px 12px; }
  svg { display: block; width: 100%; height: auto; }
  svg text { font-family: system-ui, -apple-system, "Segoe UI", sans-serif; }
  .board { fill: #2f7d52; stroke: #205a3a; stroke-width: 0.15; }
  .pad { fill: #e0bd55; }
  .hole { fill: #14301f; }
  .silk { fill: #fff; opacity: .8; text-anchor: middle; dominant-baseline: central; font-weight: 600; }
  .silkmark { fill: #fff; opacity: .9; }
  .part { cursor: pointer; }
  .part .body { fill: var(--c); stroke: #1b1f24; stroke-width: 0.12; }
  .part .body.see { fill-opacity: .55; }
  .part .base { fill: #3a3f46; stroke: #1b1f24; stroke-width: 0.12; }
  .part .metal { fill: #eef0f3; opacity: .85; }
  .part .mark { fill: #23272d; }
  .part .dot { fill: #fff; }
  .part .cap { fill: #fafbfc; stroke: #1b1f24; stroke-width: 0.12; }
  .part .pin { fill: #e0bd55; }
  .part .wire { stroke: #8d949e; stroke-width: 1.3; stroke-linecap: round; fill: none; }
  .part .plus, .part .minus { fill: #fff; font-size: 1.9px; font-weight: 700; text-anchor: middle; }
  .part text.in { fill: #1b1f24; text-anchor: middle; dominant-baseline: central; }
  .part text.in.light { fill: #fff; }
  .ref { font-weight: 700; }
  .lbl .halo { stroke: #fff; stroke-width: 0.5; fill: none; opacity: .75; stroke-linejoin: round; }
  .lbl .lead { stroke: #1b1f24; stroke-width: 0.17; fill: none; stroke-linejoin: round; }
  .lbl .end { fill: #1b1f24; stroke: #fff; stroke-width: 0.1; }
  .lbl .chip { fill: var(--c); stroke: #1b1f24; stroke-width: 0.08; }
  .lbl text { font-size: 1.25px; fill: #1b1f24; }
  .lbl text.val { font-size: 1.1px; fill: #3b4350; }
  svg.dim .part:not(.sel), svg.dim .lbl:not(.sel) { opacity: .2; }
  .part.sel .body, .part.sel .base { stroke: #fff; stroke-width: 0.32; }
  .part.done, .lbl.done { opacity: .38; }
  table { border-collapse: collapse; width: 100%; margin-top: 14px; background: #fff; border: 1px solid #dde1e7; border-radius: 10px; overflow: hidden; }
  th, td { text-align: left; vertical-align: top; padding: 7px 10px; border-top: 1px solid #e8ebf0; }
  th { border-top: 0; font-size: 12px; text-transform: uppercase; letter-spacing: .05em; color: #5a6472; background: #f1f3f6; }
  td.n { color: #5a6472; }
  td:nth-child(3) { white-space: nowrap; }
  tbody tr { cursor: pointer; }
  tbody tr:hover { background: #f4f7fb; }
  tbody tr.sel { background: #fff4cc; }
  tbody tr.done td { color: #8a929e; }
  .sw { display: inline-block; width: 12px; height: 12px; border-radius: 3px; border: 1px solid #1b1f24; margin-right: 7px; vertical-align: -1px; }
  .note { margin-top: 14px; padding: 10px 14px; border-left: 4px solid #e8a23a; background: #fff8e8; border-radius: 6px; max-width: 80ch; }
  .fine { color: #5a6472; font-size: 13px; max-width: 80ch; }
  @media print { body { background: #fff; } tbody tr { cursor: auto; } }
</style>
</head>
<body>
<main>
<h1>Christmas light driver: what to solder where</h1>
<p class="lead">Top side of the board, USB plug on the left, the way the white print on the board reads.
Solder in the order of the table: flat parts first, tall ones last. Click a row or a part to light it up; tick a row when it is done.</p>
<div class="card">
<svg viewBox="83 86.6 71 27.4" role="img" aria-label="Board with every part drawn in its place">
<rect class="board" x="@EX@" y="@EY@" width="@EW@" height="@EH@" rx="1"/>
@SILK@
@PADS@
@PARTS@
@LABELS@
</svg>
</div>
<table>
<thead><tr><th></th><th>#</th><th>Part</th><th>What it is</th><th>How to recognise it</th><th>How it goes on</th></tr></thead>
<tbody>
@ROWS@
</tbody>
</table>
<p class="note"><b>5 V check after step 1.</b> Plug the board into the charger and measure between the two large pads
where C1 will sit. The pad at the <b>+</b> mark (the lower one in this picture) must be +5 V against the other.
If it reads &minus;5 V, stop: do not fit anything else.</p>
<p class="fine">The codes on the resistors are the standard ones for these part numbers; I have not seen the actual parts.
All resistors and C2 go either way round. Only C1, U1, Q1 and Q2 have a direction.
Programming header, from the square pad: 5V, GND, UPDI.</p>
</main>
<script>
const svg = document.querySelector("svg"), rows = [...document.querySelectorAll("tbody tr")];
let sel = null;
function pick(step) {
  sel = sel === step ? null : step;
  svg.classList.toggle("dim", sel !== null);
  document.querySelectorAll("[data-step]").forEach(e => e.classList.toggle("sel", e.dataset.step === sel));
}
rows.forEach(r => {
  r.addEventListener("click", e => { if (e.target.tagName !== "INPUT") pick(r.dataset.step); });
  r.querySelector("input").addEventListener("change", e =>
    document.querySelectorAll(`[data-step="${r.dataset.step}"]`).forEach(x => x.classList.toggle("done", e.target.checked)));
});
svg.querySelectorAll(".part").forEach(p => p.addEventListener("click", () => pick(p.dataset.step)));
</script>
</body>
</html>
"""
page = (PAGE.replace("@EX@", f(edge[0])).replace("@EY@", f(edge[1])).replace("@EW@", f(edge[2])).replace("@EH@", f(edge[3]))
        .replace("@SILK@", "\n".join(silk + marks_svg)).replace("@PADS@", "\n".join(pads_svg))
        .replace("@PARTS@", "\n".join(parts_svg)).replace("@LABELS@", "\n".join(labels_svg)).replace("@ROWS@", "\n".join(rows)))
with open(OUT, "w", encoding="utf-8") as fh:
    fh.write(page)
print("wrote", os.path.normpath(OUT))
