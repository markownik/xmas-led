#!/usr/bin/env python3
"""Writes ../xmas_led_driver.kicad_sch from the stock KiCad 10 symbol libraries.

The KiCad files are what counts; this script is kept so the drawing can be regenerated after a
circuit change. Run with any python3, then check with:  kicad-cli sch erc ../xmas_led_driver.kicad_sch
"""
import re
import uuid
from pathlib import Path

SYMDIR = Path("/Applications/KiCad/KiCad.app/Contents/SharedSupport/symbols")
OUT = Path(__file__).resolve().parent.parent / "xmas_led_driver.kicad_sch"
PROJECT = "xmas_led_driver"
NS = uuid.UUID("7b1d1c5e-0000-4000-8000-786d61735f6c")
ROOT = str(uuid.uuid5(NS, "root"))
_count = [0]


def uid(tag):
    _count[0] += 1
    return str(uuid.uuid5(NS, f"{tag}-{_count[0]}"))


def block(text, start):
    """The balanced (...) expression that starts at text[start]."""
    depth, i, in_str = 0, start, False
    while True:
        c = text[i]
        if in_str:
            if c == "\\":
                i += 1
            elif c == '"':
                in_str = False
        elif c == '"':
            in_str = True
        elif c == "(":
            depth += 1
        elif c == ")":
            depth -= 1
            if depth == 0:
                return text[start:i + 1]
        i += 1


def top_properties(sym):
    """{name: text} for the properties directly inside a symbol block."""
    out, i = {}, 0
    while True:
        i = sym.find('\n\t\t(property "', i)
        if i < 0:
            return out
        b = block(sym, i + 3)
        out[re.match(r'\(property "([^"]+)"', b).group(1)] = b
        i += len(b)


LIBS = {}        # "Lib:Name" -> symbol text for lib_symbols
PINS = {}        # "Lib:Name" -> {number: (x, y, unit)}


def use(lib, name):
    key = f"{lib}:{name}"
    if key in LIBS:
        return key
    text = (SYMDIR / f"{lib}.kicad_sym").read_text()
    sym = block(text, text.index(f'\n\t(symbol "{name}"\n') + 2)
    parent = re.search(r'\(extends "([^"]+)"\)', sym)
    if parent:                                  # flatten a derived symbol the way KiCad stores it
        base = block(text, text.index(f'\n\t(symbol "{parent.group(1)}"\n') + 2)
        mine, theirs = top_properties(sym), top_properties(base)
        for pname, ptext in mine.items():
            if pname in theirs:
                base = base.replace(theirs[pname], ptext)
            else:
                last = list(theirs.values())[-1] if pname not in mine or True else None
                base = base.replace(last, last + "\n\t\t" + ptext, 1)
                theirs[pname] = ptext
        sym = base.replace(f'"{parent.group(1)}', f'"{name}')
    pins = {}
    for unit in re.finditer(r'\(symbol "' + re.escape(name) + r'_(\d+)_(\d+)"', sym):
        body = block(sym, unit.start())
        for p in re.finditer(r'\(pin \w+ \w+\s*\(at ([-\d.]+) ([-\d.]+) [-\d.]+\).*?\(number "([^"]*)"', body, re.S):
            pins[p.group(3)] = (float(p.group(1)), float(p.group(2)), int(unit.group(1)))
    LIBS[key] = sym.replace(f'(symbol "{name}"', f'(symbol "{key}"', 1)
    PINS[key] = pins
    return key


def n(v):
    return f"{v:.4f}".rstrip("0").rstrip(".")


items = []       # schematic items, in order
PLACED = {}      # (ref, pin number) -> (x, y)
_pwr = [0, 0]


def prop(name, value, x, y, hide=False, justify=None):
    j = f" (justify {justify})" if justify else ""
    h = "\n\t\t\t(hide yes)" if hide else ""
    return (f'\t\t(property "{name}" "{value}"\n\t\t\t(at {n(x)} {n(y)} 0){h}\n\t\t\t(show_name no)\n'
            f'\t\t\t(do_not_autoplace no)\n\t\t\t(effects (font (size 1.27 1.27)){j})\n\t\t)\n')


