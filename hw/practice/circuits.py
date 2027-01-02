"""The circuits of the five boards as data: parts, nets, what stays open, what belongs together.

Practice circuits. They use the parts and pins chosen so far and are complete enough to place and route, but nobody has built one:
draw.py makes the schematics from them. A net is a name and its pins; "U1.VDD" is every pin of U1 with that name.
"""

R4, C4, C6, C8 = ("Resistor_SMD:R_0402_1005Metric", "Capacitor_SMD:C_0402_1005Metric", "Capacitor_SMD:C_0603_1608Metric",
                  "Capacitor_SMD:C_0805_2012Metric")
PLUG, SOCKET = "pocketcraft:Hirose_DF40C-60DP-0.4V_2x30_P0.40mm", "pocketcraft:Hirose_DF40HC-3.0-60DS-0.4V_2x30_P0.40mm"
R6 = "Resistor_SMD:R_0603_1608Metric"
UFL = ("Connector:Conn_Coaxial_Small", "Connector_Coaxial:U.FL_Hirose_U.FL-R-SMT-1_Vertical", "U.FL")
NMOS = ("Transistor_FET:DMG1012T", "", "DMG1012T")
L8 = "Inductor_SMD:L_1008_2520Metric"
EEPROM = ("Memory_EEPROM:24AA025E-OT", "", "24AA025E48")
SCREW = ("Mechanical:MountingHole", "MountingHole:MountingHole_2.2mm_M2", "M2")
USBC = ("Connector:USB_C_Receptacle_USB2.0_16P", "Connector_USB:USB_C_Receptacle_GCT_USB4105-xx-A_16P_TopMnt_Horizontal", "USB4105")


def r(v, fp=R4):
    return ("Device:R", fp, v)


def c(v, fp=C4):
    return ("Device:C", fp, v)


def tp(v):
    return ("Connector:TestPoint", "TestPoint:TestPoint_Pad_D1.0mm", v)


def wire(v):
    return ("Connector:TestPoint", "TestPoint:TestPoint_THTPad_D1.0mm_Drill0.5mm", v)


# The board-to-board connectors: 60 contacts of 0.3 A. Supplies and ground are the same read from either end (n and 61 - n).
def link(power, ground, **signals):
    """power: {net: contacts}, one end; the other end is mirrored. signals: net = contact."""
    m = {}
    for net, pins in [*power.items(), ("GND", ground)]:
        for p in pins:
            m[p] = m[61 - p] = net
    for net, p in signals.items():
        for q in (p if isinstance(p, tuple) else (p,)):
            assert q not in m, (net, q, m.get(q))
            m[q] = net
    return m


LINKS = {
    "modem": link({"VBAT_4G": range(5, 11)}, (1, 2, 3, 4, 11, 12), M_TXD=14, M_RXD=16, M_RTS=18, M_CTS=20, GND=(22, 30, 38, 21, 29, 37, 45),
                  PCM_CLK=24, PCM_SYNC=26, PCM_DOUT=28, PCM_DIN=32, M_PWRKEY=34, M_RESET=36, M_WDIS=40, M_STATUS_N=42,
                  I2C2_SCL=44, I2C2_SDA=46, **{"+3V3": (13, 15)}),
    "radio": link({"+3V3_RF": range(5, 11)}, (1, 2, 3, 4, 11, 12), ESP_SCK=14, GND=(16, 20, 28, 15, 23, 31, 39, 47), ESP_MISO=18, ESP_MOSI=22, ESP_CS=24,
                  ESP_HS=26, ESP_DR=30, ESP_EN=32, ESP_BOOT=34, ESP_TXD=36, ESP_RXD=38,
                  ZB_TXD=17, ZB_RXD=19, ZB_CTS=21, ZB_RTS=25, ZB_RESET=27, ZB_SWDIO=29, ZB_SWCLK=33, I2C2_SCL=44, I2C2_SDA=46),
    "theme": link({"+3V3_TH": range(5, 9)}, (1, 2, 3, 4, 11, 12), I2C2_SCL=14, I2C2_SDA=16, GND=(18, 26, 34, 17, 25, 33), TH_INT1=20, TH_INT2=22, TH_ADC=24,
                  TH_SCK=28, TH_MISO=30, TH_MOSI=32, TH_CS=36),
    "ports": link({"VBUS_IN": range(1, 7), "CAN_5V": range(13, 16)}, range(7, 13), VBUS_PER=(16, 17, 44, 45),
                  PWR_CC1=18, PWR_CC2=20, PWR_DP=42, PWR_DM=40,  # the pair beside the charger
                  GND=(19, 26, 27, 32, 33, 38, 39), USB_DP=28, USB_DM=30,
                  CAN_H=34, CAN_L=36, SPK_P=(23, 25), SPK_N=(29, 31), NFC_IRQ=35, NFC_SCL=37, NFC_SDA=21, I2C2_SCL=22, I2C2_SDA=24, **{"+3V3": (41, 43)}),
}


def nets(text, *more):
    """One net a line: its name, then its pins."""
    d = {}
    for line in text.strip().splitlines():
        line = (" " + line).split(" #")[0].split()
        if line:
            d.setdefault(line[0], []).extend(line[1:])
    for ref, side in more:
        for p, n in side.items():
            d.setdefault(n, []).append(f"{ref}.{p}")
    return d


BOARDS = {}

BOARDS["modem"] = {
    "title": "PocketCraft 4G board (practice)",
    "layers": 4,
    "parts": {
        "J1": ("Connector_Generic_MountingPin:Conn_02x30_Odd_Even_MountingPin", PLUG, "DF40C-60DP"),
        "U1": ("pocketcraft:EG25-G", "", "EG25-G"),
        "U2": ("sc:TXS0108EPWR", "", ""), "U3": EEPROM,
        "J2": ("Connector:SIM_Card_Shielded", "Connector_Card:nanoSIM_GCT_SIM8060-6-0-14-00", "SIM8060"),
        "D1": ("Power_Protection:SRV05-4", "", "SRV05-4"),
        "J3": UFL, "J4": UFL, "J5": UFL,
        "Q1": NMOS, "Q2": NMOS, "Q3": NMOS, "Q4": NMOS,
        "C1": c("100u", "Capacitor_SMD:C_1206_3216Metric"), "C2": c("100u", "Capacitor_SMD:C_1206_3216Metric"), "C3": c("100n"), "C4": c("33p"), "C5": c("10p"),
        "C6": c("1u"), "C7": c("100n"), "C8": c("100n"), "C9": c("100n"), "C10": c("100n"),
        "C11": c("33p"), "C12": c("33p"), "C13": c("33p"),
        "R1": r("22"), "R2": r("22"), "R3": r("22"), "R4": r("15k"), "R5": r("100k"), "R6": r("100k"), "R7": r("100k"), "R8": r("10k"),
        "R9": r("0"), "C14": c("DNP"), "C15": c("DNP"), "R10": r("0"), "R11": r("0"),
        "TP1": tp("USB_DP"), "TP2": tp("USB_DM"), "TP3": tp("USB_VBUS"), "TP4": tp("USB_BOOT"), "TP5": tp("VDD_EXT"),
        "H1": SCREW,
    },
    "nets": nets("""
        VBAT_4G   U1.VBAT_RF U1.VBAT_BB C1.1 C2.1 C3.1 C4.1 C5.1
        GND       U1.GND U1.USIM_GND C1.2 C2.2 C3.2 C4.2 C5.2 C6.2 C7.2 C8.2 C9.2 C10.2 C11.2 C12.2 C13.2 C14.2 C15.2 J1.MP
        GND       J2.GND J2.SH D1.2 U2.GND U3.V_{SS} U3.A0 U3.A1 J3.2 J4.2 J5.2 Q1.S Q2.S Q3.S Q4.S R5.2 R6.2 R7.2
        +3V3      U2.VCCB C8.1 U3.V_{CC} C10.1
        M_1V8     U1.VDD_EXT U2.VCCA C6.1 C7.1 TP5.1 R8.1
        M_OE      U2.OE R8.2
        M_TXD_1V8 U1.RXD U2.A1
        M_RXD_1V8 U1.TXD U2.A2
        M_RTS_1V8 U1.RTS U2.A3
        M_CTS_1V8 U1.CTS U2.A4
        PCM_CLK_1V8  U1.PCM_CLK U2.A5
        PCM_SYNC_1V8 U1.PCM_SYNC U2.A6
        PCM_DIN_1V8  U1.PCM_OUT U2.A7
        PCM_DOUT_1V8 U1.PCM_IN U2.A8
        M_TXD     U2.B1
        M_RXD     U2.B2
        M_RTS     U2.B3
        M_CTS     U2.B4
        PCM_CLK   U2.B5
        PCM_SYNC  U2.B6
        PCM_DIN   U2.B7
        PCM_DOUT  U2.B8
        M_PWRKEY  Q1.G R5.1
        PWRKEY    U1.PWRKEY Q1.D
        M_RESET   Q2.G R6.1
        RESET_N   U1.RESET_N Q2.D
        M_STATUS  U1.STATUS Q3.G
        M_STATUS_N Q3.D
        M_WDIS    Q4.G R7.1
        W_DISABLE U1.W_DISABLE# Q4.D
        SIM_VDD   U1.USIM_VDD J2.VCC C9.1 R4.1 D1.5
        SIM_DATA_M U1.USIM_DATA R1.1 R4.2
        SIM_CLK_M U1.USIM_CLK R2.1
        SIM_RST_M U1.USIM_RST R3.1
        SIM_DATA  R1.2 J2.I/O D1.1 C11.1
        SIM_CLK   R2.2 J2.CLK D1.3 C12.1
        SIM_RST   R3.2 J2.RST D1.4 C13.1
        ANT_MAIN_M U1.ANT_MAIN R9.1 C14.1
        ANT_MAIN  R9.2 C15.1 J3.1
        ANT_GNSS_M U1.ANT_GNSS R10.1
        ANT_GNSS  R10.2 J4.1
        ANT_DIV_M U1.ANT_DIV R11.1
        ANT_DIV   R11.2 J5.1
        M_USB_DP  U1.USB_DP TP1.1
        M_USB_DM  U1.USB_DM TP2.1
        M_USB_VBUS U1.USB_VBUS TP3.1
        M_USB_BOOT U1.USB_BOOT TP4.1
        I2C2_SCL  U3.SCL
        I2C2_SDA  U3.SDA
        """, ("J1", LINKS["modem"])),
    "fed": ["GND", "+3V3", "VBAT_4G", "SIM_VDD", "M_1V8"],
    "open": ["U1", "J1", "J2", "D1"],
    "back": "U2 U3 D1 Q1 Q2 Q3 Q4 C3 C4 C5 C6 C7 C8 C9 C10 C11 C12 C13 R1 R2 R3 R4 R5 R6 R7 R8",
    "under": ["U1"],
    "groups": {"vbat": "C1 C2 C3 C4 C5", "sim": "J2 D1 C9 C11 C12 C13 R1 R2 R3 R4", "levels": "U2 C7 C8 R8", "antmain": "J3 R9 C14 C15",
               "antgnss": "J4 R10", "antdiv": "J5 R11"},
    "fixed": {"J1": (17.0, 53.0, "B", 0), "U1": (17.0, 33.6, "F", -90), "J2": (9.35, 58.15, "F", 0), "H1": (29.5, 62.0, "F", 0)},
    "classes": {"Supply 2A": (["VBAT_4G"], 0.6), "RF50": (["ANT_*"], "50"), "Supply": (["+3V3", "M_1V8", "SIM_VDD", "GND"], 0.25)},
    "planes": ["GND", "GND"],
}

