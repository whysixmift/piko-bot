import heapq
import json
import math
import os
import uuid
import pcbnew

PROJ_DIR = os.path.dirname(os.path.abspath(__file__))
PROJ_NAME = "piko_bot"
SYM_DIR = "/app/extensions/Library/symbols"
FP_DIR = "/app/extensions/Library/footprints"
LOCAL_PRETTY = os.path.join(PROJ_DIR, "piko_bot.pretty")
LOCAL_SYM = os.path.join(PROJ_DIR, "piko_bot.kicad_sym")


def uid():
    return str(uuid.uuid4())


def extract_symbol(sym_file, sym_name):
    path = os.path.join(SYM_DIR, sym_file)
    with open(path, "r", encoding="utf-8") as f:
        txt = f.read()
    token = f'(symbol "{sym_name}"'
    idx = txt.find(token)
    if idx == -1:
        raise RuntimeError(f"Symbol {sym_name} not found in {path}")
    depth = 0
    for i in range(idx, len(txt)):
        if txt[i] == "(":
            depth += 1
        elif txt[i] == ")":
            depth -= 1
            if depth == 0:
                return txt[idx : i + 1]
    raise RuntimeError(f"Unclosed symbol {sym_name}")


def make_custom_symbol(name, ref_prefix, pins, width=20.32, embed_prefix=""):
    n_left = (len(pins) + 1) // 2 if len(pins) > 8 else len(pins)
    n_right = len(pins) - n_left if len(pins) > 8 else 0
    rows = max(n_left, n_right)
    half_h = ((rows - 1) * 2.54) / 2.0 + 2.54
    half_w = width / 2.0
    full_name = f"{embed_prefix}{name}"
    lines = [
        f'  (symbol "{full_name}"',
        '    (pin_names (offset 1.016))',
        '    (exclude_from_sim no)',
        '    (in_bom yes)',
        '    (on_board yes)',
        f'    (property "Reference" "{ref_prefix}" (at {-half_w:.2f} {half_h + 1.27:.2f} 0) (effects (font (size 1.27 1.27)) (justify left)))',
        f'    (property "Value" "{name}" (at {half_w:.2f} {half_h + 1.27:.2f} 0) (effects (font (size 1.27 1.27)) (justify right)))',
        '    (property "Footprint" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
        '    (property "Datasheet" "" (at 0 0 0) (effects (font (size 1.27 1.27)) hide))',
        f'    (symbol "{name}_0_1"',
        f'      (rectangle (start {-half_w:.2f} {half_h:.2f}) (end {half_w:.2f} {-half_h:.2f})',
        '        (stroke (width 0.254) (type default))',
        '        (fill (type background))',
        '      )',
        '    )',
        f'    (symbol "{name}_1_1"',
    ]
    top_y = ((rows - 1) * 2.54) / 2.0
    for idx, (pnum, pname, ptype) in enumerate(pins):
        if n_right > 0 and idx >= n_left:
            r = len(pins) - 1 - idx
            px = half_w + 2.54
            py = top_y - r * 2.54
            ang = 180
        else:
            px = -(half_w + 2.54)
            py = top_y - idx * 2.54
            ang = 0
        lines.append(
            f'      (pin {ptype} line (at {px:.2f} {py:.2f} {ang}) (length 2.54)\n'
            f'        (name "{pname}" (effects (font (size 1.27 1.27))))\n'
            f'        (number "{pnum}" (effects (font (size 1.27 1.27))))\n'
            '      )'
        )
    lines.append("    )")
    lines.append("  )")
    return "\n".join(lines), half_w + 2.54, top_y


def create_supermini_footprint():
    os.makedirs(LOCAL_PRETTY, exist_ok=True)
    fp_path = os.path.join(LOCAL_PRETTY, "ESP32-C3_SuperMini.kicad_mod")
    lines = [
        '(footprint "ESP32-C3_SuperMini"',
        '  (version 20241229)',
        '  (generator "piko_bot_gen")',
        '  (layer "F.Cu")',
        '  (descr "ESP32-C3 SuperMini 2x8 2.54mm Socket with 15.24mm Row Spacing")',
        '  (attr through_hole)',
        '  (fp_text reference "U1" (at 0 -13.0) (layer "F.SilkS") (uuid "' + uid() + '") (effects (font (size 1.0 1.0) (thickness 0.15))))',
        '  (fp_text value "ESP32-C3_SuperMini" (at 0 13.0) (layer "F.Fab") (uuid "' + uid() + '") (effects (font (size 1.0 1.0) (thickness 0.15))))',
        '  (fp_rect (start -9.0 -11.25) (end 9.0 11.25) (stroke (width 0.15) (type solid)) (fill none) (layer "F.SilkS") (uuid "' + uid() + '"))',
        '  (fp_rect (start -4.5 -11.25) (end 4.5 -9.2) (stroke (width 0.15) (type solid)) (fill none) (layer "F.SilkS") (uuid "' + uid() + '"))',
        '  (fp_text user "USB-C" (at 0 -10.2) (layer "F.SilkS") (uuid "' + uid() + '") (effects (font (size 0.8 0.8) (thickness 0.14))))',
        '  (fp_rect (start -5.5 6.0) (end 5.5 11.0) (stroke (width 0.12) (type dash)) (fill none) (layer "F.SilkS") (uuid "' + uid() + '"))',
        '  (fp_text user "ANTENNA" (at 0 8.5) (layer "F.SilkS") (uuid "' + uid() + '") (effects (font (size 0.8 0.8) (thickness 0.14))))',
    ]
    for i in range(8):
        y = -8.89 + i * 2.54
        shape = "rect" if i == 0 else "circle"
        lines.append(
            f'  (pad "{i + 1}" thru_hole {shape} (at -7.62 {y:.2f}) (size 1.7 1.7) (drill 1.0) (layers "*.Cu" "*.Mask") (uuid "{uid()}"))'
        )
    for i in range(8):
        y = 8.89 - i * 2.54
        lines.append(
            f'  (pad "{i + 9}" thru_hole circle (at 7.62 {y:.2f}) (size 1.7 1.7) (drill 1.0) (layers "*.Cu" "*.Mask") (uuid "{uid()}"))'
        )
    lines.append(")")
    with open(fp_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines) + "\n")