def place(lib, name, ref, value, x, y, footprint="", unit=1, mirror_x=False, ref_at=None, val_at=None,
          hide_ref=False, hide_val=False, justify="left", bom=True):
    key = use(lib, name)
    mine = {num: p for num, p in PINS[key].items() if p[2] in (0, unit)}
    for num, (px, py, _) in mine.items():
        PLACED[(ref, num)] = (round(x + px, 4), round(y + (py if mirror_x else -py), 4))
    rx, ry = ref_at or (x + 2.54, y - 1.27)
    vx, vy = val_at or (x + 2.54, y + 1.27)
    s = (f'\t(symbol\n\t\t(lib_id "{key}")\n\t\t(at {n(x)} {n(y)} 0)\n'
         + ("\t\t(mirror x)\n" if mirror_x else "")
         + f'\t\t(unit {unit})\n\t\t(body_style 1)\n\t\t(exclude_from_sim no)\n\t\t(in_bom {"yes" if bom else "no"})\n\t\t(on_board yes)\n'
           f'\t\t(in_pos_files yes)\n\t\t(dnp no)\n\t\t(uuid "{uid(ref)}")\n'
         + prop("Reference", ref, rx, ry, hide_ref, justify)
         + prop("Value", value, vx, vy, hide_val, justify)
         + prop("Footprint", footprint, x, y, True)
         + prop("Datasheet", "~", x, y, True)
         + prop("Description", "", x, y, True))
    for num in mine:
        s += f'\t\t(pin "{num}" (uuid "{uid(ref + num)}"))\n'
    s += (f'\t\t(instances\n\t\t\t(project "{PROJECT}"\n\t\t\t\t(path "/{ROOT}" (reference "{ref}") (unit {unit}))\n'
          f'\t\t\t)\n\t\t)\n\t)\n')
    items.append(s)


def power(name, x, y):
    _pwr[0] += 1
    ref = f"#PWR{_pwr[0]:02d}"
    up = name != "GND"
    place("power", name, ref, name, x, y, hide_ref=True, justify=None,
          ref_at=(x, y + (3.81 if up else 6.35)), val_at=(x, y + (-3.81 if up else 4.445)))


def flag(x, y):
    _pwr[1] += 1
    place("power", "PWR_FLAG", f"#FLG{_pwr[1]:02d}", "PWR_FLAG", x, y, hide_ref=True, hide_val=True,
          justify=None, ref_at=(x, y - 1.905), val_at=(x, y - 3.81))


def wire(*pts):
    for a, b in zip(pts, pts[1:]):
        items.append(f'\t(wire\n\t\t(pts (xy {n(a[0])} {n(a[1])}) (xy {n(b[0])} {n(b[1])}))\n'
                     f'\t\t(stroke (width 0) (type default))\n\t\t(uuid "{uid("w")}")\n\t)\n')


def junction(x, y):
    items.append(f'\t(junction\n\t\t(at {n(x)} {n(y)})\n\t\t(diameter 0)\n\t\t(color 0 0 0 0)\n\t\t(uuid "{uid("j")}")\n\t)\n')


def label(name, x, y, left=False):
    items.append(f'\t(label "{name}"\n\t\t(at {n(x)} {n(y)} {180 if left else 0})\n\t\t(effects (font (size 1.27 1.27)) '
                 f'(justify {"right" if left else "left"} bottom))\n\t\t(uuid "{uid("l")}")\n\t)\n')


def no_connect(x, y):
    items.append(f'\t(no_connect (at {n(x)} {n(y)}) (uuid "{uid("nc")}"))\n')


def note(text, x, y, size=1.27):
    text = text.replace("\\", "\\\\").replace('"', '\\"').replace("\n", "\\n")
    items.append(f'\t(text "{text}"\n\t\t(exclude_from_sim no)\n\t\t(at {n(x)} {n(y)} 0)\n\t\t(effects (font (size {size} {size})) '
                 f'(justify left bottom))\n\t\t(uuid "{uid("t")}")\n\t)\n')


def pin(ref, num):
    return PLACED[(ref, str(num))]


R0805 = "Resistor_SMD:R_0805_2012Metric_Pad1.20x1.40mm_HandSolder"
R1206 = "Resistor_SMD:R_1206_3216Metric_Pad1.30x1.75mm_HandSolder"
FET = ("Transistor_FET", "Q_Dual_NMOS_PMOS_G1S2G2D2S1D1")
SOT6 = "Package_TO_SOT_SMD:SOT-23-6"

# ---- USB power in ---------------------------------------------------------------------------
note("USB 5 V in", 33.02, 40.64, 2)
place("Connector", "USB_A", "J1", "USB-A plug", 40.64, 60.96, "Connector_USB:USB_A_Connfly_DS1098_Horizontal",
      ref_at=(34.29, 48.26), val_at=(34.29, 50.8))