BOARDS["radio"] = {
    "title": "PocketCraft radio board (practice)",
    "layers": 4,
    "parts": {
        "J1": ("Connector_Generic_MountingPin:Conn_02x30_Odd_Even_MountingPin", PLUG, "DF40C-60DP"),
        "U1": ("pocketcraft:ESP32-C5-WROOM-1", "", "ESP32-C5-WROOM-1-N8R8"), "U2": ("pocketcraft:MGM240P", "", "MGM240PB32VNA"), "U3": EEPROM,
        "C1": c("22u", C6), "C2": c("100n"), "C3": c("1u"), "C4": c("10u", C6), "C5": c("100n"), "C6": c("100n"), "C7": c("22u", C6),
        "R1": r("10k"), "R2": r("10k"), "R3": r("10k"), "R4": r("33"), "R5": r("33"),
        "TP1": tp("ESP_TXD"), "TP2": tp("ESP_RXD"), "H1": SCREW,
    },
    "nets": nets("""
        +3V3_RF   U1.3V3 U2.VDD U3.V_{CC} C1.1 C2.1 C4.1 C5.1 C6.1 C7.1 R1.1 R2.1 R3.1
        GND       U1.GND U2.GND U3.V_{SS} U3.A1 C1.2 C2.2 C3.2 C4.2 C5.2 C6.2 C7.2 J1.MP
        ESP_EN    U1.EN R1.2 C3.1
        ESP_BOOT  U1.IO28 R2.2
        ESP_27    U1.IO27 R3.2
        ESP_SCK   R4.1
        ESP_SCK_R R4.2 U1.IO6
        ESP_MISO  R5.1
        ESP_MISO_R R5.2 U1.IO2
        ESP_MOSI  U1.IO7
        ESP_CS    U1.IO10
        ESP_HS    U1.IO4
        ESP_DR    U1.IO5
        ESP_TXD   U1.RX0 TP1.1
        ESP_RXD   U1.TX0 TP2.1
        ZB_TXD    U2.PA06
        ZB_RXD    U2.PA05
        ZB_CTS    U2.PA07
        ZB_RTS    U2.PA08
        ZB_RESET  U2.RESETn
        ZB_SWDIO  U2.PA02
        ZB_SWCLK  U2.PA01
        I2C2_SCL  U3.SCL
        I2C2_SDA  U3.SDA
        """, ("J1", LINKS["radio"]), ("U3", {"A0": "+3V3_RF"})),
    "fed": ["GND", "+3V3_RF"],
    "open": ["U1", "U2", "J1"],
    "back": "U3 C1 C2 C3 C4 C5 C6 C7 R1 R2 R3 R4 R5",
    "under": ["U1"],
    "groups": {"esp": "C1 C2 C3 R1 R2 R3 R5", "mg24": "U2 C4 C5"},
    "fixed": {"J1": (20.0, 81.5, "B", 0), "U1": (15.75, 76.35, "F", 90), "U2": (16.7, 93.2, "F", 90), "H1": (29.5, 96.0, "F", 0)},
    "classes": {"Supply 1A": (["+3V3_RF"], 0.4), "Supply": (["GND"], 0.25)},
    "planes": ["GND", "+3V3_RF"],
}

BOARDS["theme"] = {
    "title": "PocketCraft theme board: light and UV (practice)",
    "layers": 4,
    "parts": {
        "J1": ("Connector_Generic_MountingPin:Conn_02x30_Odd_Even_MountingPin", PLUG, "DF40C-60DP"),
        "U1": ("sc:AS7341-DLGM", "", ""), "U2": ("Regulator_Linear:TLV75518PDBV", "", "TLV75518"), "U3": EEPROM,
        "J2": ("Connector_Generic_MountingPin:Conn_01x04_MountingPin", "Connector_JST:JST_SH_SM04B-SRSS-TB_1x04-1MP_P1.00mm_Horizontal", "Qwiic"),
        "Q1": NMOS, "Q2": NMOS, "Q3": NMOS,
        "D1": ("Device:LED", "LED_SMD:LED_0603_1608Metric", "white"),
        "R1": r("4k7"), "R2": r("4k7"), "R3": r("10k"), "R4": r("10k"), "R5": r("33"),
        "C1": c("1u"), "C2": c("1u"), "C3": c("100n"), "C4": c("10u", C6), "C5": c("100n"), "C6": c("100n"), "H1": SCREW,
    },
    "nets": nets("""
        +3V3_TH   U2.IN U2.EN C1.1 C5.1 C6.1 C4.1 U3.V_{CC} U3.A1 J2.2 R4.1 D1.A
        GND       U1.GND U1.PGND U2.GND U3.V_{SS} U3.A0 J2.1 J2.MP C1.2 C2.2 C3.2 C4.2 C5.2 C6.2 J1.MP
        +1V8      U2.OUT C2.1 C3.1 U1.VDD R1.1 R2.1 R3.1 Q1.G Q2.G Q3.G
        SCL_1V8   U1.SCL R1.2 Q1.S
        SDA_1V8   U1.SDA R2.2 Q2.S
        INT_1V8   U1.INT R3.2 Q3.S
        I2C2_SCL  Q1.D J2.4 U3.SCL
        I2C2_SDA  Q2.D J2.3 U3.SDA
        TH_INT1   Q3.D R4.2
        LED_K     D1.K R5.1
        LED_DRV   R5.2 U1.LDR
        """, ("J1", LINKS["theme"])),
    "fed": ["GND", "+3V3_TH"],
    "open": ["U1", "U2", "J1"],
    "single": ["TH_INT2", "TH_ADC", "TH_SCK", "TH_MISO", "TH_MOSI", "TH_CS"],  # for other themes
    "groups": {"light": "U1 C3 D1 R5", "ldo": "U2 C1 C2", "shift": "Q1 Q2 Q3 R1 R2 R3 R4"},
    "edges": {"J2": "left"},
    "fixed": {"J1": (13.0, 121.5, "B", 0), "H1": (29.5, 122.5, "F", 0), "U1": (11.0, 107.0, "F", 0)},
    "classes": {"Supply": (["+3V3_TH", "+1V8", "GND"], 0.25)},
    "planes": ["GND", "+3V3_TH"],
}

