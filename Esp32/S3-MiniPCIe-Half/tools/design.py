"""
Single source of truth for the ESP32-S3 half-size Mini PCIe card.

Every part, its symbol, footprint, value and pin->net map lives here.
gen_schematic.py turns this into the .kicad_sch, the schematic is exported to a
netlist by kicad-cli, and gen_pcb.py builds the board from that netlist, so the
schematic and the PCB always agree.

Pin numbers for U1 are ESP32-S3 QFN56 package pins (see datasheet table 2-1).
Pin numbers for J1 are PCI Express Mini Card connector pins (spec r1.2, table 3-6).
"""

PROJECT = "S3-MiniPCIe-Half"
TITLE = "ESP32-S3 Half-Mini PCIe Card"
REV = "A"

FP_R = "Resistor_SMD:R_0402_1005Metric"
FP_C = "Capacitor_SMD:C_0402_1005Metric"
FP_C0603 = "Capacitor_SMD:C_0603_1608Metric"
FP_L = "Inductor_SMD:L_0402_1005Metric"
FP_TP = "TestPoint:TestPoint_Pad_D1.0mm"

# ---------------------------------------------------------------------------
# Parts: ref -> dict(lib_id, value, footprint, pins={pin: net}, extra fields)
# A pin mapped to None gets a no-connect flag.
# ---------------------------------------------------------------------------
PARTS = {}


def part(ref, lib_id, value, footprint, pins, **fields):
    PARTS[ref] = dict(lib_id=lib_id, value=value, footprint=footprint,
                      pins=pins, fields=fields)


def two(ref, kind, value, n1, n2, fp=None, **fields):
    lib = {"R": "Device:R", "C": "Device:C", "L": "Device:L"}[kind]
    fp = fp or {"R": FP_R, "C": FP_C, "L": FP_L}[kind]
    part(ref, lib, value, fp, {"1": n1, "2": n2}, **fields)


# --- U1: ESP32-S3FH4R2 (4 MB flash + 2 MB PSRAM in package, 3.3 V VDD_SPI) ---
u1 = {
    "1": "LNA_IN",
    "2": "VDD3P3_RF", "3": "VDD3P3_RF",
    "4": "CHIP_PU",
    "5": "GPIO0_BOOT",
    "6": "LED_WWAN_N",        # GPIO1
    "7": "LED_WLAN_N",        # GPIO2
    "8": None,                # GPIO3 (strap: JTAG source) - left floating
    "9": "IO4_UIM_PWR",       # GPIO4
    "10": "IO5_UIM_DATA",     # GPIO5
    "11": "IO6_UIM_CLK",      # GPIO6
    "12": "IO7_UIM_RESET",    # GPIO7
    "13": "I2C_SDA",          # GPIO8  -> SMB_DATA
    "14": "I2C_SCL",          # GPIO9  -> SMB_CLK
    "15": "IO10_RSV45",       # GPIO10
    "16": "IO11_RSV47",       # GPIO11
    "17": "IO12_RSV49",       # GPIO12
    "18": "IO13_RSV51",       # GPIO13
    "19": None,               # GPIO14
    "20": "+3V3",             # VDD3P3_RTC
    "21": "IO15_UIM_VPP",     # GPIO15 (XTAL_32K_P, no 32 kHz crystal fitted)
    "22": "IO16_UIM_C8",      # GPIO16 (XTAL_32K_N)
    "23": "IO17_UIM_C4",      # GPIO17
    "24": "W_DISABLE_N",      # GPIO18
    "25": "USB_DN",           # GPIO19
    "26": "USB_DP",           # GPIO20
    "27": "WAKE_N",           # GPIO21
    # 28, 30..35: SPI bus used by the in-package flash/PSRAM - must stay NC
    "28": None, "30": None, "31": None, "32": None, "33": None, "34": None,
    "35": None,
    "29": "VDD_SPI",
    "36": "LED_STATUS",       # SPICLK_N / GPIO48
    "37": None,               # SPICLK_P / GPIO47
    "38": None, "39": None, "40": None, "41": None, "42": None, "43": None,  # GPIO33..38
    "44": None,               # MTCK / GPIO39
    "45": None,               # MTDO / GPIO40
    "46": "+3V3",             # VDD3P3_CPU
    "47": None,               # MTDI / GPIO41
    "48": "LED_WPAN_N",       # MTMS / GPIO42
    "49": "UART_TX",          # U0TXD / GPIO43 -> COEX1
    "50": "UART_RX",          # U0RXD / GPIO44 -> COEX2
    "51": None,               # GPIO45 strap (VDD_SPI voltage) - keep low, NC
    "52": None,               # GPIO46 strap - NC
    "53": "XTAL_N",
    "54": "XTAL_P",
    "55": "+3V3", "56": "+3V3",  # VDDA
    "57": "GND",              # exposed pad
}
part("U1", "MCU_Espressif:ESP32-S3", "ESP32-S3FH4R2",
     "Package_DFN_QFN:QFN-56-1EP_7x7mm_P0.4mm_EP4x4mm_ThermalVias", u1,
     MPN="ESP32-S3FH4R2")

