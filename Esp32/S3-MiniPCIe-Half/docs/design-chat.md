# Design chat: ESP32-S3 half-size Mini PCIe card

Conversation with Claude Code that produced this project (2026-12-04).
User messages and Claude's replies; tool calls are summarised in one line each.

---

### 🧑 User

on this directory /home/carlo/NfsShare/Projects/hardware/Esp32 lets build an esp32 board using a mini express pcie board foot print form scratch with a u.lf antenna conector

> 🔧 `change_directory` /home/carlo/NfsShare/Projects/hardware/Esp32

> 🔧 `Bash` `cd /home/carlo/NfsShare/Projects/hardware/Esp32 && ls -la && find . -maxdepth 3 | head -50 && git status 2>&1 `

> 🔧 `Bash` `git log --oneline | head; ls S3-Wroom-2-Carrier/lib/*; cat S3-Wroom-2-Carrier/sym-lib-table S3-Wroom-2-Carrier`

> 🔧 `AskUserQuestion` For the Mini PCIe ESP32 board, should the ESP32 be a bare chip with your own RF match to the U.FL, or a certified module? / Which Mini PCIe card size should the

---

### 🧑 User (sent mid-task)

why do you recommend the esp32-s3?

### 🤖 Claude

I suggested the ESP32-S3 for these reasons:

1. **It suits the Mini PCIe edge.** The S3 has native USB, both USB-OTG and a built-in USB-Serial/JTAG. Its D+/D− pins can go straight to the USB pins on the Mini PCIe edge (pins 36/38). You get flashing, a serial console and debugging over the slot with no USB-UART bridge chip. The original ESP32 has no native USB, so it would need a bridge.
2. **You already use it.** Both existing projects here (`S3-Wroom-2-Carrier`, `S3-N32R8V-Carrier_Module`) are S3-based. The toolchain, pin choices and your symbol library carry over.
3. **It's the most capable option.** It has two cores at 240 MHz, octal PSRAM support and about 45 GPIO. That's useful when the card edge has lots of spare pins to fill.
4. **A chip-down build is well documented.** Espressif publishes hardware design guidelines with a reference layout for the RF match to the antenna. That reference is what the U.FL path would copy. There's an option to cut parts too: the ESP32-S3FH4R2 has flash and PSRAM inside the chip, so you don't need a separate flash IC.

**Where another chip could be better:**
- **ESP32-C6:** It has Wi-Fi 6 plus Thread/Zigbee, uses less power, and comes in a smaller QFN40 that's easier to route. It's single-core at 160 MHz, has fewer GPIO, and has only USB-Serial/JTAG (no OTG). Pick it if Thread/Zigbee or low power matters more than performance.
- **ESP32-C5:** It adds dual-band (2.4 + 5 GHz) Wi-Fi 6. That pairs well with a U.FL and an external dual-band antenna, but the RF match is harder to get right.
- **ESP32-C3:** The cheapest and simplest, but the weakest of the four.

Without a specific radio requirement, I'd go with the S3. Once you choose the chip, I'll use the full-size card (30 × 50.95 mm) and the standard USB + spare-GPIO edge pinout unless you say otherwise.

---

### 🧑 User

ok the esp32-s3 but use the mini pice express card half factor

> 🔧 `propose_branch` 

> 🔧 `Bash` `git switch -c esp32-s3-minipcie-half && L=/usr/share/kicad; grep -n '(symbol "ESP32-S3' $L/symbols/MCU_Espress`

> 🔧 `Bash` `cd /usr/share/kicad/footprints/Connector_PCBEdge.pretty && for f in BUS_PCI_Express_Mini*.kicad_mod; do echo "`

> 🔧 `Bash` `cd /usr/share/kicad/footprints/Connector_PCBEdge.pretty && python3 - <<'EOF'`

> 🔧 `Agent` Read Mini PCIe card spec

> 🔧 `WebSearch` PCI Express Mini Card half size 26.80 mm card edge key notch dimensions mounting holes drawing