BOARDS["thermal"] = {
    # The theme board's place and connector, another board: a FLIR Lepton 3.5 in its socket. Its supplies: 1.2 V for its logic, 2.8 V for the sensor,
    # 3.0 V for its pins and the shutter (310 mA at most), each from a regulator of its own, as its maker advises for the last two.
    # The processor's 3.3 V signals come down to 3.0 V through dividers and transistors. Reset and power-down are open drain: TH_INT1 and TH_MOSI,
    # which the camera's video port does not use.
    "title": "PocketCraft thermal board: FLIR Lepton (practice)",
    "place": "theme",
    "layers": 4,
    "parts": {
        "J1": ("Connector_Generic_MountingPin:Conn_02x30_Odd_Even_MountingPin", PLUG, "DF40C-60DP"),
        "U1": ("Sensor_Optical:Flir_LEPTON", "pocketcraft:Molex_1050281001_Lepton", "Lepton 3.5 in 1050281001"),
        "U2": ("Regulator_Linear:TLV75530PDBV", "", "TLV75530"), "U3": EEPROM, "U4": ("Regulator_Linear:TLV75512PDBV", "", "TLV75512"),
        "U5": ("Regulator_Linear:AP2127K-2.8", "", "AP2127K-2.8"),
        "Y1": ("Oscillator:ECS-2520MV-xxx-xx", "", "25 MHz"),
        "Q1": NMOS, "Q2": NMOS,
        "R1": r("4k7"), "R2": r("4k7"), "R3": r("10k"), "R4": r("100k"), "R5": r("100"), "R6": r("1k"), "R7": r("100"), "R8": r("1k"), "R9": r("22"),
        "R10": r("22"), "R11": r("22"),
        "C1": c("10u", C6), "C2": c("10u", C6), "C3": c("10u", C6), "C4": c("100n"), "C5": c("1u"), "C6": c("1u"), "C7": c("100n"), "C8": c("1u"), "C9": c("1u"),
        "C10": c("100n"), "C11": c("100n"), "C12": c("100n"), "C13": c("100n"), "H1": SCREW,
    },
    "nets": nets("""
        +3V3_TH   U2.IN U2.EN U4.IN U4.EN U5.VIN U5.EN C1.1 C5.1 C8.1 U3.V_{CC} U3.A1 C12.1
        GND       U1.GND U1.SPI_MOSI U2.GND U4.GND U5.GND U3.V_{SS} U3.A0 Y1.GND J1.MP R6.2 R8.2
        GND       C1.2 C2.2 C3.2 C4.2 C5.2 C6.2 C7.2 C8.2 C9.2 C10.2 C11.2 C12.2 C13.2
        +3V0      U2.OUT C2.1 C3.1 C4.1 U1.VDDIO R1.1 R2.1 R3.1 R4.1 Q1.G Q2.G Y1.VDD Y1.Tri-State C11.1
        +1V2      U4.OUT C6.1 C7.1 U1.VDDC
        +2V8      U5.VOUT C9.1 C10.1 U1.VDD
        L_SCL     U1.SCL R1.2 Q1.S
        L_SDA     U1.SDA R2.2 Q2.S
        I2C2_SCL  Q1.D U3.SCL
        I2C2_SDA  Q2.D U3.SDA
        TH_INT1   U1.RESET_L R3.2 C13.1
        TH_MOSI   U1.PWR_DWN_L R4.2
        TH_SCK    R5.1
        L_SCK     R5.2 R6.1 U1.SPI_CLK
        TH_CS     R7.1
        L_CS      R7.2 R8.1 U1.SPI_CS_L
        L_MISO    U1.SPI_MISO R9.1
        TH_MISO   R9.2
        L_VSYNC   U1.GPIO3 R10.1
        TH_INT2   R10.2
        L_CLK_R   Y1.OUT R11.1
        L_CLK     R11.2 U1.MASTER_CLK
        """, ("J1", LINKS["theme"])),
    "fed": ["GND", "+3V3_TH"],
    "open": ["U1", "U2", "U4", "U5", "J1"],
    "single": ["TH_ADC"],
    "groups": {"io": "U2 C1 C2", "core": "U4 C5 C6", "sensor": "U5 C8 C9", "lepton": "U1 C3 C4 C7 C10 C13 R3 R4 R9 R10", "clock": "Y1 C11 R11",
               "shift": "Q1 Q2 R1 R2", "spi": "R5 R6 R7 R8", "id": "U3 C12"},
    # The regulators' heat stands as far from the camera as the board allows.
    "fixed": {"J1": (13.0, 121.5, "B", 0), "H1": (29.5, 122.5, "F", 0), "U1": (25.4, 108.6, "F", 0)},
    "classes": {"Supply": (["+3V3_TH", "+3V0", "+1V2", "+2V8", "GND"], 0.3)},
    "planes": ["GND", "+3V3_TH"],
}

BOARDS["body"] = {
    # The theme board's place and connector again, for experiments on oneself: light reflected from a finger, and three electrodes for an ECG.
    # The electrodes are screws in the case's walls; each has a wire to W1 to W3. U4 takes LA - RA and LL - RA.
    # 100k in each line and low-leakage diodes behind it. Three electrodes leave none to drive the body with, so the amplifier for that (RLDOUT) sets
    # the level through 10M to each line; or U4 puts it on the LL electrode by itself (RLDIN), which leaves LA - RA alone.
    "title": "PocketCraft body board: pulse light and three electrodes (practice)",
    "place": "theme",
    "layers": 4,
    "parts": {
        "J1": ("Connector_Generic_MountingPin:Conn_02x30_Odd_Even_MountingPin", PLUG, "DF40C-60DP"),
        "U1": ("Sensor:MAX30102", "OptoDevice:Maxim_OLGA-14_3.3x5.6mm_P0.8mm", "MAX30101EFD+"),
        "U2": ("Regulator_Linear:TLV75518PDBV", "", "TLV75518"), "U3": EEPROM, "R1": r("4k7"),
        "C1": c("1u"), "C2": c("4u7"), "C3": c("100n"), "C4": c("10u", C6), "C5": c("100n"), "C6": c("100n"),
        "U4": ("pocketcraft:ADS1292", "", "ADS1292IPBS"), "U5": ("Regulator_Linear:TLV75530PDBV", "", "TLV75530"),
        "D1": ("Diode:BAV199DW", "", "BAV199DW"), "D2": ("Diode:BAV199DW", "", "BAV199DW"),
        "W1": wire("RA"), "W2": wire("LA"), "W3": wire("LL"),
        "R2": r("100k", R6), "R3": r("100k", R6), "R4": r("100k", R6), "R5": r("10M"), "R6": r("10M"), "R7": r("10M"), "R8": r("1M"),
        "R9": r("10k"), "R10": r("10k"), "R11": r("10k"),
        "C7": c("47p"), "C8": c("47p"), "C9": c("47p"), "C10": c("1n5"), "C11": c("4n7"), "C12": c("4n7"), "C13": c("10u", C6), "C14": c("100n"),
        "C15": c("1u"), "C16": c("1u"), "C17": c("100n"), "C18": c("1u"), "C19": c("1u"), "C20": c("100n"), "C21": c("1u"), "H1": SCREW,
    },
    "nets": nets("""
        +3V3_TH   U2.IN U2.EN C1.1 U1.VLED+ C4.1 C5.1 U3.V_{CC} U3.A1 C6.1 R1.1
        +3V3_TH   U5.IN U5.EN C19.1 U4.DVDD U4.CLKSEL C20.1 C21.1 R11.1
        GND       U1.GND U1.PGND U2.GND U3.V_{SS} U3.A0 C1.2 C2.2 C3.2 C4.2 C5.2 C6.2 J1.MP
        GND       U4.AVSS U4.DGND U4.VREFN U4.START U5.GND D1.1 D1.4 D2.1 D2.4 D2.3 R9.2 R10.2 C7.2 C8.2 C9.2 C13.2 C14.2 C15.2 C16.2 C17.2 C18.2 C19.2 C20.2 C21.2
        +1V8      U2.OUT C2.1 C3.1 U1.VDD
        +3V0A     U5.OUT C18.1 C17.1 U4.AVDD U4.IN3P U4.IN3N D1.2 D1.5 D2.2 D2.5
        I2C2_SCL  U1.SCL U3.SCL
        I2C2_SDA  U1.SDA U3.SDA
        TH_INT1   U1.~{INT} R1.2
        E_RA      W1.1 R2.1
        E_LA      W2.1 R3.1
        E_LL      W3.1 R4.1
        RA        R2.2 C7.1 R5.1 U4.IN1N U4.IN2N D1.6
        LA        R3.2 C8.1 R6.1 U4.IN1P D1.3
        LL        R4.2 C9.1 R7.1 U4.IN2P D2.6
        RLD       U4.RLDOUT U4.RLDIN R5.2 R6.2 R7.2 R8.1 C10.1
        RLDINV    U4.RLDINV R8.2 C10.2
        PGA1N     U4.PGA1N C11.1
        PGA1P     U4.PGA1P C11.2
        PGA2N     U4.PGA2N C12.1
        PGA2P     U4.PGA2P C12.2
        VREFP     U4.VREFP C13.1 C14.1
        VCAP1     U4.VCAP1 C15.1
        VCAP2     U4.VCAP2 C16.1
        TH_INT2   U4.DRDY
        TH_ADC    U4.PWDN/RESET R9.1
        TH_SCK    U4.SCLK
        TH_MISO   U4.DOUT
        TH_MOSI   U4.DIN
        TH_CS     U4.CS R11.2
        STRAP     U4.CLK U4.GPIO1 U4.GPIO2 R10.1
        """, ("J1", LINKS["theme"])),
    "fed": ["GND", "+3V3_TH"],
    "open": ["U1", "U2", "U5", "J1"],
    "single": [],
    "groups": {"sensor": "U1 C3 C4 C5 C2", "ldo": "U2 C1", "id": "U3 C6", "ecg": "U4 C11 C12 C13 C14 C15 C16 C17 C20 C21 R8 C10", "quiet": "U5 C18 C19",
               "inputs": "D1 D2 R2 R3 R4 R5 R6 R7 C7 C8 C9"},
    # A finger's well comes down on U1 through the cover. Everything of the ECG by hand: a placer does not know which of these nets are quiet.
    "fixed": {"J1": (13.0, 121.5, "B", 0), "H1": (29.5, 122.5, "F", 0),
              "U1": (12.5, 110.0, "F", 0), "C2": (16.42, 108.2, "F", 0), "C3": (16.48, 110.0, "F", 0), "C5": (16.0, 112.22, "F", -90), "C4": (13.7, 116.4, "F", -90), "U2": (3.9, 103.2, "F", 0), "U3": (5.0, 120.3, "F", 0),
              "W1": (21.8, 124.62, "F", 0), "W2": (23.9, 124.62, "F", 0), "W3": (26.0, 124.62, "F", 0),
              "R2": (21.8, 121.95, "F", 90), "R3": (23.9, 121.95, "F", 90), "R4": (26.0, 121.95, "F", 90), "D1": (22.5, 118.9, "F", 90), "D2": (25.95, 118.9, "F", 90),
              "C7": (21.5, 115.9, "F", -90), "R5": (22.6, 115.9, "F", -90), "C8": (23.7, 115.9, "F", -90), "R6": (24.8, 115.9, "F", -90),
              "C9": (25.9, 115.9, "F", -90), "R7": (27.0, 115.9, "F", -90), "C11": (22.9, 114.1, "F", 0), "C12": (27.7, 114.1, "F", 0),
              "U4": (25.3, 108.6, "F", 90), "C16": (19.9, 106.7, "F", 180), "R8": (19.9, 108.1, "F", 180), "C10": (19.9, 109.3, "F", 180),
              "C17": (30.9, 107.4, "F", 0), "C15": (30.9, 108.6, "F", 0), "C14": (30.9, 109.8, "F", 0), "C13": (30.95, 111.65, "F", 0),
              "C20": (23.6, 102.7, "F", 0), "C21": (21.4, 102.7, "F", 0), "U5": (29.4, 102.75, "F", 0), "C18": (31.0, 105.5, "F", 0), "C19": (26.4, 102.4, "F", 90)},
    "classes": {"Supply": (["+3V3_TH", "+1V8", "+3V0A", "GND"], 0.25), "Fast": (["TH_SCK", "TH_MISO", "TH_MOSI", "TH_CS", "TH_INT?", "I2C2_*"], 0.127),
                "Quiet": (["RA", "LA", "LL", "E_??", "PGA*", "VREFP", "VCAP?"], "quiet")},
    "planes": ["GND", "+3V3_TH"],
}