wire(pin("J1", 1), (66.04, 55.88))
power("+5V", 55.88, 53.34); wire((55.88, 53.34), (55.88, 55.88)); junction(55.88, 55.88)
flag(60.96, 53.34); wire((60.96, 53.34), (60.96, 55.88)); junction(60.96, 55.88)
place("Device", "C_Polarized", "C1", "100u 16V", 66.04, 59.69, "Capacitor_SMD:CP_Elec_6.3x5.8")
wire(pin("C1", 2), (66.04, 66.04)); power("GND", 66.04, 66.04)
no_connect(*pin("J1", 2)); no_connect(*pin("J1", 3))
wire(pin("J1", 4), (40.64, 76.2)); wire(pin("J1", "SH"), (38.1, 73.66), (40.64, 73.66)); junction(40.64, 73.66)
wire((40.64, 73.66), (48.26, 73.66)); flag(48.26, 73.66)
power("GND", 40.64, 76.2)
note("D+ and D- are not used: any 5 V USB charger works.", 33.02, 88.9)

# ---- ballast --------------------------------------------------------------------------------
note("Current-setting resistor and H-bridge", 88.9, 33.02, 2)
place("Device", "R", "R1", "1R 0.5W", 91.44, 46.99, R1206, ref_at=(81.28, 45.72), val_at=(81.28, 48.26))
place("Device", "R", "R2", "1R 0.5W", 99.06, 46.99, R1206)
wire(pin("R1", 1), pin("R2", 1)); power("+5V", 95.25, 40.64); wire((95.25, 40.64), (95.25, 43.18)); junction(95.25, 43.18)
wire(pin("R1", 2), pin("R2", 2)); wire((95.25, 50.8), (95.25, 55.88)); junction(95.25, 50.8)
wire((95.25, 55.88), (165.1, 55.88)); label("VBR", 101.6, 55.88)
note("R1 || R2 = 0.5 ohm: sets the LED current (about 0.9 A from 5 V)\nand is the shunt the over-current cut-out measures.", 109.22, 46.99)

# ---- the two half-bridges -------------------------------------------------------------------
def leg(q, x, gate, out, rpull, rx):
    place(*FET, q, "AO6608", x, 66.04, SOT6, unit=2, mirror_x=True, ref_at=(x + 6.35, 64.77), val_at=(x + 6.35, 67.31))
    place(*FET, q, "AO6608", x, 83.82, SOT6, unit=1, ref_at=(x + 6.35, 82.55), val_at=(x + 6.35, 85.09))
    sp, dp, gp = pin(q, 2), pin(q, 4), pin(q, 3)
    sn, dn, gn = pin(q, 5), pin(q, 6), pin(q, 1)
    wire(sp, (sp[0], 55.88)); junction(sp[0], 55.88) if q == "Q1" else None
    wire(dp, dn); junction(dp[0], 74.93); wire((dp[0], 74.93), (dp[0] + 7.62, 74.93)); label(out, dp[0] + 7.62, 74.93)
    gx = gp[0] - 2.54
    wire(gp, (gx, gp[1]), (gx, gn[1]), gn); junction(gx, 74.93)
    wire((gx, 74.93), (gx - 10.16, 74.93)); label(gate, gx - 10.16, 74.93, left=True)
    place("Device", "R", rpull, "100k", rx, 81.28, R0805, ref_at=(rx - 7.62, 80.01), val_at=(rx - 7.62, 82.55))
    wire((rx, 74.93), pin(rpull, 1)); junction(rx, 74.93)
    wire(pin(rpull, 2), (rx, 87.63)); power("GND", rx, 87.63)
    wire(sn, (sn[0], 91.44)); power("GND", sn[0], 91.44)

leg("Q1", 119.38, "GATE_A", "OUT_A", "R3", 106.68)
leg("Q2", 162.56, "GATE_B", "OUT_B", "R4", 149.86)
note("Gate line low: output at VBR (about +5 V). Gate line high: output at GND.\nBoth low or both high = LEDs off, so no pin state can short the supply.\n"
     "R3, R4 hold both lines low while the chip is in reset or being programmed.", 88.9, 107.95)

place("Connector_Generic", "Conn_01x02", "J3", "LED string", 203.2, 74.93,
      "Connector_Wire:SolderWire-0.5sqmm_1x02_P4.6mm_D0.9mm_OD2.1mm", ref_at=(201.93, 69.85), val_at=(201.93, 82.55),
      bom=False)      # two solder pads for the string's wires: nothing to buy
wire(pin("J3", 1), (193.04, 74.93)); label("OUT_A", 193.04, 74.93, left=True)
wire(pin("J3", 2), (193.04, 77.47)); label("OUT_B", 193.04, 77.47, left=True)