def create_project_file():
    pro = {
        "board": {
            "design_settings": {
                "defaults": {
                    "board_outline_line_width": 0.1,
                    "copper_line_width": 0.3,
                    "copper_text_size_h": 1.0,
                    "copper_text_size_v": 1.0,
                    "copper_text_thickness": 0.15,
                    "silk_line_width": 0.12,
                    "silk_text_size_h": 1.0,
                    "silk_text_size_v": 1.0,
                    "silk_text_thickness": 0.15,
                },
                "rules": {
                    "min_clearance": 0.2,
                    "min_copper_edge_clearance": 0.3,
                    "min_hole_clearance": 0.25,
                    "min_silk_clearance": 0.0,
                    "min_track_width": 0.2,
                    "min_via_annular_width": 0.15,
                    "min_via_diameter": 0.6,
                    "solder_mask_clearance": 0.05,
                    "solder_mask_min_width": 0.0,
                },
            }
        },
        "meta": {"filename": f"{PROJ_NAME}.kicad_pro", "version": 1},
        "net_settings": {
            "classes": [
                {
                    "bus_width": 12,
                    "clearance": 0.2,
                    "diff_pair_gap": 0.25,
                    "diff_pair_via_gap": 0.25,
                    "diff_pair_width": 0.2,
                    "line_style": 0,
                    "microvia_diameter": 0.3,
                    "microvia_drill": 0.1,
                    "name": "Default",
                    "pcb_color": "rgba(0, 0, 0, 0.0)",
                    "schematic_color": "rgba(0, 0, 0, 0.0)",
                    "track_width": 0.3,
                    "via_diameter": 0.6,
                    "via_drill": 0.3,
                    "wire_width": 6,
                },
                {
                    "bus_width": 12,
                    "clearance": 0.2,
                    "diff_pair_gap": 0.25,
                    "diff_pair_via_gap": 0.25,
                    "diff_pair_width": 0.2,
                    "line_style": 0,
                    "microvia_diameter": 0.3,
                    "microvia_drill": 0.1,
                    "name": "Power",
                    "pcb_color": "rgba(0, 0, 0, 0.0)",
                    "schematic_color": "rgba(0, 0, 0, 0.0)",
                    "track_width": 0.55,
                    "via_diameter": 0.8,
                    "via_drill": 0.4,
                    "wire_width": 6,
                },
            ],
            "netclass_assignments": {
                "/+3V3_A": ["Power"],
                "/+3V3_B": ["Power"],
                "+5V": ["Power"],
                "GND": ["Power"],
                "/SPK+": ["Power"],
                "/SPK-": ["Power"],
            },
        },
        "sheets": [],
    }
    with open(os.path.join(PROJ_DIR, f"{PROJ_NAME}.kicad_pro"), "w", encoding="utf-8") as f:
        json.dump(pro, f, indent=2)


def create_lib_tables():
    fp_table = (
        '(fp_lib_table\n'
        '  (version 7)\n'
        '  (lib (name "piko_bot")(type "KiCad")(uri "${KIPRJMOD}/piko_bot.pretty")(options "")(descr "Local footprints"))\n'
        ')\n'
    )
    with open(os.path.join(PROJ_DIR, "fp-lib-table"), "w", encoding="utf-8") as f:
        f.write(fp_table)

    sym_table = (
        '(sym_lib_table\n'
        '  (version 7)\n'
        '  (lib (name "piko_bot")(type "KiCad")(uri "${KIPRJMOD}/piko_bot.kicad_sym")(options "")(descr "Local symbols"))\n'
        ')\n'
    )
    with open(os.path.join(PROJ_DIR, "sym-lib-table"), "w", encoding="utf-8") as f:
        f.write(sym_table)


def sch_wire(x1, y1, x2, y2):
    return (
        f'  (wire (pts (xy {x1:.2f} {y1:.2f}) (xy {x2:.2f} {y2:.2f}))\n'
        f'    (stroke (width 0) (type default))\n'
        f'    (uuid "{uid()}")\n'
        '  )'
    )


def sch_label(text, x, y, angle=0, justify="left"):
    return (
        f'  (label "{text}" (at {x:.2f} {y:.2f} {angle}) (fields_autoplaced yes)\n'
        f'    (effects (font (size 1.27 1.27)) (justify {justify}))\n'
        f'    (uuid "{uid()}")\n'
        '  )'
    )


def sch_noconnect(x, y):
    return f'  (no_connect (at {x:.2f} {y:.2f}) (uuid "{uid()}"))'


def sch_symbol(lib_id, ref, val, fp, x, y, pins_count, sheet_uuid, angle=0, in_bom="yes", sym_uuid=None):
    suid = sym_uuid or uid()
    lines = [
        f'  (symbol (lib_id "{lib_id}") (at {x:.2f} {y:.2f} {angle}) (unit 1)',
        f'    (exclude_from_sim no) (in_bom {in_bom}) (on_board yes) (dnp no)',
        f'    (uuid "{suid}")',
        f'    (property "Reference" "{ref}" (at {x:.2f} {y - 2.54:.2f} 0) (effects (font (size 1.27 1.27))))',
        f'    (property "Value" "{val}" (at {x:.2f} {y + 2.54:.2f} 0) (effects (font (size 1.27 1.27))))',
        f'    (property "Footprint" "{fp}" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) hide))',
        f'    (property "Datasheet" "~" (at {x:.2f} {y:.2f} 0) (effects (font (size 1.27 1.27)) hide))',
    ]
    for p in range(1, pins_count + 1):
        lines.append(f'    (pin "{p}" (uuid "{uid()}"))')
    lines.extend([
        '    (instances',
        f'      (project "{PROJ_NAME}"',
        f'        (path "/{sheet_uuid}" (reference "{ref}") (unit 1))',
        '      )',
        '    )',
        '  )',
    ])
    return "\n".join(lines), suid