BOARDS["ports"] = {
    "title": "PocketCraft port board: USB-C twice, CAN, speaker, NFC (practice)",
    "layers": 4,
    "parts": {
        "J1": ("Connector_Generic_MountingPin:Conn_02x30_Odd_Even_MountingPin", PLUG, "DF40C-60DP"),
        "J2": USBC, "J3": USBC,
        "J4": ("Connector_Generic_MountingPin:Conn_01x04_MountingPin", "pocketcraft:Molex_Micro-Lock_Plus_5055780471_1x04-1MP_P2.00mm_Horizontal", "5055780471"),
        "J5": ("Connector_Generic_MountingPin:Conn_01x02_MountingPin", "Connector_JST:JST_SH_SM02B-SRSS-TB_1x02-1MP_P1.00mm_Horizontal", "speaker"),
        "U1": ("sc:USBLC6-2SC6", "", ""), "U2": ("sc:USBLC6-2SC6", "", ""), "U3": EEPROM,
        "D1": ("Device:D_TVS", "Diode_SMD:D_SMF", "SMF5.0A"), "D2": ("Device:D_TVS", "Diode_SMD:D_SMF", "SMF15A"),
        "D3": ("sc:ESD2CANFD24DBZR", "", ""),
        "F1": ("Device:Polyfuse", "Fuse:Fuse_1206_3216Metric", "1206L075"),
        "JP1": ("Jumper:SolderJumper_2_Open", "Jumper:SolderJumper-2_P1.3mm_Open_Pad1.0x1.5mm", "120R on"),
        "R1": r("5k1"), "R2": r("5k1"), "R3": r("56k"), "R4": r("56k"), "R5": ("Device:R", "Resistor_SMD:R_0805_2012Metric", "120"),
        "C1": c("10u", C8), "C2": c("100n"), "C3": c("10u", C6), "C4": c("10u", C6), "C5": c("100n"),
        "H1": SCREW, "H2": SCREW,
        # NFC at 13.56 MHz, reading, writing and answering as a card. The antenna's parts are first values from ../nfc/match.py.
        "U4": ("pocketcraft:ST25R3916B", "", "ST25R3916B"), "Y1": ("Device:Crystal_GND24", "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", "27.12 MHz"),
        "FB1": ("Device:FerriteBead", "Inductor_SMD:L_0603_1608Metric", "220R"), "R6": r("2k2"), "R7": r("2k2"),
        "C10": c("10u", C6), "C11": c("2u2"), "C12": c("10n"), "C13": c("2u2"), "C14": c("10n"), "C15": c("2u2"), "C16": c("10n"), "C17": c("2u2"), "C18": c("10n"),
        "C19": c("2u2"), "C20": c("1u"), "C21": c("10n"), "C22": c("100n"), "C23": c("15p"), "C24": c("15p"),
        "L1": ("Device:L", L8, "270n"), "L2": ("Device:L", L8, "270n"), "C25": c("270p"), "C26": c("270p"), "C27": c("33p"), "C28": c("33p"), "C29": c("39p"), "C30": c("39p"),
        "C31": c("DNP"), "C32": c("DNP"), "R8": ("Device:R", "Resistor_SMD:R_1206_3216Metric", "4R7"), "R9": ("Device:R", "Resistor_SMD:R_1206_3216Metric", "4R7"),
        "C33": c("4p7"), "C34": c("4p7"), "C35": c("150p"), "C36": c("150p"),
        "J6": ("Connector_Generic:Conn_01x01", "pocketcraft:Spring_contact_BW0019_3.5x1.5_H4.3", "BW0019CG-L3.5W1.5H4.3"),
        "J7": ("Connector_Generic:Conn_01x01", "pocketcraft:Spring_contact_BW0019_3.5x1.5_H4.3", "BW0019CG-L3.5W1.5H4.3"),
    },
    "nets": nets("""
        +3V3      FB1.1 R6.2 R7.2
        VNFC      FB1.2 C10.1 C11.1 C12.1 C22.1 U4.VDD U4.VDD_TX U4.VDD_IO U4.BSS
        GND       C10.2 C11.2 C12.2 C13.2 C14.2 C15.2 C16.2 C17.2 C18.2 C19.2 C20.2 C21.2 C22.2 C23.2 C24.2 C25.2 C26.2 C29.2 C30.2 C31.2 C32.2 C35.2 C36.2 Y1.2 Y1.4
        GND       U4.GND_D U4.GND_A U4.GND_DR1 U4.GND_DR2 U4.VSS U4.GND_PAD U4.MOSI
        NFC_VD    U4.VDD_D U4.I2C_EN C13.1 C14.1
        NFC_VA    U4.VDD_A C15.1 C16.1
        NFC_VRF   U4.VDD_RF U4.VDD_DR C17.1 C18.1
        NFC_VAM   U4.VDD_AM C19.1
        NFC_AGD   U4.AGDC C20.1 C21.1
        NFC_XI    U4.XTI Y1.1 C23.1
        NFC_XO    U4.XTO Y1.3 C24.1
        NFC_SCL   U4.SCL R6.1
        NFC_SDA   U4.SDA R7.1
        NFC_IRQ   U4.IRQ
        RFO1      U4.RFO1 L1.1
        RFO2      U4.RFO2 L2.1
        RF_F1     L1.2 C25.1 C27.1
        RF_F2     L2.2 C26.1 C28.1
        RF_A1     C27.2 C29.1 C31.1 C33.1 R8.1
        RF_A2     C28.2 C30.1 C32.1 C34.1 R9.1
        RFI1      U4.RFI1 C33.2 C35.1
        RFI2      U4.RFI2 C34.2 C36.1
        COIL1     R8.2 J7.1
        COIL2     R9.2 J6.1
        VBUS_IN   J2.VBUS D2.1 C1.1 C2.1 U1.VBUS
        VBUS_PER  J3.VBUS C3.1 U2.VBUS R3.1 R4.1
        GND       J2.GND J3.GND J2.SHIELD J3.SHIELD J4.4 J4.MP J5.MP J1.MP D1.2 D2.2 D3.3 U1.GND U2.GND U3.V_{SS} R1.2 R2.2
        GND       C1.2 C2.2 C3.2 C4.2 C5.2
        PWR_CC1   J2.CC1 R1.1
        PWR_CC2   J2.CC2 R2.1
        PWR_DP    J2.D+ U1.1 U1.6
        PWR_DM    J2.D- U1.3 U1.4
        PER_CC1   J3.CC1 R3.2
        PER_CC2   J3.CC2 R4.2
        USB_DP    J3.D+ U2.1 U2.6
        USB_DM    J3.D- U2.3 U2.4
        CAN_5V    F1.1 C4.1
        CAN_5V_OUT F1.2 D1.1 J4.1
        CAN_H     J4.2 D3.1 R5.1
        CAN_L     J4.3 D3.2 JP1.2
        CAN_TERM  R5.2 JP1.1
        SPK_P     J5.1
        SPK_N     J5.2
        +3V3      U3.V_{CC} U3.A0 U3.A1 C5.1
        I2C2_SCL  U3.SCL
        I2C2_SDA  U3.SDA
        """, ("J1", LINKS["ports"])),
    "fed": ["GND", "+3V3", "VNFC"],
    "open": ["J1", "J2", "J3", "U4"],
    "groups": {"usbpwr": "J2 U1 D2 C1 C2 R1 R2", "usbper": "J3 U2 C3 R3 R4", "can": "J4 D1 D3 F1 C4 R5 JP1",
               "nfc": "U4 Y1 FB1 R6 R7 C10 C11 C12 C13 C14 C15 C16 C17 C18 C19 C20 C21 C22 C23 C24", "nfcant": "J6 J7 L1 L2 C25 C26 C27 C28 C29 C30 C31 C32 R8 R9 C33 C34 C35 C36"},
    "fixed": {"J1": (35.0, 130.5, "B", 0), "J2": (13.0, 144.825, "B", 0), "J3": (57.0, 144.825, "B", 0), "J4": (35.0, 142.3, "B", 0),
              "H1": (4.5, 129.5, "F", 0), "H2": (65.5, 129.5, "F", 0),
              # NFC by hand: the drivers look right, each half of the antenna's circuit in a row of its own to the coil's springs by the battery.
              "U4": (12.5, 133.3, "F", 90), "J6": (35.61, 127.75, "F", 90), "J7": (38.11, 127.75, "F", 90), "L1": (20.6, 134.4, "F", 0), "L2": (20.6, 130.4, "F", 0), "C25": (23.1, 135.85, "F", -90), "C26": (23.1, 128.95, "F", 90),
              "C27": (24.2, 134.4, "F", 0), "C28": (24.2, 130.4, "F", 0), "C29": (25.7, 135.85, "F", -90), "C30": (25.7, 128.95, "F", 90), "C31": (26.65, 135.85, "F", -90), "C32": (26.65, 128.95, "F", 90),
              "C33": (25.7, 133.35, "F", 90), "C34": (25.7, 131.45, "F", -90), "R8": (29.6, 134.4, "F", 0), "R9": (29.6, 130.4, "F", 0), "C18": (16.7, 132.5, "F", 0), "C19": (17.5, 133.95, "F", 0),
              "C12": (17.5, 134.9, "F", 0), "Y1": (12.5, 139, "F", 180), "J5": (46.2, 131, "F", 0), "U3": (41.1, 132.3, "F", 0), "C16": (15.25, 137.48, "F", -90), "C17": (16.2, 136.28, "F", -90),
              "C14": (9.75, 137.48, "F", -90), "C22": (8.27, 135.75, "F", 180), "C21": (10.5, 129.12, "F", 90), "C20": (9.02, 129.6, "F", 180), "C35": (12, 129.12, "F", 90), "C36": (8.27, 130.85, "F", 180),
              "C11": (16.73, 137.75, "F", 0), "C15": (17.73, 136, "F", 0), "C13": (8.27, 136.75, "F", 180), "C23": (15.1, 139.38, "F", -90), "C24": (9.9, 139.37, "F", 90), "C10": (17.275, 139, "F", 0),
              "FB1": (19.288, 137.5, "F", 180), "R6": (7.8, 133.54, "F", 90), "R7": (8.29, 137.8, "F", 180),
              # The rest as the placer had them on the board that closed, so that a change in one corner leaves the others alone.
              "C4": (37.375, 133.7, "F", 0), "C5": (41.5, 134.7, "F", 0), "C2": (14.1, 142.98, "F", -90), "C3": (59.975, 129.2, "F", 0), "R1": (29.0, 137.39, "F", -90), "R2": (25.9, 138.59, "F", -90),
              "D2": (26.6, 143.95, "F", -90), "R3": (58.79, 133.5, "F", 180), "R4": (55.3, 133.01, "F", -90), "R5": (35.8, 142.812, "F", -90), "D1": (38.8, 143.15, "F", -90), "D3": (34.25, 138.55, "F", 180),
              "U1": (21.75, 140.95, "F", 180), "U2": (45.75, 139.95, "F", -90), "JP1": (32.8, 143.05, "F", 90), "C1": (11.8, 143.45, "F", -90), "F1": (38.3, 137.6, "F", -90)},
    "classes": {"Supply 3A": (["VBUS_IN"], 1.0), "Supply 1A": (["VBUS_PER", "CAN_5V", "CAN_5V_OUT"], 0.5), "Speaker": (["SPK_*"], 0.5),
                "USB90": (["USB_D?", "PWR_D?"], "90"), "Supply": (["+3V3", "GND", "VNFC"], 0.25),
                "NFC": (["RFO?", "RF_F?", "RF_A?", "COIL?", "NFC_VRF"], 0.3)},
    "planes": ["GND", "GND"],
}

