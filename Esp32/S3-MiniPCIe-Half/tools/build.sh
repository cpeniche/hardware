#!/usr/bin/env bash
# Regenerate footprint, schematic and PCB from tools/design.py, then run ERC + DRC.
# WARNING: overwrites S3-MiniPCIe-Half.kicad_sch and .kicad_pcb. Once you start
# editing them by hand in KiCad, stop using this script (or run only the checks).
set -euo pipefail
cd "$(dirname "$0")/.."
P=S3-MiniPCIe-Half
mkdir -p build

python3 tools/gen_footprint.py
python3 tools/gen_schematic.py
kicad-cli sch upgrade "$P.kicad_sch" >/dev/null
kicad-cli sch export netlist --format kicadsexpr -o build/netlist.net "$P.kicad_sch"
python3 tools/gen_pcb.py build/netlist.net

kicad-cli sch erc --severity-all -o build/erc.rpt "$P.kicad_sch" | tail -1
kicad-cli pcb drc --refill-zones --save-board --schematic-parity --severity-all -o build/drc.rpt "$P.kicad_pcb" | tail -1