def create_schematic():
    sheet_uuid = uid()
    sym_uuids = {}

    c3_pins = [
        ("1", "GPIO5", "bidirectional"),
        ("2", "GPIO6", "bidirectional"),
        ("3", "GPIO7", "bidirectional"),
        ("4", "GPIO8", "bidirectional"),
        ("5", "GPIO9", "bidirectional"),
        ("6", "GPIO10", "bidirectional"),
        ("7", "GPIO20_RX", "bidirectional"),
        ("8", "GPIO21_TX", "bidirectional"),
        ("9", "GPIO0", "bidirectional"),
        ("10", "GPIO1", "bidirectional"),
        ("11", "GPIO2", "bidirectional"),
        ("12", "GPIO3", "bidirectional"),
        ("13", "GPIO4", "bidirectional"),
        ("14", "3V3", "power_out"),
        ("15", "GND", "power_in"),
        ("16", "5V", "power_in"),
    ]
    c3_sym_lib, c3_px, c3_top = make_custom_symbol("ESP32-C3_SuperMini", "U", c3_pins, width=25.4)
    c3_sym, _, _ = make_custom_symbol("ESP32-C3_SuperMini", "U", c3_pins, width=25.4, embed_prefix="piko_bot:")

    amp_pins = [
        ("1", "LRC", "input"),
        ("2", "BCLK", "input"),
        ("3", "DIN", "input"),
        ("4", "GAIN", "input"),
        ("5", "SD", "input"),
        ("6", "GND", "power_in"),
        ("7", "VIN", "power_in"),
    ]
    amp_sym_lib, amp_px, amp_top = make_custom_symbol("MAX98357A", "U", amp_pins, width=17.78)
    amp_sym, _, _ = make_custom_symbol("MAX98357A", "U", amp_pins, width=17.78, embed_prefix="piko_bot:")

    pwr_pins = [("1", "5V", "passive"), ("2", "GND", "passive")]
    pwr_sym_lib, pwr_px, pwr_top = make_custom_symbol("Conn_PWR_2", "J", pwr_pins, width=12.7)
    pwr_sym, _, _ = make_custom_symbol("Conn_PWR_2", "J", pwr_pins, width=12.7, embed_prefix="piko_bot:")

    spk_pins = [("1", "SPK+", "passive"), ("2", "SPK-", "passive")]
    spk_sym_lib, spk_px, spk_top = make_custom_symbol("Conn_SPK_2", "J", spk_pins, width=12.7)
    spk_sym, _, _ = make_custom_symbol("Conn_SPK_2", "J", spk_pins, width=12.7, embed_prefix="piko_bot:")

    oled_pins = [
        ("1", "VCC", "passive"),
        ("2", "GND", "passive"),
        ("3", "SCL", "passive"),
        ("4", "SDA", "passive"),
    ]
    oled_sym_lib, oled_px, oled_top = make_custom_symbol("Conn_OLED_4", "J", oled_pins, width=12.7)
    oled_sym, _, _ = make_custom_symbol("Conn_OLED_4", "J", oled_pins, width=12.7, embed_prefix="piko_bot:")

    mic_pins = [
        ("1", "VDD", "passive"),
        ("2", "GND", "passive"),
        ("3", "SD", "passive"),
        ("4", "WS", "passive"),
        ("5", "SCK", "passive"),
        ("6", "L/R", "passive"),
    ]
    mic_sym_lib, mic_px, mic_top = make_custom_symbol("Conn_MIC_6", "J", mic_pins, width=12.7)
    mic_sym, _, _ = make_custom_symbol("Conn_MIC_6", "J", mic_pins, width=12.7, embed_prefix="piko_bot:")

    servo_pins = [("1", "5V", "passive"), ("2", "GND", "passive"), ("3", "SIG", "passive")]
    servo_sym_lib, servo_px, servo_top = make_custom_symbol("Conn_SERVO_3", "J", servo_pins, width=12.7)
    servo_sym, _, _ = make_custom_symbol("Conn_SERVO_3", "J", servo_pins, width=12.7, embed_prefix="piko_bot:")

    with open(LOCAL_SYM, "w", encoding="utf-8") as f:
        f.write('(kicad_symbol_lib (version 20241209) (generator "piko_bot_gen")\n')
        for s in [c3_sym_lib, amp_sym_lib, pwr_sym_lib, spk_sym_lib, oled_sym_lib, mic_sym_lib, servo_sym_lib]:
            f.write(s + "\n")
        f.write(")\n")

    std_syms = [
        extract_symbol("power.kicad_sym", "+5V").replace('(symbol "+5V"', '(symbol "power:+5V"', 1),
        extract_symbol("power.kicad_sym", "+3V3").replace('(symbol "+3V3"', '(symbol "power:+3V3"', 1),
        extract_symbol("power.kicad_sym", "GND").replace('(symbol "GND"', '(symbol "power:GND"', 1),
        extract_symbol("power.kicad_sym", "PWR_FLAG").replace('(symbol "PWR_FLAG"', '(symbol "power:PWR_FLAG"', 1),
        extract_symbol("Device.kicad_sym", "C").replace('(symbol "C"', '(symbol "Device:C"', 1),
        extract_symbol("Device.kicad_sym", "C_Polarized").replace('(symbol "C_Polarized"', '(symbol "Device:C_Polarized"', 1),
        extract_symbol("Mechanical.kicad_sym", "MountingHole").replace('(symbol "MountingHole"', '(symbol "Mechanical:MountingHole"', 1),
    ]

    lib_block = "  (lib_symbols\n"
    for s in std_syms:
        lib_block += "    " + s + "\n"
    for s in [c3_sym, amp_sym, pwr_sym, spk_sym, oled_sym, mic_sym, servo_sym]:
        lib_block += s + "\n"
    lib_block += "  )"

    items = []

    def add_sym(lib_id, ref, val, fp, x, y, pins_count, angle=0, in_bom="yes"):
        txt, suid = sch_symbol(lib_id, ref, val, fp, x, y, pins_count, sheet_uuid, angle, in_bom)
        items.append(txt)
        sym_uuids[ref] = suid

    def wire_pin_label(cx, cy, px_off, top_y, idx, n_total, is_right, label_text):
        if is_right:
            r = n_total - 1 - idx
            x = cx + px_off
            y = cy - (top_y - r * 2.54)
            dx = 5.08
            just = "left"
        else:
            x = cx - px_off
            y = cy - (top_y - idx * 2.54)
            dx = -5.08
            just = "right"
        if label_text == "NC":
            items.append(sch_noconnect(x, y))
        else:
            items.append(sch_wire(x, y, x + dx, y))
            items.append(sch_label(label_text, x + dx, y, 0, just))

    u1_x, u1_y = 63.50, 76.20
    add_sym("piko_bot:ESP32-C3_SuperMini", "U1", "C3_A", "piko_bot:ESP32-C3_SuperMini", u1_x, u1_y, 16)
    u1_nets = [
        "I2S_SPK_LRC", "I2S_SPK_DIN", "I2S_AMP_SD", "NC", "NC", "TIE_GPIO10", "UART_B_TO_A", "UART_A_TO_B",
        "I2S_MIC_SCK", "I2S_MIC_WS", "NC", "I2S_MIC_SD", "I2S_SPK_BCLK", "+3V3_A", "GND", "+5V",
    ]
    for i, net in enumerate(u1_nets):
        wire_pin_label(u1_x, u1_y, c3_px, c3_top, i, 16, i >= 8, net)

    u2_x, u2_y = 139.70, 76.20
    add_sym("piko_bot:ESP32-C3_SuperMini", "U2", "C3_B", "piko_bot:ESP32-C3_SuperMini", u2_x, u2_y, 16)
    u2_nets = [
        "I2C_SCL", "SERVO_PWM", "NC", "NC", "NC", "TIE_GPIO10", "UART_A_TO_B", "UART_B_TO_A",
        "NC", "NC", "NC", "NC", "I2C_SDA", "+3V3_B", "GND", "+5V",
    ]
    for i, net in enumerate(u2_nets):
        wire_pin_label(u2_x, u2_y, c3_px, c3_top, i, 16, i >= 8, net)

    u3_x, u3_y = 63.50, 129.54
    add_sym("piko_bot:MAX98357A", "U3", "MAX98357A", "Connector_PinHeader_2.54mm:PinHeader_1x07_P2.54mm_Vertical", u3_x, u3_y, 7)
    u3_nets = ["I2S_SPK_LRC", "I2S_SPK_BCLK", "I2S_SPK_DIN", "NC", "I2S_AMP_SD", "GND", "+5V"]
    for i, net in enumerate(u3_nets):
        wire_pin_label(u3_x, u3_y, amp_px, amp_top, i, 7, False, net)

    add_sym("piko_bot:Conn_SPK_2", "J1", "AMP_SPK_OUT", "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical", 101.60, 129.54, 2)
    for i, net in enumerate(["SPK+", "SPK-"]):
        wire_pin_label(101.60, 129.54, spk_px, spk_top, i, 2, False, net)

    add_sym("piko_bot:Conn_SPK_2", "J2", "SPEAKER_40MM", "Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical", 101.60, 144.78, 2)
    for i, net in enumerate(["SPK+", "SPK-"]):
        wire_pin_label(101.60, 144.78, spk_px, spk_top, i, 2, False, net)

    add_sym("piko_bot:Conn_OLED_4", "J3", "OLED_SSD1306", "Connector_JST:JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical", 139.70, 129.54, 4)
    for i, net in enumerate(["+3V3_B", "GND", "I2C_SCL", "I2C_SDA"]):
        wire_pin_label(139.70, 129.54, oled_px, oled_top, i, 4, False, net)

    add_sym("piko_bot:Conn_MIC_6", "J4", "MIC_INMP441", "Connector_JST:JST_XH_B6B-XH-A_1x06_P2.50mm_Vertical", 139.70, 152.40, 6)
    for i, net in enumerate(["+3V3_A", "GND", "I2S_MIC_SD", "I2S_MIC_WS", "I2S_MIC_SCK", "GND"]):
        wire_pin_label(139.70, 152.40, mic_px, mic_top, i, 6, False, net)

    add_sym("piko_bot:Conn_SERVO_3", "J5", "SERVO_SG90", "Connector_PinHeader_2.54mm:PinHeader_1x03_P2.54mm_Vertical", 182.88, 129.54, 3)
    for i, net in enumerate(["+5V", "GND", "SERVO_PWM"]):
        wire_pin_label(182.88, 129.54, servo_px, servo_top, i, 3, False, net)

    add_sym("piko_bot:Conn_PWR_2", "J6", "PWR_IN_5V", "Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical", 182.88, 149.86, 2)
    for i, net in enumerate(["+5V", "GND"]):
        wire_pin_label(182.88, 149.86, pwr_px, pwr_top, i, 2, False, net)

    caps = [
        ("Device:C_Polarized", "C1", "100uF", "Capacitor_THT:CP_Radial_D6.3mm_P2.50mm", 215.90, 76.20),
        ("Device:C", "C2", "100nF", "Capacitor_SMD:C_0805_2012Metric", 228.60, 76.20),
        ("Device:C_Polarized", "C3", "470uF", "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm", 241.30, 76.20),
        ("Device:C", "C4", "100nF", "Capacitor_SMD:C_0805_2012Metric", 254.00, 76.20),
    ]
    for lib_id, ref, val, fp, cx, cy in caps:
        add_sym(lib_id, ref, val, fp, cx, cy, 2)
        items.append(sch_wire(cx, cy - 3.81, cx, cy - 6.35))
        items.append(sch_label("+5V", cx, cy - 6.35, 0, "left"))
        items.append(sch_wire(cx, cy + 3.81, cx, cy + 6.35))
        items.append(sch_label("GND", cx, cy + 6.35, 0, "left"))

    for idx, hx in enumerate([215.90, 228.60, 241.30, 254.00], start=1):
        add_sym("Mechanical:MountingHole", f"H{idx}", "M2.5", "MountingHole:MountingHole_2.7mm_M2.5", hx, 106.68, 0, in_bom="no")

    pwr_flags = [
        ("#PWR01", "+5V", "power:+5V", 215.90, 127.00),
        ("#FLG01", "PWR_FLAG", "power:PWR_FLAG", 215.90, 132.08),
        ("#PWR02", "GND", "power:GND", 228.60, 127.00),
        ("#FLG02", "PWR_FLAG", "power:PWR_FLAG", 228.60, 132.08),
    ]
    for ref, val, lib_id, px, py in pwr_flags:
        add_sym(lib_id, ref, val, "", px, py, 1, in_bom="no")
    items.append(sch_wire(215.90, 127.00, 215.90, 132.08))
    items.append(sch_wire(228.60, 127.00, 228.60, 132.08))

    add_sym("power:GND", "#PWR03", "GND", "", 241.30, 127.00, 1, in_bom="no")
    items.append(sch_wire(241.30, 127.00, 241.30, 124.46))
    items.append(sch_label("GND", 241.30, 124.46, 0, "left"))

    add_sym("power:+5V", "#PWR04", "+5V", "", 254.00, 127.00, 1, in_bom="no")
    items.append(sch_wire(254.00, 127.00, 254.00, 129.54))
    items.append(sch_label("+5V", 254.00, 129.54, 0, "left"))

    sch_txt = (
        '(kicad_sch (version 20250114) (generator "piko_bot_gen") (generator_version "10.0")\n'
        f'  (uuid "{sheet_uuid}")\n'
        '  (paper "A4")\n'
        + lib_block
        + "\n"
        + "\n".join(items)
        + "\n"
        '  (sheet_instances\n'
        '    (path "/"\n'
        '      (page "1")\n'
        '    )\n'
        '  )\n'
        ')\n'
    )
    with open(os.path.join(PROJ_DIR, f"{PROJ_NAME}.kicad_sch"), "w", encoding="utf-8") as f:
        f.write(sch_txt)
    return sheet_uuid, sym_uuids


