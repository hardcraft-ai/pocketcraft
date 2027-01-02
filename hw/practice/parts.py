#!/usr/bin/env python3
"""The two modules KiCad has no drawing of, and the symbols of the ESP32-C5, the ST25R3916B and the ADS1292: pocketcraft.kicad_sym and two footprints, from the makers' documents.

EG25-G: Quectel, EG25-G Hardware Design V1.4, figure 2 (pins) and figure 46 (lands). MGM240P: Silicon Labs, data sheet rev. 1.0, table 6.1
and figure 8.3. Lepton socket, Molex 1050281001: Molex's drawing could not be fetched; four open footprints of others (Digi-Key, Cacophony Project,
Berkeley HCI, G. Davill) agree on these lands within 0.01 mm. Hold them against the drawing before an order. ESP32-C5-WROOM-1: Espressif, datasheet v1.3, figure 3-1.
"""
import re
from pathlib import Path

HERE = Path(__file__).resolve().parent
PRETTY = HERE.parent / "lib" / "pocketcraft.pretty"

EG25 = {1: "WAKEUP_IN", 2: "AP_READY", 4: "W_DISABLE#", 5: "NET_MODE", 6: "NET_STATUS", 7: "VDD_EXT", 10: "USIM_GND", 11: "DBG_RXD", 12: "DBG_TXD",
        13: "USIM_PRESENCE", 14: "USIM_VDD", 15: "USIM_DATA", 16: "USIM_CLK", 17: "USIM_RST", 20: "RESET_N", 21: "PWRKEY", 23: "SD_INS_DET",
        24: "PCM_IN", 25: "PCM_OUT", 26: "PCM_SYNC", 27: "PCM_CLK", 28: "SDC2_DATA3", 29: "SDC2_DATA2", 30: "SDC2_DATA1", 31: "SDC2_DATA0",
        32: "SDC2_CLK", 33: "SDC2_CMD", 34: "VDD_SDIO", 35: "ANT_DIV", 37: "BT_RTS", 38: "BT_TXD", 39: "BT_RXD", 40: "BT_CTS", 41: "I2C_SCL",
        42: "I2C_SDA", 44: "ADC1", 45: "ADC0", 47: "ANT_GNSS", 49: "ANT_MAIN", 57: "VBAT_RF", 58: "VBAT_RF", 59: "VBAT_BB", 60: "VBAT_BB",
        61: "STATUS", 62: "RI", 63: "DCD", 64: "CTS", 65: "RTS", 66: "DTR", 67: "TXD", 68: "RXD", 69: "USB_DP", 70: "USB_DM", 71: "USB_VBUS",
        115: "USB_BOOT", 118: "WLAN_SLP_CLK", 119: "EPHY_RST_N", 120: "EPHY_INT_N", 121: "SGMII_MDATA", 122: "SGMII_MCLK", 123: "SGMII_TX_M",
        124: "SGMII_TX_P", 125: "SGMII_RX_P", 126: "SGMII_RX_M", 127: "PM_ENABLE", 128: "USIM2_VDD", 129: "SDC1_DATA3", 130: "SDC1_DATA2",
        131: "SDC1_DATA1", 132: "SDC1_DATA0", 133: "SDC1_CLK", 134: "SDC1_CMD", 135: "WAKE_ON_WIRELESS", 136: "WLAN_EN", 137: "COEX_UART_RX",
        138: "COEX_UART_TX", 139: "BT_EN"}
for n in (8, 9, 19, 22, 36, 46, 48, 50, 51, 52, 53, 54, 56, 72, *range(85, 113)):
    EG25[n] = "GND"
for n in (3, 18, 43, 55, 113, 114, 116, 117, 140, 141, 142, 143, 144):  # 73 to 84 are not to be drawn
    EG25[n] = "RESERVED"

MG24 = dict(enumerate("GND PB04 PB03 PB02 PB01 PB00 PA00 PA01 PA02 PA03 PA04 PA05 PA06 GND VDD PA07 PA08 PD03 PD02 PD01 PD00 PC00 GND PC01 PC02 PC03 "
                      "PC04 PC05 PC06 PC07 RESETn GND RFOUT GND GND GND".split(), 1))