MCU = nets("""
    M_TXD PD5
    M_RXD PD6
    M_RTS PD4
    M_CTS PD3
    PCM_CLK PG9
    PCM_SYNC PG10
    PCM_DOUT PG12
    PCM_DIN PC12
    M_PWRKEY PE10
    M_RESET PE12
    M_WDIS PE13
    M_STATUS_N PE11
    ESP_SCK PG2
    ESP_MISO PG3
    ESP_MOSI PG4
    ESP_CS PG5
    ESP_HS PE14
    ESP_DR PG7
    ESP_EN PG8
    ESP_BOOT PC6
    ESP_TXD PC9
    ESP_RXD PC8
    ZB_TXD PD8
    ZB_RXD PD9
    ZB_RTS PB14
    ZB_CTS PB13
    ZB_RESET PD10
    ZB_SWDIO PD13
    ZB_SWCLK PD14
    CAN_RX PD0
    CAN_TX PD1
    CAN_STB PD2
    I2C1_SCL PG14
    I2C1_SDA PG13
    I2C2_SCL PH4
    I2C2_SDA PH5
    LCD_RST PF13
    LCD_TE PF11
    LCD_PWM PB0
    TP_SCL PF14
    TP_SDA PF15
    TP_INT PF12
    TP_RST PG0
    USB_DM PA11
    USB_DP PA12
    VBUS_SENSE PA9
    PWR_CC1 PA15
    PWR_CC2 PB15
    I2S_SCK PE5
    I2S_WS PE4
    I2S_OUT PE6
    I2S_IN PE3
    TH_SCK PI1
    TH_MISO PI2
    TH_MOSI PI3
    TH_CS PI4
    TH_INT1 PH2
    TH_INT2 PA10
    TH_ADC PA0
    KEY_PWR PC13
    KEY_UP PC4
    KEY_DN PC3
    KEY_ALARM PC5
    EAR_EN PB2
    MIC_PWR PA7
    PROX_INT PA1
    UV_ADC PA5
    NFC_IRQ PC11    # interrupt line 11: the display's TE, PF11, goes to the DSI host and needs no line
    NFC_SCL PH7     # I2C3, a bus of its own: the NFC chip answers at 0x50, and so does the modem board's memory
    NFC_SDA PH8
    BOOT0 PH3
    SWDIO PA13
    SWCLK PA14
    SWO PB3
    FL_CLK PF10
    FL_IO0 PF8
    FL_IO1 PF9
    FL_IO2 PF7
    FL_IO3 PF6
    FL_CS PA2
    RAM_CLK PF4
    RAM_IO0 PF0
    RAM_IO1 PF1
    RAM_IO2 PF2
    RAM_IO3 PF3
    RAM_CS PI5
    AMP_EN PE2
    HAPTIC_EN PE15
    EN_5V PC2
    EN_CAN PH6
    CAN_PG PG15
    EN_USB PB5
    USB_FAULT_N PB4
    EN_4G PB8
    EN_RF PB9
    EN_TH PJ3
    CHG_INT PA8
    HSE_IN PH0
    HSE_OUT PH1
    LSE_IN PC14
    LSE_OUT PC15
    NRST NRST
    DSI_D0P DSI_D0P
    DSI_D0N DSI_D0N
    DSI_D1P DSI_D1P
    DSI_D1N DSI_D1N
    DSI_CKP DSI_CKP
    DSI_CKN DSI_CKN
    SW_SMPS VLXSMPS
    # camera: DCMI D0 to D7 are the sensor's D2 to D9. What used PB6, PB7, PE0, PE1, PA4, PH9 and PH10 before were enables, interrupts and
    # one analog input, which other pins do as well.
    CAM_D2 PH9
    CAM_D3 PH10
    CAM_D4 PE0
    CAM_D5 PE1
    CAM_D6 PH14
    CAM_D7 PB6
    CAM_D8 PI6
    CAM_D9 PI7
    CAM_VSYNC PB7
    CAM_HREF PA4
    CAM_PCLK PA6
    CAM_XCLK_M PE9   # timer 1: 160 MHz / 8 = 20 MHz
    CAM_SCL PC0      # I2C3 is the NFC chip's: these two are driven by the program
    CAM_SDA PC1
    CAM_PWDN PE7
    CAM_RST PE8
    EN_CAM PG1
    """)