def mm(v):
    return int(round(v * 1000000))


def load_fp(board, lib_dir, lib_nick, fp_name, ref, val, x_mm, y_mm, sheet_uuid, sym_uuid, rot_deg=0.0):
    fp = pcbnew.FootprintLoad(lib_dir, fp_name)
    fp.SetFPID(pcbnew.LIB_ID(lib_nick, fp_name))
    fp.SetReference(ref)
    fp.SetValue(val)
    fp.SetPath(pcbnew.KIID_PATH(f"/{sheet_uuid}/{sym_uuid}"))
    fp.SetPosition(pcbnew.VECTOR2I(mm(x_mm), mm(y_mm)))
    if rot_deg != 0.0:
        fp.SetOrientationDegrees(rot_deg)
    board.Add(fp)
    return fp


def add_silk_text(board, text, x_mm, y_mm, size_mm=0.8, thickness_mm=0.14, rot_deg=0.0, layer=pcbnew.F_SilkS):
    t = pcbnew.PCB_TEXT(board)
    t.SetText(text)
    t.SetPosition(pcbnew.VECTOR2I(mm(x_mm), mm(y_mm)))
    t.SetTextSize(pcbnew.VECTOR2I(mm(size_mm), mm(size_mm)))
    t.SetTextThickness(mm(thickness_mm))
    t.SetLayer(layer)
    if rot_deg != 0.0:
        t.SetTextAngleDegrees(rot_deg)
    if layer == pcbnew.B_SilkS:
        t.SetMirrored(True)
    board.Add(t)
    return t