C5 = dict(enumerate("GND 3V3 EN IO2 IO3 IO0 IO1 IO6 IO7 IO8 IO9 IO10 IO13 IO14 IO28 IO5 IO4 IO27 NC NC IO23 NC IO24 RX0 TX0 IO25 IO26 GND GND".split(), 1))
# ST DS13541 rev. 11, table 3, the QFN column. Pin 33 is the pad under it.
NFC = dict(enumerate("VDD_IO TAD1 VDD_D XTO XTI GND_D VDD_A VDD VDD_RF VDD_TX VDD_AM GND_DR1 RFO1 VDD_DR RFO2 GND_DR2 EXT_LM AAT_A AAT_B I2C_EN VSS RFI1 RFI2 "
                     "AGDC TAD2 GND_A IRQ MCU_CLK BSS SCL MOSI SDA GND_PAD".split(), 1))
# TI SBAS502C, pin functions; the same numbers in both packages. Pins 31 and 32 are a third input, or the breathing signal of the ADS1292R.
ECG = dict(enumerate("PGA1N PGA1P IN1N IN1P IN2N IN2P PGA2N PGA2P VREFP VREFN VCAP1 AVDD AVSS CLKSEL PWDN/RESET START CLK CS DIN SCLK DOUT DRDY DVDD DGND "
                     "GPIO2 GPIO1 VCAP2 RLDINV RLDIN RLDOUT IN3P IN3N".split(), 1))
POWER = {"AVDD", "AVSS", "DVDD", "DGND", "VBAT_RF", "VBAT_BB", "VDD", "3V3", "VDD_IO", "VDD_TX", "VSS"}