> 🔧 `WebSearch` mini pcie card edge footprint kicad gold finger "half" github

> 🔧 `Bash` `D=(scratch)

> 🔧 `Bash` `D=(scratch)

> 🔧 `WebSearch` Mini PCI Express card pin 1 "bottom side" OR "top side" odd even pins card edge

> 🔧 `Agent` Read Mini CEM spec from TI

### 🤖 Claude

I found a copy of the Mini Card spec PDF. I'm pulling the half-card outline, edge-pad and key-notch dimensions from it so the footprint is built from the spec, not guessed.

> 🔧 `Bash` `P=(scratch)

> 🔧 `Bash` `S=(scratch)

> 🔧 `Read` (scratch)/pg16-16.png

> 🔧 `Read` (scratch)/pg17-17.png

> 🔧 `Read` (scratch)/pg18-18.png

> 🔧 `Read` (scratch)/pg20-20.png

> 🔧 `Bash` `S=(scratch)

> 🔧 `Bash` `S=(scratch)

> 🔧 `Bash` `S=(scratch)

### 🤖 Claude

Status: the spec confirms the pinout, the half-card outline, edge pads (odd pins on top) and key position. Next I'll check the 3.3 V current budget and then write the KiCad generator.

> 🔧 `Bash` `S=(scratch)

> 🔧 `Bash` `python3 - <<'EOF'`

### 🤖 Claude

The spec settles the card geometry. Next I'm checking the remaining library symbols, then I'll write the generator script.

> 🔧 `Bash` `cd /usr/share/kicad/symbols; python3 - <<'EOF'`

> 🔧 `Bash` `cd /usr/share/kicad/symbols; python3 - <<'EOF'`

### 🤖 Claude

Spec dimensions are in hand: 1.0 mm card, 30 × 26.8 mm, odd pins on top, key 3.85 mm off centre, Ø2.6 holes 24.2 mm apart. Now I'm writing the generators.

> 🔧 `Bash` `mkdir -p /home/carlo/NfsShare/Projects/hardware/Esp32/S3-MiniPCIe-Half/{tools,lib/MiniPCIe.pretty,docs}; cat /`

> 🔧 `Write` /home/carlo/NfsShare/Projects/hardware/Esp32/S3-MiniPCIe-Half/tools/design.py

> 🔧 `Write` /home/carlo/NfsShare/Projects/hardware/Esp32/S3-MiniPCIe-Half/tools/gen_schematic.py

> 🔧 `Write` /home/carlo/NfsShare/Projects/hardware/Esp32/S3-MiniPCIe-Half/tools/gen_footprint.py

> 🔧 `Bash` `cd /home/carlo/NfsShare/Projects/hardware/Esp32/S3-MiniPCIe-Half && cat > fp-lib-table <<'EOF'`

### 🤖 Claude