def add_track_seg(board, net, x1, y1, x2, y2, width_mm, layer):
    if abs(x1 - x2) < 1e-4 and abs(y1 - y2) < 1e-4:
        return
    tr = pcbnew.PCB_TRACK(board)
    tr.SetStart(pcbnew.VECTOR2I(mm(x1), mm(y1)))
    tr.SetEnd(pcbnew.VECTOR2I(mm(x2), mm(y2)))
    tr.SetWidth(mm(width_mm))
    tr.SetLayer(layer)
    tr.SetNet(net)
    board.Add(tr)


def add_via(board, net, x_mm, y_mm, diam_mm=0.6, drill_mm=0.3):
    v = pcbnew.PCB_VIA(board)
    v.SetPosition(pcbnew.VECTOR2I(mm(x_mm), mm(y_mm)))
    v.SetWidth(mm(diam_mm))
    v.SetDrill(mm(drill_mm))
    v.SetNet(net)
    board.Add(v)
    return v


def add_rect_zone(board, net, x1, y1, x2, y2, layer, is_keepout=False, allow_tracks=False):
    z = pcbnew.ZONE(board)
    z.SetLayer(layer)
    if is_keepout:
        z.SetIsRuleArea(True)
        z.SetDoNotAllowZoneFills(True)
        z.SetDoNotAllowTracks(not allow_tracks)
        z.SetDoNotAllowVias(not allow_tracks)
        ls = pcbnew.LSET()
        ls.addLayer(pcbnew.F_Cu)
        ls.addLayer(pcbnew.B_Cu)
        z.SetLayerSet(ls)
    else:
        z.SetNet(net)
        z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
        z.SetThermalReliefGap(mm(0.22))
        z.SetThermalReliefSpokeWidth(mm(0.25))
        z.SetMinThickness(mm(0.15))
    outline = z.Outline()
    outline.NewOutline()
    outline.Append(mm(x1), mm(y1))
    outline.Append(mm(x2), mm(y1))
    outline.Append(mm(x2), mm(y2))
    outline.Append(mm(x1), mm(y2))
    board.Add(z)
    return z


class GridRouter:
    def __init__(self, board, step=0.25, w_mm=50.0, h_mm=50.0):
        self.board = board
        self.step = step
        self.nx = int(round(w_mm / step))
        self.ny = int(round(h_mm / step))
        self.keepout = set()
        self.pads = []
        self.obstacles = {0: [], 1: []}
        self.vias = []

    def to_g(self, x_mm, y_mm):
        return int(round(x_mm / self.step)), int(round(y_mm / self.step))

    def to_mm(self, gx, gy):
        return gx * self.step, gy * self.step

    def add_keepout_rect(self, x1, y1, x2, y2):
        gx1 = max(0, int(math.floor(x1 / self.step)))
        gy1 = max(0, int(math.floor(y1 / self.step)))
        gx2 = min(self.nx, int(math.ceil(x2 / self.step)))
        gy2 = min(self.ny, int(math.ceil(y2 / self.step)))
        for gx in range(gx1, gx2 + 1):
            for gy in range(gy1, gy2 + 1):
                self.keepout.add((gx, gy))

    def register_board_pads(self):
        self.smd_pads = []
        for fp in self.board.GetFootprints():
            for p in fp.Pads():
                pos = p.GetPosition()
                sz = p.GetSize()
                hw = sz.x / 2e6
                hh = sz.y / 2e6
                if p.GetDrillSize().x > 0:
                    r = max(hw, hh, p.GetDrillSize().x / 2e6)
                    hw = max(hw, r)
                    hh = max(hh, r)
                    layers = (0, 1)
                else:
                    layers = (0,) if p.IsOnLayer(pcbnew.F_Cu) else (1,)
                self.pads.append((pos.x / 1e6, pos.y / 1e6, hw, hh, p.GetNetname(), layers))

    def _dist_seg(self, px, py, x1, y1, x2, y2):
        dx, dy = x2 - x1, y2 - y1
        if dx == 0 and dy == 0:
            return math.hypot(px - x1, py - y1)
        t = max(0.0, min(1.0, ((px - x1) * dx + (py - y1) * dy) / (dx * dx + dy * dy)))
        return math.hypot(px - (x1 + t * dx), py - (y1 + t * dy))

    def pad_layers_at(self, pt_mm):
        px0, py0 = pt_mm
        for px, py, hw, hh, pnet, layers in self.pads:
            if math.hypot(px0 - px, py0 - py) < 0.05:
                return layers
        return (0, 1)

    def is_free(self, gx, gy, layer, net_name, width_mm, allow_near_pts):
        if gx <= 2 or gx >= self.nx - 2 or gy <= 2 or gy >= self.ny - 2:
            return False
        if (gx, gy) in self.keepout:
            return False
        x, y = self.to_mm(gx, gy)
        half_w = width_mm / 2.0
        clr = 0.22
        for px, py, hw, hh, pnet, layers in self.pads:
            if pnet == net_name or layer not in layers:
                continue
            dx = max(abs(x - px) - hw, 0.0)
            dy = max(abs(y - py) - hh, 0.0)
            if math.hypot(dx, dy) < half_w + clr:
                return False
        for vx, vy, vnet in self.vias:
            if vnet == net_name:
                continue
            if math.hypot(x - vx, y - vy) < 0.30 + half_w + clr:
                return False
        for x1, y1, x2, y2, ow, onet in self.obstacles[layer]:
            if onet == net_name:
                continue
            if self._dist_seg(x, y, x1, y1, x2, y2) < ow / 2.0 + half_w + clr:
                return False
        return True

    def can_via(self, gx, gy, net_name):
        if (gx, gy) in self.keepout:
            return False
        x, y = self.to_mm(gx, gy)
        for px, py, hw, hh, pnet, layers in self.pads:
            dx = max(abs(x - px) - hw, 0.0)
            dy = max(abs(y - py) - hh, 0.0)
            if math.hypot(dx, dy) < 0.32 + 0.25:
                return False
        for vx, vy, vnet in self.vias:
            if math.hypot(x - vx, y - vy) < 0.65 + 0.25:
                return False
        for layer in (0, 1):
            for x1, y1, x2, y2, ow, onet in self.obstacles[layer]:
                if onet == net_name:
                    continue
                if self._dist_seg(x, y, x1, y1, x2, y2) < ow / 2.0 + 0.32 + 0.25:
                    return False
        return True

    def route_net(self, net, pts_mm, width_mm):
        net_name = net.GetNetname()
        if len(pts_mm) < 2:
            return
        connected = [pts_mm[0]]
        for target in pts_mm[1:]:
            best_src = min(connected, key=lambda c: math.hypot(c[0] - target[0], c[1] - target[1]))
            path = self._astar(best_src, target, net_name, width_mm)
            if path is None:
                raise RuntimeError(f"Routing failed for net {net_name} from {best_src} to {target}")
            self._commit_path(net, net_name, best_src, target, path, width_mm)
            connected.append(target)

    def _astar(self, src_mm, dst_mm, net_name, width_mm):
        sg = self.to_g(*src_mm)
        dg = self.to_g(*dst_mm)
        pq = []
        dist = {}
        parent = {}
        src_layers = self.pad_layers_at(src_mm)
        dst_layers = self.pad_layers_at(dst_mm)
        for l in src_layers:
            st = (sg[0], sg[1], l)
            dist[st] = 0.0
            heapq.heappush(pq, (abs(sg[0] - dg[0]) + abs(sg[1] - dg[1]), 0.0, st))
        dirs = [(1, 0), (-1, 0), (0, 1), (0, -1)]
        while pq:
            _, g, st = heapq.heappop(pq)
            if g > dist.get(st, 1e18):
                continue
            gx, gy, l = st
            if (gx, gy) == dg and l in dst_layers:
                seq = []
                cur = st
                while cur in parent:
                    seq.append(cur)
                    cur = parent[cur]
                seq.append(cur)
                seq.reverse()
                return seq
            for dx, dy in dirs:
                nx, ny = gx + dx, gy + dy
                if (nx, ny) != dg and not self.is_free(nx, ny, l, net_name, width_mm, (src_mm, dst_mm)):
                    continue
                step_cost = 1.0
                if l == 0 and dy != 0:
                    step_cost = 1.35
                elif l == 1 and dx != 0:
                    step_cost = 1.35
                nst = (nx, ny, l)
                ng = g + step_cost
                if ng < dist.get(nst, 1e18):
                    dist[nst] = ng
                    parent[nst] = st
                    h = abs(nx - dg[0]) + abs(ny - dg[1])
                    heapq.heappush(pq, (ng + h, ng, nst))
            if (gx, gy) != sg and (gx, gy) != dg and self.can_via(gx, gy, net_name):
                nl = 1 - l
                nst = (gx, gy, nl)
                ng = g + 12.0
                if ng < dist.get(nst, 1e18):
                    dist[nst] = ng
                    parent[nst] = st
                    h = abs(gx - dg[0]) + abs(gy - dg[1])
                    heapq.heappush(pq, (ng + h, ng, nst))
        return None

    def _commit_path(self, net, net_name, src_mm, dst_mm, seq, width_mm):
        layer_map = {0: pcbnew.F_Cu, 1: pcbnew.B_Cu}
        runs = []
        cur_l = seq[0][2]
        cur_pts = [src_mm]
        for i in range(1, len(seq)):
            gx, gy, l = seq[i]
            if l != cur_l:
                vx, vy = self.to_mm(seq[i - 1][0], seq[i - 1][1])
                cur_pts.append((vx, vy))
                runs.append((cur_l, cur_pts))
                add_via(self.board, net, vx, vy, 0.6, 0.3)
                self.vias.append((vx, vy, net_name))
                cur_l = l
                cur_pts = [(vx, vy)]
            else:
                if i == len(seq) - 1:
                    cur_pts.append(dst_mm)
                else:
                    cur_pts.append(self.to_mm(gx, gy))
        runs.append((cur_l, cur_pts))
        for l, pts in runs:
            simplified = [pts[0]]
            for p in pts[1:]:
                if len(simplified) >= 2:
                    x0, y0 = simplified[-2]
                    x1, y1 = simplified[-1]
                    x2, y2 = p
                    if (x1 - x0) * (y2 - y1) == (y1 - y0) * (x2 - x1):
                        simplified[-1] = p
                        continue
                simplified.append(p)
            for (x1, y1), (x2, y2) in zip(simplified[:-1], simplified[1:]):
                add_track_seg(self.board, net, x1, y1, x2, y2, width_mm, layer_map[l])
                self.obstacles[l].append((x1, y1, x2, y2, width_mm, net_name))