def symbol(name, pins, footprint, sheet):
    """A box: supplies and ground on the left, the rest shared between the sides in the order of their numbers."""
    def kind(n):
        return "power_in" if n in POWER or n.startswith("GND") or n == "USIM_GND" else "no_connect" if n in ("NC", "RESERVED") else "bidirectional"
    left = [p for p in sorted(pins) if kind(pins[p]) == "power_in"]
    rest = [p for p in sorted(pins) if p not in left]
    half = max(0, (len(pins) + 1) // 2 - len(left))
    left, right = left + rest[:half], rest[half:]
    top = (max(len(left), len(right)) // 2) * 2.54
    h = top + 2.54
    w = 17.78
    font = "(effects (font (size 1.27 1.27)))"
    out = [f'\t(symbol "{name}" (pin_names (offset 1.016)) (exclude_from_sim no) (in_bom yes) (on_board yes)',
           f'\t\t(property "Reference" "U" (at 0 {h + 2.54:.2f} 0) {font})', f'\t\t(property "Value" "{name}" (at 0 {-h - 2.54:.2f} 0) {font})',
           f'\t\t(property "Footprint" "{footprint if ":" in footprint else "pocketcraft:" + footprint}" (at 0 0 0) (hide yes) {font})',
           f'\t\t(property "Datasheet" "{sheet}" (at 0 0 0) (hide yes) {font})',
           f'\t\t(symbol "{name}_0_1" (rectangle (start {-w} {h:.2f}) (end {w} {-h:.2f}) (stroke (width 0.254) (type default)) (fill (type background))))',
           f'\t\t(symbol "{name}_1_1"']
    for side, x, turn in ((left, -w - 2.54, 0), (right, w + 2.54, 180)):
        for i, p in enumerate(side):
            out.append(f'\t\t\t(pin {kind(pins[p])} line (at {x:.2f} {top - 2.54 * i:.2f} {turn}) (length 2.54) (name "{pins[p]}" {font}) (number "{p}" {font}))')
    return "\n".join(out) + "\n\t\t)\n\t)"


def footprint(name, text, w, h, pads, keep=None, shape="rect"):
    L = [f'(footprint "{name}"', '\t(version 20260206)', '\t(generator "pocketcraft")', '\t(layer "F.Cu")', f'\t(descr "{text}")', '\t(attr smd)',
         f'\t(property "Reference" "REF**" (at 0 {-h / 2 - 1.2:.2f} 0) (layer "F.SilkS") (effects (font (size 0.8 0.8) (thickness 0.12))))',
         f'\t(property "Value" "{name}" (at 0 {h / 2 + 1.4:.2f} 0) (layer "F.Fab") (effects (font (size 0.8 0.8) (thickness 0.12))))']
    ex = max([w / 2] + [abs(p[1]) + p[3] / 2 for p in pads]) + .25
    ey = max([h / 2] + [abs(p[2]) + p[4] / 2 for p in pads]) + .25
    for x, y, layer, t in ((w / 2, h / 2, "F.Fab", .1), (ex, ey, "F.CrtYd", .05)):
        L.append(f'\t(fp_rect (start {-x:.3f} {-y:.3f}) (end {x:.3f} {y:.3f}) (stroke (width {t}) (type solid)) (fill no) (layer "{layer}"))')
    one = next(p for p in pads if p[0] == 1)
    cx, cy = one[1] - one[3] / 2 - .5, one[2]
    L.append(f'\t(fp_circle (center {cx:.3f} {cy:.3f}) (end {cx + .1:.3f} {cy:.3f}) (stroke (width 0.2) (type solid)) (fill no) (layer "F.SilkS"))')
    for n, x, y, pw, ph in pads:
        L.append(f'\t(pad "{n}" smd {shape} (at {x:.3f} {y:.3f}) (size {pw} {ph}) (layers "F.Cu" "F.Mask" "F.Paste"))')
    if keep:
        x0, y0, x1, y1, layers, rule = keep
        L.append(f'\t(zone (net 0) (net_name "") (layers {layers}) (hatch edge 0.5) (connect_pads (clearance 0)) (min_thickness 0.25) '
                 f'(keepout (tracks not_allowed) (vias not_allowed) (pads {rule}) (copperpour not_allowed) (footprints allowed)) '
                 f'(fill (thermal_gap 0.5) (thermal_bridge_width 0.5)) (polygon (pts (xy {x0} {y0}) (xy {x1} {y0}) (xy {x1} {y1}) (xy {x0} {y1}))))')
    (PRETTY / f"{name}.kicad_mod").write_text("\n".join(L) + "\n)\n")


def eg25():
    P = []
    side = [-12.6 + 1.3 * i + (0.5 if i > 6 else 0) for i in range(20)]
    for i, n in enumerate([*range(1, 8), 141, 142, *range(8, 19)]):
        P.append((n, -15.125, side[i], 1.25, .8))
    for i, n in enumerate([*range(54, 47, -1), 144, 143, *range(47, 36, -1)]):
        P.append((n, 15.125, side[i], 1.25, .8))
    for i in range(20):
        x = -12.15 + 1.3 * i
        P.append(([114, 113, 72, *range(71, 54, -1)][i], x, -13.625, .8, 1.25))
        P.append(([116, 115, 19, *range(20, 37)][i], x, 13.625, .8, 1.25))
    for i in range(12):
        P.append((129 + i, -13, -11 + 2 * i, 1.1, 1.1))
        P.append((117 + i, -11, -11 + 2 * i, 1.1, 1.1))
    for x, rows in ((-8.2, (108, 109, 110, 111, 112)), (-5.0, (103, 104, 105, 106, 107)), (-1.6, (99, 100, None, 101, 102)),
                    (1.6, (95, 96, None, 97, 98)), (5.0, (90, 91, 92, 93, 94)), (8.2, (85, 86, 87, 88, 89))):
        for i, n in enumerate(rows):
            if n:
                P.append((n, x, -9.6 + 4.8 * i, 2.0, 3.0))
    assert sorted(p[0] for p in P) == sorted(EG25), "every pin once"
    footprint("Quectel_EG25-G", "Quectel EG25-G, 32 x 29 x 2.4 mm, lands from figure 46 of its hardware design V1.4; nothing in the middle", 32, 29, P,
              (-3.2, -2.45, 3.3, 2.45, '"F.Cu"', "not_allowed"))


def mgm240():
    P = [(i + 1, -5.65, -6.8 + i, 2.4, .6) for i in range(14)] + [(15 + i, -3.5 + i, 6.7, .6, 2.4) for i in range(8)]
    P += [(36 - i, 5.65, -6.8 + i, 2.4, .6) for i in range(14)]
    footprint("SiliconLabs_MGM240P", "Silicon Labs MGM240P, 12.9 x 15 x 2.2 mm, lands from figure 8.3 of its data sheet; no copper under the antenna on any layer",
              12.9, 15, P, (-4.4, -7.5, 4.4, -2.7, '"*.Cu"', "allowed"), "oval")


def earpiece():
    """Same Sky CMR-15062S-67, drawing of 18 April 2025: the lands its two springs press on. Nothing is soldered, so no paste."""
    footprint("SameSky_CMR-15062S-67", "Same Sky CMR-15062S-67 receiver, 15 x 6 x 2.3 mm with its springs pressed", 15, 6,
              [(1, -6.75, 2.0, 1.7, 2.5), (2, 6.75, 2.0, 1.7, 2.5)])
    f = PRETTY / "SameSky_CMR-15062S-67.kicad_mod"
    f.write_text(f.read_text().replace(' "F.Paste")', ")"))


def lepton():
    """Socket of a FLIR Lepton: 32 contacts inside, 36 lands of the metal shell outside, which are ground and carry the number of ground pin 1."""
    row = [-3.15 + .9 * i for i in range(8)]
    P = [(1 + i, -4.31, v, .84, .5) for i, v in enumerate(row)] + [(9 + i, v, 4.31, .5, .84) for i, v in enumerate(row)]
    P += [(24 - i, 4.31, v, .84, .5) for i, v in enumerate(row)] + [(32 - i, v, -4.31, .5, .84) for i, v in enumerate(row)]
    for s in (-5.305, 5.305):
        for v, long in [(-3.825, 1.1), (3.825, 1.1)] + [(-2.7 + .9 * i, .65) for i in range(7)]:
            P += [(1, s, v, .65, long), (1, v, s, long, .65)]
    footprint("Molex_1050281001_Lepton", "Socket Molex 1050281001 with a FLIR Lepton 2.5, 3.1R or 3.5 in it: 11.8 x 12.7 x 7.14 mm together", 11.8, 12.7, P)


def guvb():
    """UV-B photodiode: lands from the maker's drawing, pad 1 the cathode."""
    footprint("Genicom_GUVB-S11SD", "UV-B photodiode Genicom GUVB-S11SD, 2.8 x 3.5 x 1.9 mm", 2.8, 3.5, [(1, 0, -1.5, 2.3, 1.3), (2, 0, 1.5, 2.3, 1.3)])


def spring():
    """Antenna spring contact, from its maker's drawing: the land 2.1 x 1.5, its middle the origin; the base ends at x = 1.05, the spring reaches to
    x = -2.45, and the tip stands at x = 0.15."""
    name = "Spring_contact_BW0019_3.5x1.5_H4.3"
    footprint(name, "Antenna spring contact BAT WIRELESS BW0019CG-L3.5W1.5H4.3, free 4.3 mm, working height 3.5 mm, 3.0 mm at least", 2.1, 1.5, [(1, 0, 0, 2.1, 1.5)])
    f = PRETTY / f"{name}.kicad_mod"
    s = f.read_text().replace("(fp_rect (start -1.050 -0.750)", "(fp_rect (start -2.450 -0.750)").replace("(fp_rect (start -1.300 -1.000)", "(fp_rect (start -2.700 -1.000)")
    s = re.sub(r"\t\(fp_circle [^\n]*\n", '\t(fp_circle (center 0.15 0) (end 0.50 0) (stroke (width 0.1) (type solid)) (fill no) (layer "F.Fab"))\n', s)
    f.write_text(s)


if __name__ == "__main__":
    spring()
    lepton()
    guvb()
    eg25()
    mgm240()
    earpiece()
    body = [symbol("EG25-G", EG25, "Quectel_EG25-G", "https://www.quectel.com/product/lte-eg25-g"),
            symbol("MGM240P", MG24, "SiliconLabs_MGM240P", "https://www.silabs.com/wireless/zigbee/efr32mg24-series-2-modules"),
            symbol("ESP32-C5-WROOM-1", C5, "ESP32-C5-WROOM-1", "https://documentation.espressif.com/esp32-c5-wroom-1_wroom-1u_datasheet_en.pdf"),
            symbol("ST25R3916B", NFC, "Package_DFN_QFN:VQFN-32-1EP_5x5mm_P0.5mm_EP3.5x3.5mm_ThermalVias", "https://www.st.com/resource/en/datasheet/st25r3916b.pdf"),
            symbol("ADS1292", ECG, "Package_QFP:TQFP-32_5x5mm_P0.5mm", "https://www.ti.com/lit/ds/symlink/ads1292.pdf")]
    (HERE / "pocketcraft.kicad_sym").write_text('(kicad_symbol_lib\n\t(version 20251024)\n\t(generator "pocketcraft")\n' + "\n".join(body) + "\n)\n")
    print("written", len(EG25), len(MG24), len(C5))