# --- J1: Mini PCIe card edge (half size) ---
GND_PINS = [4, 9, 15, 18, 21, 26, 27, 29, 34, 35, 37, 40, 43, 50]
j1 = {str(p): "GND" for p in GND_PINS}
j1.update({
    "1": "WAKE_N",
    "2": "+3V3", "24": "+3V3", "39": "+3V3", "41": "+3V3", "52": "+3V3",
    "3": "UART_TX",           # COEX1
    "5": "UART_RX",           # COEX2
    "6": None, "28": None, "48": None,   # +1.5V rail unused
    "7": None,                # CLKREQ# (no PCIe function)
    "8": "IO4_UIM_PWR", "10": "IO5_UIM_DATA", "12": "IO6_UIM_CLK",
    "14": "IO7_UIM_RESET", "16": "IO15_UIM_VPP",
    "11": None, "13": None,   # REFCLK-/+
    "23": None, "25": None, "31": None, "33": None,  # PCIe lanes
    "17": "IO16_UIM_C8", "19": "IO17_UIM_C4",
    "20": "W_DISABLE_N",
    "22": "PERST_N",
    "30": "I2C_SCL", "32": "I2C_SDA",
    "36": "USB_DN", "38": "USB_DP",
    "42": "LED_WWAN_N", "44": "LED_WLAN_N", "46": "LED_WPAN_N",
    "45": "IO10_RSV45", "47": "IO11_RSV47", "49": "IO12_RSV49",
    "51": "IO13_RSV51",
    "MP": "GND",
})
part("J1", "Connector:Bus_PCI_Express_Mini", "MiniPCIe_Half_Card",
     "MiniPCIe:MiniPCIe_Half_Card_Edge", j1)

# --- J2: U.FL antenna connector ---
part("J2", "Connector:Conn_Coaxial", "U.FL-R-SMT-1(10)",
     "Connector_Coaxial:U.FL_Hirose_U.FL-R-SMT-1_Vertical",
     {"1": "RF_ANT", "2": "GND"}, MPN="Hirose U.FL-R-SMT-1(10)")

# --- RF pi-match LNA_IN -> 50 ohm -> U.FL (tune on a VNA) ---
two("C14", "C", "DNP", "LNA_IN", "GND",
    Note="Pi-match shunt (chip side), tune")
two("R5", "R", "0R", "LNA_IN", "RF_ANT",
    Note="Pi-match series element, replace with L or C after tuning")
two("C15", "C", "DNP", "RF_ANT", "GND",
    Note="Pi-match shunt (connector side), tune")

# --- 40 MHz crystal ---
part("Y1", "Device:Crystal_GND24", "40MHz 10pF",
     "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm",
     {"1": "XTAL_P_XT", "3": "XTAL_N", "2": "GND", "4": "GND"},
     MPN="40 MHz, CL 10 pF, +/-10 ppm, 3225")
two("R4", "R", "0R", "XTAL_P", "XTAL_P_XT",
    Note="Series element on XTAL_P, fit 24nH if 2.4 GHz harmonics show up")
two("C12", "C", "15pF", "XTAL_P_XT", "GND", Note="Crystal load, tune for 40.000 MHz")
two("C13", "C", "15pF", "XTAL_N", "GND", Note="Crystal load, tune for 40.000 MHz")

# --- Power ---
two("C1", "C", "22uF", "+3V3", "GND", fp=FP_C0603)
two("C2", "C", "10uF", "+3V3", "GND", fp=FP_C0603)
two("C3", "C", "100nF", "+3V3", "GND")
two("L1", "L", "2.0nH", "+3V3", "VDD3P3_RF",
    Note="RF supply filter per Espressif HW design guidelines, >=500mA")
two("C4", "C", "10uF", "VDD3P3_RF", "GND", fp=FP_C0603)
two("C5", "C", "100nF", "VDD3P3_RF", "GND")
two("C6", "C", "100nF", "+3V3", "GND", Note="VDDA pins 55/56")
two("C7", "C", "1uF", "+3V3", "GND", Note="VDDA pins 55/56")
two("C8", "C", "100nF", "+3V3", "GND", Note="VDD3P3_RTC pin 20")
two("C9", "C", "100nF", "+3V3", "GND", Note="VDD3P3_CPU pin 46")
two("C10", "C", "1uF", "VDD_SPI", "GND", Note="VDD_SPI pin 29 (in-package flash)")

# --- Reset / boot ---
two("R1", "R", "10k", "+3V3", "CHIP_PU")
two("C11", "C", "1uF", "CHIP_PU", "GND", Note="CHIP_PU RC delay")
two("R2", "R", "0R", "PERST_N", "CHIP_PU", Note="Host PERST# resets the ESP32, DNP to decouple")
two("R3", "R", "10k", "+3V3", "GPIO0_BOOT")

# --- Status LED ---
two("R6", "R", "1k", "LED_STATUS", "LED_A")
part("D1", "Device:LED", "Green", "LED_SMD:LED_0402_1005Metric",
     {"1": "GND", "2": "LED_A"})

# --- Test pads (bottom side) ---
for ref, net in [("TP1", "GPIO0_BOOT"), ("TP2", "CHIP_PU"), ("TP3", "UART_TX"),
                 ("TP4", "UART_RX"), ("TP5", "+3V3"), ("TP6", "GND")]:
    part(ref, "Connector:TestPoint", net, FP_TP, {"1": net})

# Power flags so ERC knows +3V3 and GND are driven from the card edge
for i, net in enumerate(["+3V3", "GND", "VDD3P3_RF", "VDD_SPI"], 1):
    part(f"#FLG0{i}", "power:PWR_FLAG", "PWR_FLAG", "", {"1": net})