X4 = "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm"
COIL = "Inductor_SMD:L_Changjiang_FNR4020S"
SHUNT = "Resistor_SMD:R_1206_3216Metric"
main_parts = {
    "J1": ("Connector_Generic:Conn_02x30_Odd_Even", SOCKET, "DF40HC(3.0)-60DS, modem"), "J2": ("Connector_Generic:Conn_02x30_Odd_Even", SOCKET, "DF40HC(3.0)-60DS, radio"),
    "J3": ("Connector_Generic:Conn_02x30_Odd_Even", SOCKET, "DF40HC(3.0)-60DS, theme"), "J4": ("Connector_Generic:Conn_02x30_Odd_Even", SOCKET, "DF40HC(3.0)-60DS, ports"),
    "J5": ("Connector_Generic_MountingPin:Conn_01x04_MountingPin", "Connector_Molex:Molex_Pico-Lock_504050-0491_1x04-1MP_P1.50mm_Horizontal", "battery"),
    "J6": ("Connector_Generic_MountingPin:Conn_01x25_MountingPin", "Connector_FFC-FPC:Hirose_FH12-25S-0.5SH_1x25-1MP_P0.50mm_Horizontal", "display (stand-in)"),
    "J8": ("Connector_Generic_MountingPin:Conn_01x24_MountingPin", "Connector_FFC-FPC:Hirose_FH12-24S-0.5SH_1x24-1MP_P0.50mm_Horizontal", "camera"),
    "U21": ("Regulator_Linear:AP2127K-2.8", "", "AP2127K-2.8"), "U22": ("Regulator_Linear:AP2127K-1.5", "", "AP2127K-1.5"),
    "J7": ("Connector:Conn_ARM_SWD_TagConnect_TC2030-NL", "", "SWD"),
    "U1": ("MCU_ST_STM32U5:STM32U5G9NJHxQ", "", "STM32U5G9NJH6Q"),
    "U2": ("sc:BQ25895RTWR", "", ""), "U3": ("sc:TPS62902RPJR", "", ""), "U4": ("sc:TPS61023DRLR", "", ""), "U5": ("sc:TPS2553DBVR", "", ""),
    "U6": ("sc:TPS259474LRPWR", "", ""), "U7": ("sc:TCAN1042HGVDR", "", ""), "U8": ("Sensor_Energy:PAC1934x-xJQ", "", "PAC1934"),
    "U9": ("sc:W25Q128JVPIQ", "", ""), "U10": ("sc:APS6404L-3SQN-SN", "", ""), "U11": ("sc:MAX98357AETE+T", "", ""),
    "U12": ("Sensor_Audio:ICS-43434", "", "ICS-43434"), "U13": ("sc:DRV2605LDGSR", "", ""), "U14": ("Driver_LED:TPS61165DRV", "", "TPS61165"),
    "U15": ("Power_Management:TPS22810DBV", "", "TPS22810"), "U16": ("sc:TPS22918DBVR", "", ""), "U17": ("sc:TPS22918DBVR", "", ""),
    "Y1": ("Device:Crystal_GND24", X4, "16 MHz"), "Y2": ("Device:Crystal", "Crystal:Crystal_SMD_3215-2Pin_3.2x1.5mm", "32.768 kHz"),
    "L1": ("Device:L", COIL, "2u2"), "L2": ("Device:L", "Inductor_SMD:L_Changjiang_FNR3015S", "2u2"), "L3": ("Device:L", COIL, "1u"),
    "L4": ("Device:L", "Inductor_SMD:L_Changjiang_FNR3015S", "10u"), "L5": ("Device:L", "Inductor_SMD:L_0805_2012Metric", "2u2"),
    "D1": ("Device:D_Schottky", "Diode_SMD:D_SOD-123F", "40 V 1 A"), "D2": ("Device:D_Schottky", "Diode_SMD:D_SOD-323", "BAT54WS"),
    "RS1": ("Device:R_Shunt", "", "20m"), "RS2": ("Device:R_Shunt", "", "20m"), "RS3": ("Device:R_Shunt", "", "100m"), "RS4": ("Device:R_Shunt", "", "20m"),
    "SW1": ("Switch:SW_Push", "Button_Switch_SMD:SW_SPST_EVQP7A", "power"), "SW2": ("Switch:SW_Push", "Button_Switch_SMD:SW_SPST_EVQP7A", "louder"), "SW3": ("Switch:SW_Push", "Button_Switch_SMD:SW_SPST_EVQP7A", "quieter"), "SW4": ("Switch:SW_Push", "Button_Switch_SMD:SW_SPST_EVQP7A", "alarm"),
    "LS1": ("Device:Speaker", "pocketcraft:SameSky_CMR-15062S-67", "CMR-15062S-67"), "U18": ("Sensor_Audio:ICS-43434", "", "ICS-43434"),
    "U23": ("sc:AS7341-DLGM", "", ""), "U24": ("Regulator_Linear:TLV75518PDBV", "", "TLV75518"), "D4": ("Device:D_Photo", "pocketcraft:Genicom_GUVB-S11SD", "GUVB-S11SD"),
    "U25": ("Amplifier_Operational:OPA376xxDCK", "Package_TO_SOT_SMD:SOT-353_SC-70-5", "OPA376"),
    "U19": ("sc:MAX98357AETE+T", "", ""), "U20": ("sc:VCNL4040M3OE", "", ""), "D3": ("Device:LED", "LED_SMD:LED_0603_1608Metric", "microphone on"),
    "TP1": tp("MOT+"), "TP2": tp("MOT-"), "TP3": tp("VSYS"), "TP4": tp("3V3"), "TP5": tp("5V"), "TP6": tp("GND"),
    **{f"H{i}": SCREW for i in range(1, 6)},
}
for _k in ("RS1", "RS2", "RS3", "RS4"):
    main_parts[_k] = ("Device:R", SHUNT, main_parts[_k][2])
_r = {1: "260", 2: "5k23", 3: "30k1", 4: "732k", 5: "100k", 6: "47k", 7: "6k65", 8: "2k2", 9: "2k2", 10: "2k2", 11: "2k2", 12: "4k7", 13: "4k7", 14: "10k",
      15: "10k", 16: "10k", 17: "10k", 18: "10", 19: "100k", 20: "100k", 21: "100k", 22: "100k", 23: "100k", 24: "100k", 25: "100k", 26: "453k", 27: "100k",
      28: "33", 29: "33", 30: "1M", 31: "470k", 32: "100k", 33: "220k", 34: "100k", 37: "210k", 38: "100k", 39: "18", 40: "18", 41: "680", 42: "1k", 43: "1k", 44: "1k", 45: "10k",
      46: "2k2", 47: "2k2", 48: "10k", 49: "10k", 50: "100", 51: "560", 52: "100k", 53: "1", 54: "10", 55: "100k", 56: "3k3", 57: "22M", 58: "22M", 59: "1k"}
main_parts |= {f"R{k}": r(v) for k, v in _r.items()}
_c = {1: ("1u 25V", C6), 2: ("10u 25V", C8), 3: ("10u", C6), 4: ("10u", C6), 5: ("10u", C6), 6: ("47n",), 7: ("4u7", C6), 8: ("10u", C6), 9: ("22u", C6),
      10: ("22u", C6), 11: ("10u", C6), 12: ("22u", C6), 13: ("22u", C6), 14: ("10u", C6), 15: ("10u", C6), 16: ("10n",), 17: ("100n",), 18: ("100n",),
      19: ("100n",), 20: ("1u",), 21: ("100n",), 22: ("100n",), 23: ("10u", C6), 24: ("100n",), 25: ("100n",), 26: ("1u",), 27: ("1u",), 28: ("4u7", C6),
      29: ("1u 50V", C8), 30: ("220n",), 31: ("1n",), 32: ("1n",), 33: ("1n",), 34: ("10p",), 35: ("10p",), 36: ("10p",), 37: ("10p",), 38: ("100n",),
      39: ("10u", C6), 40: ("2u2",), 41: ("2u2",), 42: ("2u2",), 43: ("1u",), 44: ("100n",), 45: ("1u",), 46: ("100n",), 47: ("10u", C6), 48: ("10u", C6),
      49: ("22u", C6), 50: ("10u", C6), 51: ("10u", C6), 52: ("100n",), 53: ("100n",), 54: ("1u",), 55: ("3n3",),
      56: ("100n",), 57: ("10u", C6), 58: ("100n",), 59: ("100n",), 76: ("2u2",),
      77: ("1u",), 78: ("2u2",), 79: ("100n",), 80: ("2u2",), 81: ("2u2",), 82: ("100n",), 83: ("2u2",), 84: ("1u",), 85: ("1u",), 86: ("100n",), 87: ("1u",), 88: ("100n",), 89: ("100p",), 90: ("10n",),
      **{i: ("100n",) for i in range(60, 76)}}
