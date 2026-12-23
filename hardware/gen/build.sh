#!/bin/sh
# Regenerates the schematic and board from the two generator scripts, checks them and exports the
# files for ordering. Run from anywhere:  sh hardware/gen/build.sh
set -e
KICAD=/Applications/KiCad/KiCad.app/Contents
CLI=$KICAD/MacOS/kicad-cli
PY=$KICAD/Frameworks/Python.framework/Versions/Current/bin/python3
GEN=$(cd "$(dirname "$0")" && pwd)
HW=$GEN/..
ROOT=$HW/..
TMP=$(mktemp -d)
N=xmas_led_driver

python3 "$GEN/gen_sch.py"
"$CLI" sch erc --severity-all --exit-code-violations -o "$TMP/erc.rpt" "$HW/$N.kicad_sch"
"$CLI" sch export netlist -o "$TMP/$N.net" "$HW/$N.kicad_sch"
"$PY" "$GEN/gen_pcb.py" "$TMP/$N.net"
"$CLI" pcb drc --schematic-parity --severity-all --exit-code-violations -o "$TMP/drc.rpt" "$HW/$N.kicad_pcb"

mkdir -p "$ROOT/docs"
"$PY" "$GEN/gen_boardview.py"

mkdir -p "$ROOT/fab" "$ROOT/docs" "$TMP/gerbers"
"$CLI" pcb export gerbers --layers F.Cu,B.Cu,F.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts \
    --no-protel-ext --subtract-soldermask -o "$TMP/gerbers/" "$HW/$N.kicad_pcb"
"$CLI" pcb export drill --format excellon --excellon-separate-th --excellon-units mm -o "$TMP/gerbers/" "$HW/$N.kicad_pcb"
rm -f "$ROOT/fab/${N}_gerbers.zip"
(cd "$TMP/gerbers" && zip -q "$ROOT/fab/${N}_gerbers.zip" ./*)

"$CLI" sch export bom --fields 'Reference,Value,Footprint,${QUANTITY}' --labels 'Refs,Value,Footprint,Qty' \
    --group-by 'Value,Footprint' --ref-range-delimiter '' -o "$ROOT/fab/bom.csv" "$HW/$N.kicad_sch"
"$CLI" sch export pdf -o "$ROOT/docs/schematic.pdf" "$HW/$N.kicad_sch"
pdftoppm -r 150 -png -singlefile "$ROOT/docs/schematic.pdf" "$ROOT/docs/schematic"
"$CLI" pcb render --width 2000 --height 760 --zoom 2.1 --side top --quality high -o "$ROOT/docs/board_top.png" "$HW/$N.kicad_pcb" >/dev/null
"$CLI" pcb render --width 2000 --height 760 --zoom 2.1 --side bottom --quality high -o "$ROOT/docs/board_bottom.png" "$HW/$N.kicad_pcb" >/dev/null
"$CLI" pcb export pdf --layers F.Cu,F.SilkS,F.Mask,Edge.Cuts --mode-single -o "$TMP/layout.pdf" "$HW/$N.kicad_pcb"
pdftoppm -r 1000 -x 3880 -y 3600 -W 2110 -H 680 -png -singlefile "$TMP/layout.pdf" "$ROOT/docs/board_layout"
rm -rf "$TMP"
echo "ERC 0, DRC 0, schematic parity 0; gerbers in fab/${N}_gerbers.zip"