Schematic ERC is down to one expected warning (the symbol types the host's UIM_PWR/VPP pins as power outputs) and a missing project file, which I'm adding now.

> 🔧 `Bash` `cat > S3-MiniPCIe-Half.kicad_pro <<'EOF'`

> 🔧 `Bash` `S=(scratch)

> 🔧 `Bash` `sed -i 's|"pattern": "LNA_IN"|"pattern": "/LNA_IN"|; s|"pattern": "RF_ANT"|"pattern": "/RF_ANT"|; s|"pattern":`

### 🤖 Claude

Now the PCB generator. It reads the netlist that kicad-cli exports from the schematic, so the board can't drift from the schematic.

> 🔧 `Write` /home/carlo/NfsShare/Projects/hardware/Esp32/S3-MiniPCIe-Half/tools/gen_pcb.py

> 🔧 `Edit` /home/carlo/NfsShare/Projects/hardware/Esp32/S3-MiniPCIe-Half/tools/gen_pcb.py

> 🔧 `Write` /home/carlo/NfsShare/Projects/hardware/Esp32/S3-MiniPCIe-Half/tools/build.sh

> 🔧 `Bash` `chmod +x tools/build.sh && ./tools/build.sh 2>&1 | tail -15`

> 🔧 `Bash` `grep -E "^\*\*|Found" build/drc.rpt; grep -E "^\[" build/drc.rpt | sed 's/:.*//' | sort | uniq -c | sort -rn`

> 🔧 `Bash` `for k in net_conflict footprint_symbol_mismatch footprint_symbol_field_mismatch hole_clearance clearance isola`

> 🔧 `Bash` `python3 -c "`

> 🔧 `Bash` `python3 - <<'EOF'`

### 🤖 Claude

Progress: the schematic, footprint and placed 4-layer board now generate in one run, and the real electrical DRC errors are gone. I'm clearing the remaining silkscreen and edge-clearance warnings.

> 🔧 `Bash` `for k in silk_overlap silk_over_copper copper_edge_clearance silk_edge_clearance footprint_symbol_mismatch iso`

> 🔧 `Bash` `grep -A3 "^\[silk_overlap" build/drc.rpt | grep "@" | sed 's/@([^)]*): //' | sort | uniq -c | sort -rn | head;`

> 🔧 `Bash` `python3 - <<'EOF'`

> 🔧 `Bash` `for k in silk_over_copper silk_overlap silk_edge; do echo "== $k"; grep -A3 "^\[$k" build/drc.rpt | grep "@" |`

> 🔧 `Bash` `python3 -c "`

> 🔧 `Bash` `python3 - <<'EOF'`

> 🔧 `Bash` `python3 - <<'EOF'`

> 🔧 `Bash` `awk '/^\[silk_over_copper/{c++; if(c%40==1){print; getline; print; getline; print; getline; print; getline; pr`

> 🔧 `Bash` `kicad-cli pcb drc --severity-all --format json -o build/drc.json S3-MiniPCIe-Half.kicad_pcb >/dev/null; python`

> 🔧 `Bash` `python3 - <<'EOF'`

### 🤖 Claude

ERC and DRC show no errors and the schematic and PCB agree. What's left is cosmetic silkscreen warnings and 60 unrouted connections. Now I'm rendering the board to check placement visually.

> 🔧 `Bash` `mkdir -p docs && timeout 180 kicad-cli pcb render --side top --width 1400 --height 1300 --zoom 1 -o docs/rende`

> 🔧 `Read` /home/carlo/NfsShare/Projects/hardware/Esp32/S3-MiniPCIe-Half/docs/render_top.png

### 🤖 Claude

The board geometry looks right: key, shoulders, holes and U.FL position all match the spec. The custom Note/MPN fields are showing on the silkscreen, so I'm hiding them.

> 🔧 `Bash` `python3 - <<'EOF'`

> 🔧 `Read` /home/carlo/NfsShare/Projects/hardware/Esp32/S3-MiniPCIe-Half/docs/render_top.png

> 🔧 `Read` /home/carlo/NfsShare/Projects/hardware/Esp32/S3-MiniPCIe-Half/docs/render_bottom.png

### 🤖 Claude

The renders look right. Now the README and gitignore.

> 🔧 `Write` /home/carlo/NfsShare/Projects/hardware/Esp32/S3-MiniPCIe-Half/README.md

> 🔧 `Bash` `printf '*-backups\n*.lck\n*.bak\n*.kicad_sch-bak\n*.kicad_prl\nfp-info-cache\nbuild/\n__pycache__/\n' > .gitig`

### 🤖 Claude

The ESP32-S3 half-size Mini PCIe board is built as a KiCad project in [S3-MiniPCIe-Half/](S3-MiniPCIe-Half/), on a new branch `esp32-s3-minipcie-half`. Parts are placed and the antenna path is routed, but 60 connections still need routing before you can order boards.

**What's on the board**
- **Chip:** ESP32-S3FH4R2. It has 4 MB flash and 2 MB PSRAM built into the chip, so there's no separate flash chip to fit or route.
- **Clock and power:** a 40 MHz crystal, a filter on the radio's supply, and decoupling caps on every supply pin. It runs from the slot's 3.3 V; the 1.5 V pins are unused.
- **Antenna:** the radio pin goes through a 3-part tuning network (C14, R5, C15) to the U.FL connector, routed as a 50 Ω trace over a solid ground layer.
- **Host connection:**
  - USB D+/D− go straight to the S3's native USB, for flashing and a serial console with no USB-UART chip.
  - The host's PERST# reset line resets the ESP32.
  - UART is on the COEX pins and I2C on the SMBus pins.
  - 13 spare GPIO are on the UIM and reserved pins.
- **Extras:** a status LED and six test pads on the bottom.

**Card shape:** KiCad only includes the host-side socket footprints, so I drew the card edge from the official Mini Card spec (rev 1.2).
- The card is 30 × 26.8 mm and 1.0 mm thick.
- Odd pins are on the top and even pins on the bottom; the key notch is 3.85 mm off centre.
- The 2.6 mm holes are 24.2 mm apart.
- The spec's no-component zones are set up so the design-rule check flags anything placed in them.

**Checks:**
- The design-rule check passes with 0 violations, and the schematic and board match.
- The schematic check leaves one expected warning: KiCad's symbol labels two host pins as power outputs, and here they're just GPIO.
- The 3D renders are in `docs/`.

**Before ordering:**
1. **Route the remaining 60 connections in KiCad.** These are mainly the edge pins to the chip, the crystal and the LED.
2. **Check the antenna trace width** with your board maker's impedance calculator. I set it to 0.16 mm with 0.20 mm gaps, sized for a stack-up like JLC's 1.0 mm 4-layer.
3. **Tune the antenna network on a VNA.** It ships with 0 Ω in series and the two shunt capacitors not fitted, so it works before tuning, just less efficiently. Also tune the crystal caps C12/C13 so the clock is 40.000 MHz.
4. **Print the board 1:1 and test it in a real socket.**
5. **Order at 1.0 mm thick with hard-gold fingers and a 45° bevel.**

The KiCad files are generated by scripts in `tools/`, with all parts and connections defined in `tools/design.py`. Running `tools/build.sh` rebuilds everything and re-runs both checks, but it overwrites the schematic and board files. Once you start routing by hand in KiCad, stop running it.

Sources: [PCI Express Mini Card Electromechanical Spec r1.2 (TI-hosted copy)](https://e2e.ti.com/cfs-file/__key/communityserver-discussions-components-files/138/PCI_5F00_Express_5F00_Mini_5F00_CEM_5F00_12.pdf), [mithro/kicad-mini-pci-express](https://awesome.ecosyste.ms/projects/github.com%2Fmithro%2Fkicad-mini-pci-express), [AllPinouts Mini PCIe](https://allpinouts.org/pinouts/connectors/buses/pci-express-card-and-pci-express-mini-card/), [pinouts.ru Mini PCIe](https://pinouts.ru/Slots/mini_pcie.shtml), [Hilscher half-size cards](https://www.hilscher.com/products/pc-cards-for-industrial-ethernet-fieldbus/mini-pci-express-halfsize), [ThinkPenguin form-factor guide](https://www.thinkpenguin.com/gnu-linux/mini-pci-mini-pci-e-mini-pci-e-half-height-guide-laptop-wifi-cards)

---

### 🧑 User

Commit the working tree changes with a sensible message.

> 🔧 `Bash` `cd /home/carlo/NfsShare/Projects/hardware/Esp32 && git add S3-MiniPCIe-Half && git status --short && git commi`

### 🤖 Claude

I committed the board project to the `esp32-s3-minipcie-half` branch as `81886b0`, "Add ESP32-S3 half-size Mini PCIe card (rev A)". It's local only; nothing has been pushed.

The commit has 15 files: the KiCad project, the card-edge footprint, the generator scripts, the README and the two board renders. Build output (`build/`) and KiCad's per-user settings and cache files are gitignored, so they aren't in it.

Before ordering, the remaining 60 connections still need routing and the antenna match still needs tuning.

---

### 🧑 User

commit these chat too on the project

> 🔧 `export_transcript` 