def pad_pos_mm(fp, pad_num):
    for p in fp.Pads():
        if p.GetNumber() == str(pad_num):
            pos = p.GetPosition()
            return pos.x / 1e6, pos.y / 1e6
    raise RuntimeError(f"Pad {pad_num} not found on {fp.GetReference()}")


def create_pcb(sheet_uuid, sym_uuids):
    board = pcbnew.NewBoard(os.path.join(PROJ_DIR, f"{PROJ_NAME}.kicad_pcb"))
    board.SetCopperLayerCount(2)

    edge_pts = [(0.0, 0.0), (50.0, 0.0), (50.0, 50.0), (0.0, 50.0), (0.0, 0.0)]
    for (x1, y1), (x2, y2) in zip(edge_pts[:-1], edge_pts[1:]):
        seg = pcbnew.PCB_SHAPE(board)
        seg.SetShape(pcbnew.SHAPE_T_SEGMENT)
        seg.SetLayer(pcbnew.Edge_Cuts)
        seg.SetWidth(mm(0.1))
        seg.SetStart(pcbnew.VECTOR2I(mm(x1), mm(y1)))
        seg.SetEnd(pcbnew.VECTOR2I(mm(x2), mm(y2)))
        board.Add(seg)

    nc_nets = [
        "unconnected-(U1-GPIO8-Pad4)", "unconnected-(U1-GPIO9-Pad5)", "unconnected-(U1-GPIO2-Pad11)",
        "unconnected-(U2-GPIO7-Pad3)", "unconnected-(U2-GPIO8-Pad4)", "unconnected-(U2-GPIO9-Pad5)",
        "unconnected-(U2-GPIO0-Pad9)", "unconnected-(U2-GPIO1-Pad10)", "unconnected-(U2-GPIO2-Pad11)",
        "unconnected-(U2-GPIO3-Pad12)", "unconnected-(U3-GAIN-Pad4)",
    ]
    net_names = [
        "+5V", "/+3V3_A", "/+3V3_B", "GND",
        "/I2S_SPK_LRC", "/I2S_SPK_BCLK", "/I2S_SPK_DIN", "/I2S_AMP_SD",
        "/I2S_MIC_SCK", "/I2S_MIC_WS", "/I2S_MIC_SD",
        "/I2C_SCL", "/I2C_SDA", "/SERVO_PWM",
        "/UART_A_TO_B", "/UART_B_TO_A", "/TIE_GPIO10",
        "/SPK+", "/SPK-",
    ] + nc_nets
    nets = {}
    for n in net_names:
        ni = pcbnew.NETINFO_ITEM(board, n)
        board.Add(ni)
        nets[n] = ni

    mh_fp_dir = os.path.join(FP_DIR, "MountingHole.pretty")
    for idx, (hx, hy) in enumerate([(3.0, 3.0), (47.0, 3.0), (3.0, 47.0), (47.0, 47.0)], start=1):
        load_fp(board, mh_fp_dir, "MountingHole", "MountingHole_2.7mm_M2.5", f"H{idx}", "M2.5", hx, hy, sheet_uuid, sym_uuids[f"H{idx}"])

    u1 = load_fp(board, LOCAL_PRETTY, "piko_bot", "ESP32-C3_SuperMini", "U1", "C3_A", 14.5, 12.25, sheet_uuid, sym_uuids["U1"])
    u2 = load_fp(board, LOCAL_PRETTY, "piko_bot", "ESP32-C3_SuperMini", "U2", "C3_B", 35.5, 12.25, sheet_uuid, sym_uuids["U2"])
    u1.Reference().SetVisible(False)
    u2.Reference().SetVisible(False)

    pin_hdr_dir = os.path.join(FP_DIR, "Connector_PinHeader_2.54mm.pretty")
    jst_dir = os.path.join(FP_DIR, "Connector_JST.pretty")
    cap_tht_dir = os.path.join(FP_DIR, "Capacitor_THT.pretty")
    cap_smd_dir = os.path.join(FP_DIR, "Capacitor_SMD.pretty")

    u3 = load_fp(board, pin_hdr_dir, "Connector_PinHeader_2.54mm", "PinHeader_1x07_P2.54mm_Vertical", "U3", "MAX98357A", 6.5, 28.0, sheet_uuid, sym_uuids["U3"], rot_deg=90.0)
    j1 = load_fp(board, pin_hdr_dir, "Connector_PinHeader_2.54mm", "PinHeader_1x02_P2.54mm_Vertical", "J1", "AMP_SPK_OUT", 6.5, 33.5, sheet_uuid, sym_uuids["J1"], rot_deg=90.0)
    j2 = load_fp(board, jst_dir, "Connector_JST", "JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical", "J2", "SPEAKER_40MM", 7.0, 39.0, sheet_uuid, sym_uuids["J2"])
    j3 = load_fp(board, jst_dir, "Connector_JST", "JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical", "J3", "OLED_SSD1306", 36.5, 29.0, sheet_uuid, sym_uuids["J3"])
    j4 = load_fp(board, jst_dir, "Connector_JST", "JST_XH_B6B-XH-A_1x06_P2.50mm_Vertical", "J4", "MIC_INMP441", 18.5, 45.5, sheet_uuid, sym_uuids["J4"])
    j5 = load_fp(board, pin_hdr_dir, "Connector_PinHeader_2.54mm", "PinHeader_1x03_P2.54mm_Vertical", "J5", "SERVO_SG90", 40.0, 36.5, sheet_uuid, sym_uuids["J5"], rot_deg=90.0)
    j6 = load_fp(board, jst_dir, "Connector_JST", "JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical", "J6", "PWR_IN_5V", 15.5, 36.0, sheet_uuid, sym_uuids["J6"])

    c1 = load_fp(board, cap_tht_dir, "Capacitor_THT", "CP_Radial_D6.3mm_P2.50mm", "C1", "100uF", 27.5, 28.0, sheet_uuid, sym_uuids["C1"])
    c2 = load_fp(board, cap_smd_dir, "Capacitor_SMD", "C_0805_2012Metric", "C2", "100nF", 27.0, 33.0, sheet_uuid, sym_uuids["C2"])
    c3 = load_fp(board, cap_tht_dir, "Capacitor_THT", "CP_Radial_D8.0mm_P3.50mm", "C3", "470uF", 31.0, 38.0, sheet_uuid, sym_uuids["C3"])
    c4 = load_fp(board, cap_smd_dir, "Capacitor_SMD", "C_0805_2012Metric", "C4", "100nF", 40.5, 41.0, sheet_uuid, sym_uuids["C4"])
    for fp in [u3, j1, j2, j3, j4, j5, j6, c1, c2, c3, c4]:
        fp.Reference().SetVisible(False)
        fp.Value().SetVisible(False)

    def assign_pads(fp, mapping):
        for p in fp.Pads():
            num = p.GetNumber()
            if num in mapping and mapping[num] in nets:
                p.SetNet(nets[mapping[num]])

    assign_pads(u1, {
        "1": "/I2S_SPK_LRC", "2": "/I2S_SPK_DIN", "3": "/I2S_AMP_SD",
        "4": "unconnected-(U1-GPIO8-Pad4)", "5": "unconnected-(U1-GPIO9-Pad5)",
        "6": "/TIE_GPIO10", "7": "/UART_B_TO_A", "8": "/UART_A_TO_B",
        "9": "/I2S_MIC_SCK", "10": "/I2S_MIC_WS", "11": "unconnected-(U1-GPIO2-Pad11)",
        "12": "/I2S_MIC_SD", "13": "/I2S_SPK_BCLK", "14": "/+3V3_A", "15": "GND", "16": "+5V",
    })
    assign_pads(u2, {
        "1": "/I2C_SCL", "2": "/SERVO_PWM",
        "3": "unconnected-(U2-GPIO7-Pad3)", "4": "unconnected-(U2-GPIO8-Pad4)", "5": "unconnected-(U2-GPIO9-Pad5)",
        "6": "/TIE_GPIO10", "7": "/UART_A_TO_B", "8": "/UART_B_TO_A",
        "9": "unconnected-(U2-GPIO0-Pad9)", "10": "unconnected-(U2-GPIO1-Pad10)",
        "11": "unconnected-(U2-GPIO2-Pad11)", "12": "unconnected-(U2-GPIO3-Pad12)",
        "13": "/I2C_SDA", "14": "/+3V3_B", "15": "GND", "16": "+5V",
    })
    assign_pads(u3, {
        "1": "/I2S_SPK_LRC", "2": "/I2S_SPK_BCLK", "3": "/I2S_SPK_DIN",
        "4": "unconnected-(U3-GAIN-Pad4)", "5": "/I2S_AMP_SD", "6": "GND", "7": "+5V",
    })
    assign_pads(j1, {"1": "/SPK+", "2": "/SPK-"})
    assign_pads(j2, {"1": "/SPK+", "2": "/SPK-"})
    assign_pads(j3, {"1": "/+3V3_B", "2": "GND", "3": "/I2C_SCL", "4": "/I2C_SDA"})
    assign_pads(j4, {"1": "/+3V3_A", "2": "GND", "3": "/I2S_MIC_SD", "4": "/I2S_MIC_WS", "5": "/I2S_MIC_SCK", "6": "GND"})
    assign_pads(j5, {"1": "+5V", "2": "GND", "3": "/SERVO_PWM"})
    assign_pads(j6, {"1": "+5V", "2": "GND"})
    for c in [c1, c2, c3, c4]:
        assign_pads(c, {"1": "+5V", "2": "GND"})
    for fp, pnum in [(j3, "2"), (j4, "2"), (j4, "6")]:
        for p_item in fp.Pads():
            if p_item.GetNumber() == pnum:
                p_item.SetLocalZoneConnection(pcbnew.ZONE_CONNECTION_FULL)

    add_rect_zone(board, None, 8.5, 17.5, 20.5, 24.5, pcbnew.F_Cu, is_keepout=True)
    add_rect_zone(board, None, 29.5, 17.5, 41.5, 24.5, pcbnew.F_Cu, is_keepout=True)
    add_rect_zone(board, None, 32.0, 40.5, 32.6, 49.4, pcbnew.F_Cu, is_keepout=True, allow_tracks=True)

    add_rect_zone(board, nets["GND"], 0.4, 0.4, 49.6, 49.6, pcbnew.F_Cu, is_keepout=False)
    add_rect_zone(board, nets["GND"], 0.4, 0.4, 49.6, 49.6, pcbnew.B_Cu, is_keepout=False)

    router = GridRouter(board, step=0.25)
    router.add_keepout_rect(8.0, 17.0, 21.0, 25.0)
    router.add_keepout_rect(29.0, 17.0, 42.0, 25.0)
    router.add_keepout_rect(0.0, 0.0, 5.8, 5.8)
    router.add_keepout_rect(44.2, 0.0, 50.0, 5.8)
    router.add_keepout_rect(0.0, 44.2, 5.8, 50.0)
    router.add_keepout_rect(44.2, 44.2, 50.0, 50.0)
    router.register_board_pads()

    def p(fp, n):
        return pad_pos_mm(fp, n)

    routes = [
        ("+5V", [p(j6, 1), p(c2, 1), p(c1, 1), p(u3, 7), p(u1, 16), p(c3, 1), p(c4, 1), p(j5, 1), p(u2, 16)], 0.55),
        ("/SPK+", [p(j1, 1), p(j2, 1)], 0.55),
        ("/SPK-", [p(j1, 2), p(j2, 2)], 0.55),
        ("/TIE_GPIO10", [p(u1, 6), p(u2, 6)], 0.30),
        ("/UART_B_TO_A", [p(u1, 7), p(u2, 8)], 0.30),
        ("/UART_A_TO_B", [p(u1, 8), p(u2, 7)], 0.30),
        ("/+3V3_A", [p(u1, 14), p(j4, 1)], 0.35),
        ("/I2C_SDA", [p(u2, 13), p(j3, 4)], 0.30),
        ("/I2C_SCL", [p(u2, 1), p(j3, 3)], 0.30),
        ("/+3V3_B", [p(u2, 14), p(j3, 1)], 0.35),
        ("/I2S_SPK_LRC", [p(u1, 1), p(u3, 1)], 0.30),
        ("/I2S_SPK_BCLK", [p(u1, 13), p(u3, 2)], 0.30),
        ("/I2S_SPK_DIN", [p(u1, 2), p(u3, 3)], 0.30),
        ("/I2S_AMP_SD", [p(u1, 3), p(u3, 5)], 0.30),
        ("/I2S_MIC_SCK", [p(u1, 9), p(j4, 5)], 0.30),
        ("/I2S_MIC_WS", [p(u1, 10), p(j4, 4)], 0.30),
        ("/I2S_MIC_SD", [p(u1, 12), p(j4, 3)], 0.30),
        ("/SERVO_PWM", [p(u2, 2), p(j5, 3)], 0.30),
    ]
    for net_name, pts, w_mm in routes:
        router.route_net(nets[net_name], pts, w_mm)

    for vx, vy in [
        (3.5, 10.0), (3.5, 20.0), (3.5, 30.0), (3.5, 40.0),
        (25.0, 8.0), (25.0, 22.0), (25.0, 40.0), (25.0, 48.0),
        (46.5, 10.0), (46.5, 20.0), (46.5, 30.0), (46.5, 40.0),
        (12.0, 48.0), (38.0, 48.0),
    ]:
        gx, gy = router.to_g(vx, vy)
        if router.can_via(gx, gy, "GND"):
            add_via(board, nets["GND"], vx, vy, 0.6, 0.3)

    add_silk_text(board, "PIKO BOT v1.0", 25.0, 24.0, size_mm=0.8, thickness_mm=0.14, layer=pcbnew.B_SilkS)
    add_silk_text(board, "C3_A", 14.5, 6.0, size_mm=0.9, thickness_mm=0.15)
    add_silk_text(board, "C3_B", 35.5, 6.0, size_mm=0.9, thickness_mm=0.15)
    add_silk_text(board, "MAX98357A", 14.0, 26.0, size_mm=0.8, thickness_mm=0.14, layer=pcbnew.B_SilkS)
    add_silk_text(board, "SPK", 12.5, 39.0, size_mm=0.8, thickness_mm=0.14, layer=pcbnew.B_SilkS)
    add_silk_text(board, "PWR 5V", 17.0, 32.5, size_mm=0.8, thickness_mm=0.14, layer=pcbnew.B_SilkS)
    add_silk_text(board, "OLED", 40.0, 26.2, size_mm=0.8, thickness_mm=0.14, layer=pcbnew.B_SilkS)
    add_silk_text(board, "SERVO", 40.5, 34.0, size_mm=0.8, thickness_mm=0.14, layer=pcbnew.B_SilkS)
    add_silk_text(board, "MIC INMP441", 25.0, 42.5, size_mm=0.8, thickness_mm=0.14, layer=pcbnew.B_SilkS)

    add_silk_text(board, "VCC GND SCL SDA", 40.0, 32.0, size_mm=0.8, thickness_mm=0.14, layer=pcbnew.B_SilkS)
    add_silk_text(board, "5V GND SIG", 40.5, 39.0, size_mm=0.8, thickness_mm=0.14, layer=pcbnew.B_SilkS)
    add_silk_text(board, "VDD GND SD WS SCK L/R", 24.8, 48.2, size_mm=0.8, thickness_mm=0.14, layer=pcbnew.B_SilkS)
    add_silk_text(board, "+ -", 8.2, 41.8, size_mm=0.8, thickness_mm=0.14, layer=pcbnew.B_SilkS)
    add_silk_text(board, "5V GND", 16.8, 39.0, size_mm=0.8, thickness_mm=0.14, layer=pcbnew.B_SilkS)

    filler = pcbnew.ZONE_FILLER(board)
    filler.Fill(board.Zones())

    pcb_path = os.path.join(PROJ_DIR, f"{PROJ_NAME}.kicad_pcb")
    pcbnew.SaveBoard(pcb_path, board)


if __name__ == "__main__":
    create_supermini_footprint()
    create_project_file()
    create_lib_tables()
    sheet_uuid, sym_uuids = create_schematic()
    create_pcb(sheet_uuid, sym_uuids)
    print("Generated KiCad project successfully.")