main_parts |= {f"C{k}": c(*v) for k, v in _c.items()}
_gc = " ".join(f"C{k}.2" for k in _c if k not in (6, 30, 89))
_vdd = " ".join(f"C{k}.1" for k in range(60, 76))
main_nets = nets(f"""
    GND     {_gc} U1.VSS U1.VSSA U1.VSSDSI U1.VSSSMPS U1.VREF-
    +3V3    U1.VDD U1.VDDIO2 U1.VDDUSB U1.VDDDSI U1.VDDSMPS U1.VBAT U1.VDDA {_vdd} C39.1 C47.1 C48.1 C43.1 C44.1
    VREF    U1.VREF+ R18.1 C45.1 C46.1
    +3V3    R18.2
    VDD11   U1.VDD11 U1.VDD11DSI U1.VDD11USB L5.2 C40.1 C41.1 C42.1
    SW_SMPS L5.1
    # charger
    VBUS_IN U2.VBUS C1.1
    PMID    U2.PMID C2.1
    BQ_SW   U2.SW L1.1 C6.2
    BQ_BTST U2.BTST C6.1
    VSYS    L1.2 U2.SYS C3.1 C4.1 C5.1 TP3.1
    BAT_CHG U2.BAT C8.1 RS1.1
    BAT     RS1.2 J5.1
    BAT_NTC J5.3 U2.TS R3.2
    BQ_REGN U2.REGN C7.1 R2.1
    BAT_NTC R2.2
    GND     J5.4 J5.MP R3.1 U2.PGND U2.PowerPAD U2.~{{CE}} U2.OTG R1.2
    BAT     J5.2
    BQ_ILIM U2.ILIM R1.1
    PWR_DP  U2.D+
    PWR_DM  U2.D-
    CHG_INT U2.INT R14.1
    +3V3    R14.2
    KEY_RAW U2.~{{QON}} SW1.1 D2.K   # the diode: in ship mode the dead 3.3 V must not pull QON low
    KEY_PWR D2.A R34.1
    +3V3    R34.2
    GND     SW1.2
    I2C1_SCL U2.SCL U8.SCL U13.SCL R8.1
    I2C1_SDA U2.SDA U8.SDA U13.SDA R9.1
    +3V3    R8.2 R9.2 R10.2 R11.2 R12.2 R13.2
    I2C2_SCL R10.1
    I2C2_SDA R11.1
    TP_SCL  R12.1
    TP_SDA  R13.1
    # 3.3 V
    VSYS    U3.VIN U3.EN C11.1
    SW_3V3  U3.SW L2.1
    +3V3    L2.2 C9.1 C10.1 U3.VOS R26.1 TP4.1
    FB_3V3  U3.FB/VSET R26.2 R27.1
    GND     U3.GND R27.2 U3.MODE/S-CONF   # low: outer divider, 2.5 MHz, PFM when light
    SS_3V3  U3.SS/TR C55.1
    # 5 V
    VSYS    U4.VIN L3.1 C14.1
    SW_5V   U4.SW L3.2
    +5V     U4.VOUT C12.1 C13.1 R4.1 TP5.1
    FB_5V   U4.FB R4.2 R5.1
    EN_5V   U4.EN R19.1
    GND     U4.GND R5.2 R19.2 TP6.1
    # the peripheral port's supply
    +5V     U5.IN C15.1
    VBUS_PER_S U5.OUT RS3.1
    VBUS_PER RS3.2 C49.1 R32.1
    VBUS_SENSE R32.2 R33.1
    EN_USB  U5.EN R20.1
    USB_FAULT_N U5.~{{FAULT}} R15.1
    USB_ILIM U5.ILIM R6.1
    GND     U5.GND R6.2 R20.2 R33.2
    +3V3    R15.2 R16.2
    # the CAN cable's supply
    +5V     U6.IN C50.1
    CAN_5V_S U6.OUT RS4.1
    CAN_5V  RS4.2 C51.1
    EN_CAN  U6.EN/UVLO R21.1
    CAN_ILM U6.ILM R7.1
    CAN_DVDT U6.DVDT C16.1
    CAN_PG  U6.PG R16.1
    CAN_PGTH U6.PGTH R30.1 R31.1
    GND     R31.2
    CAN_5V_S R30.2
    GND     U6.GND U6.OVLO R7.2 R21.2
    +5V     U7.VCC C17.1
    +3V3    U7.VIO C18.1
    GND     U7.GND
    CAN_TX  U7.TXD
    CAN_RX  U7.RXD
    CAN_STB U7.STB R17.1
    +3V3    R17.2
    CAN_H   U7.CANH
    CAN_L   U7.CANL
    # energy meter: battery, 4G, peripheral port, CAN
    +3V3    U8.V_{{DD}} U8.V_{{DD}}IO U8.~{{PWRDN}} C19.1 C20.1
    GND     U8.GND U8.EP U8.SLOW U8.ADDRSEL
    BAT     U8.SENSE1+
    BAT_CHG U8.SENSE1-
    V4G_S   U8.SENSE2+
    VBAT_4G U8.SENSE2-
    VBUS_PER_S U8.SENSE3+
    VBUS_PER U8.SENSE3-
    CAN_5V_S U8.SENSE4+
    CAN_5V  U8.SENSE4-
    # switched supplies of the small boards
    VSYS    U15.VIN C54.1
    V4G_S   U15.VOUT U15.QOD RS2.1
    VBAT_4G RS2.2
    EN_4G   U15.EN/UVLO R22.1
    CT_4G   U15.CT C31.1
    GND     U15.GND R22.2
    +3V3    U16.VIN U17.VIN
    +3V3_RF U16.VOUT U16.QOD
    EN_RF   U16.ON R23.1
    CT_RF   U16.CT C32.1
    GND     U16.GND R23.2 U17.GND R24.2
    +3V3_TH U17.VOUT U17.QOD
    EN_TH   U17.ON R24.1
    CT_TH   U17.CT C33.1
    # memories
    +3V3    U9.VCC C21.1 U10.VDD C22.1
    GND     U9.GND U9.EP U10.VSS
    FL_CLK  U9.CLK
    FL_IO0  U9.5
    FL_IO1  U9.2
    FL_IO2  U9.3
    FL_IO3  U9.7
    FL_CS   U9.1
    RAM_CLK U10.CLK
    RAM_IO0 U10.5
    RAM_IO1 U10.2
    RAM_IO2 U10.3
    RAM_IO3 U10.7
    RAM_CS  U10.1
    # sound
    VSYS    U11.VDD C23.1 C24.1
    GND     U11.GND U11.EP U12.GND U12.LR
    I2S_SCK R28.1
    I2S_SCK_R R28.2 U11.BCLK U12.SCK
    I2S_WS  R29.1
    I2S_WS_R R29.2 U11.LRCLK U12.WS
    I2S_OUT U11.DIN
    I2S_IN  U12.SD
    AMP_EN  U11.~{{SD_MODE}} R25.1
    GND     R25.2
    SPK_P   U11.OUTP
    SPK_N   U11.OUTN
    # The microphones share one data line, lower left and upper right. The light hangs on their supply: no listening without it.
    MIC_PWR U12.VDD C25.1 U18.VDD U18.LR C56.1 R41.1
    MIC_LED R41.2 D3.A
    GND     D3.K U18.GND
    I2S_SCK_R U18.SCK
    I2S_WS_R U18.WS
    I2S_IN  U18.SD
    # The earpiece: an amplifier of its own on the right channel (R37), at its lowest gain (R38). At most 1.8 V come out, and the
    # two 18 ohm leave at most 22 mW for a part that stands 30.
    VSYS    U19.VDD C57.1 C58.1 R38.1
    EAR_GAIN R38.2 U19.GAIN_SLOT
    GND     U19.GND U19.EP
    I2S_SCK_R U19.BCLK
    I2S_WS_R U19.LRCLK
    I2S_OUT U19.DIN
    EAR_EN  R37.1
    EAR_SD  R37.2 U19.~{{SD_MODE}}
    EAR_P   U19.OUTP R39.1
    EAR_N   U19.OUTN R40.1
    EAR_LP  R39.2 LS1.1
    EAR_LN  R40.2 LS1.2
    # keys: to ground, with the pull-ups inside the processor; 1k against a spark from the finger
    KEY_UP  R42.1
    KEY_UP_K R42.2 SW2.1
    KEY_DN  R43.1
    KEY_DN_K R43.2 SW3.1
    KEY_ALARM R44.1
    KEY_ALARM_K R44.2 SW4.1
    GND     SW2.2 SW3.2 SW4.2
    # nearness and light, by the earpiece
    +3V3    U20.VDD U20.ANODE C59.1 C76.1 R45.1
    GND     U20.GND
    PROX_K  U20.2 U20.5
    PROX_INT U20.INT R45.2
    I2C1_SCL U20.SCLK
    I2C1_SDA U20.SDAT
    # touch
    +3V3    U13.VDD C26.1
    GND     U13.GND U13.IN/TRIG
    DRV_REG U13.REG C27.1
    HAPTIC_EN U13.EN
    MOT_P   U13.OUT+ TP1.1
    MOT_N   U13.OUT- TP2.1
    # the display's light
    VSYS    U14.VIN L4.1 C28.1
    SW_BL   U14.SW L4.2 D1.A
    LED_A   D1.K C29.1 J6.1 J6.2
    LED_K   U14.FB J6.3 J6.4 R35.1
    BL_COMP U14.COMP C30.1
    GND     U14.GND C30.2 R35.2
    LCD_PWM U14.CTRL
    GND     J6.5 J6.8 J6.11 J6.14 J6.20 J6.25 J6.MP
    DSI_D1P J6.6
    DSI_D1N J6.7
    DSI_CKP J6.9
    DSI_CKN J6.10
    DSI_D0P J6.12
    DSI_D0N J6.13
    LCD_RST J6.15
    LCD_TE  J6.16
    +3V3    J6.17 J6.18 J6.19 C52.1 C53.1
    TP_SCL  J6.21
    TP_SDA  J6.22
    TP_INT  J6.23
    TP_RST  J6.24
    # clocks, reset, debug
    HSE_IN  Y1.1 C34.1
    HSE_OUT Y1.3 C35.1
    GND     Y1.G
    LSE_IN  Y2.1 C36.1
    LSE_OUT Y2.2 C37.1
    NRST    C38.1 J7.~{{RESET}}
    BOOT0   R36.1
    GND     R36.2 J7.GND
    +3V3    J7.VCC
    SWDIO   J7.SWDIO
    SWCLK   J7.SWCLK
    SWO     J7.SWO
    # The colour of the light: eight bands. Its I2C pins take 3.6 V, so they sit on the 3.3 V bus as they are.
    +3V3    U24.IN U24.EN C84.1 R54.1
    +1V8_L  U24.OUT C85.1 C86.1 U23.VDD
    GND     U24.GND U23.GND U23.PGND U25.2 R56.2
    I2C1_SCL U23.SCL
    I2C1_SDA U23.SDA
    # Ultraviolet: about 1.4 nA for each step of the UV index, through 44 Mohm: 62 mV a step. 0.1 V is the zero, so that the dark reading is seen too.
    UV_VDD  R54.2 C87.1 U25.5 R55.1
    UV_REF  R55.2 R56.1 C88.1 U25.1 D4.A
    UV_IN   D4.K U25.3 R57.1 C89.1
    UV_MID  R57.2 R58.1
    UV_OUT  R58.2 C89.2 U25.4 R59.1
    UV_ADC  R59.2 C90.1
    # camera: an OV5640 module with the usual 24-contact cable (Seeed 114993115). Its contacts are on the face away from the lens, so contact n
    # of the cable lies on contact 25 - n of J8. J8.1 and J8.2, the cable's 24 and 23, feed the motor of the autofocus. All its supplies are off when no picture is taken, as its maker asks
    # for 2.8 V signals. 1.5 V comes after 2.8 V: its regulator lives on it. R53 and C80 keep the sensor's analog supply quiet.
    +3V3    U21.VIN C77.1
    EN_CAM  U21.EN R52.1
    GND     U21.GND R52.2
    CAM_2V8 J8.1 U21.VOUT C78.1 R53.1 U22.VIN U22.EN J8.14 C79.1 R46.2 R47.2 R48.2 R49.2
    CAM_AVDD R53.2 C80.1 J8.21
    CAM_1V5 U22.VOUT C81.1 C82.1 C83.1 J8.15
    GND     U22.GND J8.2 J8.23 J8.10 J8.MP
    CAM_SDA J8.22 R46.1
    CAM_SCL J8.20 R47.1
    CAM_RST J8.19 R48.1     # open drain, pulled to 2.8 V; so is PWDN
    CAM_PWDN J8.17 R49.1
    CAM_VSYNC J8.18
    CAM_HREF J8.16
    CAM_D9  J8.13
    CAM_XCLK_M R50.1       # 3.3 V down to 2.8 V, and a slower edge
    CAM_XCLK R50.2 R51.1 J8.12
    GND     R51.2
    CAM_D8  J8.11
    CAM_D7  J8.9
    CAM_PCLK J8.8
    CAM_D6  J8.7
    CAM_D2  J8.6
    CAM_D5  J8.5
    CAM_D3  J8.4
    CAM_D4  J8.3
    """, ("J1", LINKS["modem"]), ("J2", LINKS["radio"]), ("J3", LINKS["theme"]), ("J4", LINKS["ports"]))