# ---- controller -----------------------------------------------------------------------------
note("Controller", 33.02, 96.52, 2)
UY = 127.0
place("MCU_Microchip_ATtiny", "ATtiny402-SS", "U1", "ATtiny402-SSN", 63.5, UY, "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm",
      ref_at=(66.04, UY - 14.6), val_at=(71.12, UY - 14.6))
vdd = pin("U1", 1)
node = (vdd[0], vdd[1] - 2.54)
wire(vdd, node); junction(*node)
place("Device", "R", "R6", "10R", node[0], node[1] - 3.81, R0805, ref_at=(66.04, node[1] - 6.35), val_at=(66.04, node[1] - 4.3))
power("+5V", node[0], node[1] - 7.62)
wire(node, (43.18, node[1])); wire(node, (76.2, node[1])); flag(76.2, node[1]); label("VDD", 67.31, node[1])
place("Device", "C", "C2", "1u", 43.18, node[1] + 3.81, "Capacitor_SMD:C_0805_2012Metric_Pad1.18x1.45mm_HandSolder",
      ref_at=(35.56, node[1] + 2.54), val_at=(35.56, node[1] + 5.08))
wire(pin("C2", 2), (43.18, node[1] + 10.16)); power("GND", 43.18, node[1] + 10.16)
gnd = pin("U1", 8)
wire(gnd, (gnd[0], gnd[1] + 2.54)); power("GND", gnd[0], gnd[1] + 2.54)
for num, name in ((6, "UPDI"), (5, "GATE_A"), (4, "GATE_B"), (2, "SENSE"), (3, "BTN")):
    p = pin("U1", num)
    wire(p, (86.36, p[1])); label(name, 86.36, p[1])
no_connect(*pin("U1", 7))
note("R6 and C2 keep the switching spikes\noff the chip's supply.", 33.02, UY + 30.48)

place("Device", "R", "R5", "10k", 116.84, UY - 2.54, R0805)
wire(pin("R5", 1), (116.84, UY - 8.89)); label("VBR", 116.84, UY - 8.89)
wire(pin("R5", 2), (116.84, UY + 3.81)); label("SENSE", 116.84, UY + 3.81)
note("Current sense", 109.22, UY + 12.7)

place("Switch", "SW_Push", "SW1", "PTS645SM43", 142.24, UY - 2.54, "Button_Switch_SMD:SW_SPST_PTS645Sx43SMTR92",
      ref_at=(142.24, UY - 10.16), val_at=(142.24, UY - 7.62), justify=None)
wire(pin("SW1", 1), (132.08, UY - 2.54)); label("BTN", 132.08, UY - 2.54, left=True)
wire(pin("SW1", 2), (152.4, UY - 2.54), (152.4, UY)); power("GND", 152.4, UY)
note("Mode button", 135.89, UY + 12.7)

place("Connector_Generic", "Conn_01x03", "J2", "UPDI", 182.88, UY - 2.54,
      "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical", ref_at=(181.61, UY - 10.16), val_at=(181.61, UY + 5.08))
wire(pin("J2", 1), (172.72, UY - 5.08), (172.72, UY - 7.62)); power("+5V", 172.72, UY - 7.62)
wire(pin("J2", 2), (162.56, UY - 2.54), (162.56, UY + 2.54)); power("GND", 162.56, UY + 2.54)
wire(pin("J2", 3), (172.72, UY)); label("UPDI", 172.72, UY, left=True)
note("Programming: 1 = +5 V, 2 = GND, 3 = UPDI", 160.02, UY + 12.7)

note("Christmas light driver for a two-wire LED string whose halves are wired back to back.\n"
     "One timer frame is 1 ms: half A may be lit in the first 0.5 ms (OUT_A high, OUT_B low),\n"
     "half B in the second (OUT_B high, OUT_A low). Brightness = pulse length.", 33.02, 175.26)

head = (f'(kicad_sch\n\t(version 20260306)\n\t(generator "eeschema")\n\t(generator_version "10.0")\n\t(uuid "{ROOT}")\n'
        f'\t(paper "A4")\n\t(title_block (title "Christmas light driver, USB H-bridge") (rev "A"))\n')
libs = "\t(lib_symbols\n" + "".join("\t" + s.replace("\n", "\n\t") + "\n" for s in LIBS.values()) + "\t)\n"
tail = '\t(sheet_instances\n\t\t(path "/" (page "1"))\n\t)\n\t(embedded_fonts no)\n)\n'
OUT.write_text(head + libs + "".join(items) + tail)
print("wrote", OUT, "with", len(items), "items")