for _n, _p in MCU.items():
    main_nets.setdefault(_n, []).extend(f"U1.{p}" for p in _p)
main_parts |= {"R35": r("10"), "R36": r("10k")}

BOARDS["main"] = {
    "title": "PocketCraft main board (practice)",
    "layers": 6,
    "parts": main_parts,
    "nets": main_nets,
    "fed": ["GND", "+3V3", "VBUS_IN", "VDD11", "BAT", "SW_SMPS", "MIC_PWR", "UV_VDD"],
    "open": ["U1", "U2", "U3", "U6", "U11", "U13", "U19", "U21", "U22", "U23", "U24", "J1", "J2", "J3", "J4", "J8"],
    # In front: what a face and a hand need, and the display's own parts in the strip under it.
    "back": "U14 L4 D1 C28 C29 C30 R35 C52 C53 R12 R13 TP1 TP2 LS1 U20 C59 C76 R45 D3 R41 SW4 R44 U23 U24 U25 D4 C84 C85 C86 C87 C88 C89 C90 R54 R55 R56 R57 R58 R59",
    "groups": {"charger": "U2 L1 C1 C2 C3 C4 C5 C6 C7 C8 R1 R2 R3", "buck": "U3 L2 C9 C10 C11 C55 R26 R27", "boost": "U4 L3 C12 C13 C14 R4 R5",
               "usbout": "U5 RS3 C15 C49 R6 R15", "canout": "U6 RS4 C16 C50 C51 R7 R30 R31", "can": "U7 C17 C18", "meter": "U8 C19 C20",
               "sw4g": "U15 RS2 C31 C54", "swrf": "U16 C32", "swth": "U17 C33", "flash": "U9 C21", "ram": "U10 C22", "amp": "U11 C23 C24",
               "haptic": "U13 C26 C27", "light": "U14 L4 D1 C28 C29 C30 R35", "hse": "Y1 C34 C35", "lse": "Y2 C36 C37", "smps": "L5 C39 C40", "ear": "U19 C57 C58 R37 R38 R39 R40", "near": "U20 C59 C76 R45", "miclight": "D3 R41", "colour": "U23 U24 C84 C85 C86", "uv": "U25 D4 C87 C88 C89 C90 R54 R55 R56 R57 R58 R59",
               "mic": "U12 C25", "mic2": "U18 C56", "dispsup": "J6 C52 C53 R12 R13", "camera": "J8 C79 C80 C82 C83 R53 R46 R47 R48 R49", "camsup": "U21 U22 C77 C78 C81 R52", "camclk": "R50 R51"},
    "fixed": {"J1": (17.0, 53.0, "F", 0), "J2": (20.0, 81.5, "F", 0), "J3": (13.0, 121.5, "F", 0), "J4": (35.0, 130.5, "F", 0),
              "U1": (12.5, 108.7, "F", 180),  # turned: the display's pairs and the memories' pins look right, where there is room
              "J6": (44.0, 131.6, "B", 0), "LS1": (35.0, 19.6, "B", 0), "U20": (50.0, 20.0, "B", 90), "D3": (56.8, 20.0, "B", 0), "SW4": (66.95, 19.4, "B", 90),
              # Above the display, left of the earpiece: the colour of the light and the ultraviolet, each behind a window.
              "U23": (8.6, 19.6, "B", 90), "D4": (13.2, 19.6, "B", 0),
              "C28": (58.15, 127.3, "B", -90), "R45": (46.6275, 18.95, "B", -180), "U24": (4.5, 19.6, "B", -90), "U25": (17.6, 19.4, "B", 0), "C84": (6.7, 21.9675, "B", 90), "C85": (2.2, 18.9425, "B", 90),
              "C86": (7.845, 17.885, "B", -180), "C87": (16.0325, 17.75, "B", 0), "C88": (17.9575, 17.75, "B", 0), "C89": (20.4175, 19.8, "B", -180), "C90": (19.2625, 21.55, "B", -180), "R54": (15.5125, 19.26, "B", -90),
              "R55": (19.9475, 17.5, "B", 0), "R56": (20.6875, 21.26, "B", 90), "R57": (17.1775, 21.05, "B", 0), "R58": (15.6675, 21.56, "B", 90), "R59": (17.2725, 22.05, "B", -180),
              "TP1": (23.6, 127.4, "B", 0), "TP2": (26.0, 127.4, "B", 0),
              # A floor plan for the rest: one part of each block. Left alone, the placer put everything by the MCU and left the top half empty.
              # The charger by hand: coil at SW, PMID's and BTST's capacitors at their pins, VSYS and battery to the right.
              "U2": (46.5, 133.45, "F", 0), "L1": (48.3, 127.0, "F", 0), "C2": (44.6, 127.5, "F", 90), "C6": (46.2, 129.85, "F", 180), "C3": (50.0, 131.0, "F", 90),
              "C8": (50.0, 134.1, "F", -90), "C1": (42.7, 126.6, "F", 90), "C7": (40.3, 126.2, "F", 180), "C4": (53.5, 135.3, "F", 0), "C5": (57.0, 135.3, "F", 0),
              # The MCU's own converter at its pins R11 to R13, and its capacitors along its left side, which no net needs as a way out.
              "L5": (11.5, 100.1, "F", 180), "C40": (10.2, 98.4, "F", 0), "C39": (15.5, 100.1, "F", 180),
              **{f"C{n}": (3.8, round(102.3 + 1.1 * i, 2), "F", 180) for i, n in enumerate((41, 42, *range(60, 71)))},
              "C59": (53.4, 18.4, "B", 90), "C76": (53.4, 21.4, "B", 90),
              "J5": (57.0, 129.5, "F", 180), "U4": (25.0, 90.0, "F", 0), "U5": (15.5, 128.0, "F", 0), "U6": (10.5, 133.5, "F", 0),
              "U9": (27.0, 104.5, "F", 0), "U10": (27.0, 111.5, "F", 0), "U3": (14.0, 92.0, "F", 0), "U15": (9.0, 59.5, "F", 0), "U16": (13.0, 74.5, "F", 0),
              "U17": (25.0, 118.0, "F", 0), "J7": (17.0, 24.0, "F", 0), "SW1": (3.05, 46.0, "F", -90), "SW2": (3.05, 27.0, "F", -90), "SW3": (3.05, 35.0, "F", -90),
              "U12": (24.5, 133.79, "F", 0), "U18": (24.0, 19.69, "F", 0), "U19": (25.0, 27.5, "F", 0), "U11": (13.0, 33.0, "F", 0), "U13": (13.0, 43.0, "F", 0),
              "U8": (24.0, 68.5, "F", 0), "U7": (23.6, 38.5, "F", 0), "L3": (30.5, 90.9, "F", 180), "L2": (18.3, 91.7, "F", 0),
              "J8": (38.0, 26.25, "F", 90), "U21": (59.7, 33.2, "F", 0), "U22": (65.9, 33.2, "F", 180),
              # The camera's capacitors at the contacts and pins they serve, and the clock's resistor at the processor.
              "C77": (56.9, 33.7, "F", 90), "C78": (62.28, 33.2, "F", 90), "C81": (63.25, 33.2, "F", 90), "C80": (33.7, 22.0, "F", 180), "R53": (31.6, 22.0, "F", 0),
              "C83": (33.7, 23.5, "F", 180), "C82": (33.7, 24.6, "F", 180), "C79": (33.7, 25.7, "F", 180), "R50": (14.5, 98.5, "F", 0),
              "H1": (29.5, 62.0, "F", 0), "H2": (29.5, 96.0, "F", 0), "H3": (29.5, 122.5, "F", 0), "H4": (4.5, 129.5, "F", 0), "H5": (65.5, 129.5, "F", 0)},
    "classes": {"Supply 3A": (["VBUS_IN", "VSYS", "BAT", "BAT_CHG", "PMID", "BQ_SW"], 1.0),
                "Supply 2A": (["VBAT_4G", "V4G_S", "+5V", "SW_5V", "SW_3V3"], 0.6),
                "Supply 1A": (["+3V3", "+3V3_RF", "+3V3_TH", "VBUS_PER", "VBUS_PER_S", "CAN_5V", "CAN_5V_S", "SPK_*", "VDD11", "SW_SMPS", "CAM_2V8", "CAM_1V5", "CAM_AVDD"], 0.3),
                "DSI100": (["DSI_*"], "100"), "USB90": (["USB_DP", "USB_DM", "PWR_DP", "PWR_DM"], "90"), "Supply": (["GND", "SW_BL", "LED_A", "LED_K"], 0.25)},
    "planes": ["GND", "GND", "+3V3"],
}
