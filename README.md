# Piko Bot — Smart Desk Companion Robot Hardware & CAD

Complete **50 × 50 mm 2-layer KiCad 10 PCB** and **3D-printable enclosure model** for **Piko Bot**, a dual-ESP32-C3 smart desk companion robot.

![Piko Bot 3D CAD Assembly](docs/piko_cad.png)

![Piko Bot 50x50mm KiCad PCB 3D Render](docs/pcb_3d_top.png)

---

## Repository Structure

```text
piko_bot/
├── cad/
│   └── Piko.glb                 # 3D robot enclosure / body model
├── manufacturing/
│   ├── gerbers/                 # Gerber & Excellon drill files ready for fab
│   └── piko_bot_bom.csv         # Bill of Materials
├── piko_bot.pretty/
│   └── ESP32-C3_SuperMini.kicad_mod
├── generate_pcb.py              # Reproducible KiCad schematic + PCB generator
├── piko_bot.kicad_pro           # KiCad project file
├── piko_bot.kicad_sch           # KiCad schematic (0 ERC violations)
├── piko_bot.kicad_pcb           # KiCad PCB layout (0 DRC violations)
├── piko_bot.kicad_sym           # Local symbol library
├── fp-lib-table / sym-lib-table # Project library tables
├── erc_report.txt               # KiCad CLI ERC report
└── drc_report.txt               # KiCad CLI DRC + schematic parity report
```

---

## PCB Specifications

- **Dimensions**: `50.0 × 50.0 mm`, 2-layer FR-4, `1.6 mm` thickness
- **Mounting**: 4× M2.5 mounting holes (`2.7 mm` drill) inset `3.0 mm` from each corner
- **Orientation**: Mounted vertically inside the rear torso shell with both ESP32-C3 SuperMini USB-C ports facing outward at the top edge (`y = 0 mm`)
- **Trace Widths**:
  - `0.55 mm` for `+5V` and speaker (`SPK+` / `SPK-`)
  - `0.35 mm` for `+3V3_A` and `+3V3_B` (isolated per-MCU 3.3V rails)
  - `0.30 mm` for I2S, I2C, UART, PWM, and GPIO signals
- **Decoupling & EMI**:
  - `100 µF` electrolytic (`C1`) + `100 nF` 0805 (`C2`) next to `MAX98357A` power rail
  - `470 µF` electrolytic (`C3`) + `100 nF` 0805 (`C4`) next to `SG90` servo header
  - Solid `GND` pours on `F.Cu` and `B.Cu` with stitching vias and a copper-pour isolation slot between the servo return path and I2S audio ground
  - Explicit copper/via/track keep-out zones beneath both ESP32-C3 SuperMini Wi-Fi antennas

---

## Pin Mapping

### `U1` (`C3_A` — Audio / Voice MCU)
| SuperMini Pin | Net | Destination |
|---|---|---|
| `1` (`GPIO5`) | `/I2S_SPK_LRC` | `U3` (`MAX98357A`) Pin 1 (`LRC`) |
| `2` (`GPIO6`) | `/I2S_SPK_DIN` | `U3` (`MAX98357A`) Pin 3 (`DIN`) |
| `3` (`GPIO7`) | `/I2S_AMP_SD` | `U3` (`MAX98357A`) Pin 5 (`SD`) |
| `6` (`GPIO10`) | `/TIE_GPIO10` | `U2` (`C3_B`) Pin 6 (`GPIO10`) |
| `7` (`GPIO20_RX`) | `/UART_B_TO_A` | `U2` (`C3_B`) Pin 8 (`GPIO21_TX`) |
| `8` (`GPIO21_TX`) | `/UART_A_TO_B` | `U2` (`C3_B`) Pin 7 (`GPIO20_RX`) |
| `9` (`GPIO0`) | `/I2S_MIC_SCK` | `J4` (`MIC_INMP441`) Pin 5 (`SCK`) |
| `10` (`GPIO1`) | `/I2S_MIC_WS` | `J4` (`MIC_INMP441`) Pin 4 (`WS`) |
| `12` (`GPIO3`) | `/I2S_MIC_SD` | `J4` (`MIC_INMP441`) Pin 3 (`SD`) |
| `13` (`GPIO4`) | `/I2S_SPK_BCLK` | `U3` (`MAX98357A`) Pin 2 (`BCLK`) |
| `14` (`3V3`) | `/+3V3_A` | `J4` (`MIC_INMP441`) Pin 1 (`VDD`) |
| `15` (`GND`) | `GND` | Common `GND` |
| `16` (`5V`) | `+5V` | Common `+5V` |

### `U2` (`C3_B` — Display & Servo MCU)
| SuperMini Pin | Net | Destination |
|---|---|---|
| `1` (`GPIO5`) | `/I2C_SCL` | `J3` (`OLED_SSD1306`) Pin 3 (`SCL`) |
| `2` (`GPIO6`) | `/SERVO_PWM` | `J5` (`SERVO_SG90`) Pin 3 (`SIG`) |
| `6` (`GPIO10`) | `/TIE_GPIO10` | `U1` (`C3_A`) Pin 6 (`GPIO10`) |
| `7` (`GPIO20_RX`) | `/UART_A_TO_B` | `U1` (`C3_A`) Pin 8 (`GPIO21_TX`) |
| `8` (`GPIO21_TX`) | `/UART_B_TO_A` | `U1` (`C3_A`) Pin 7 (`GPIO20_RX`) |
| `13` (`GPIO4`) | `/I2C_SDA` | `J3` (`OLED_SSD1306`) Pin 4 (`SDA`) |
| `14` (`3V3`) | `/+3V3_B` | `J3` (`OLED_SSD1306`) Pin 1 (`VCC`) |
| `15` (`GND`) | `GND` | Common `GND` |
| `16` (`5V`) | `+5V` | Common `+5V` |

### External Connectors
- **`U3` (`MAX98357A`, 1×7 2.54 mm)**: `LRC`, `BCLK`, `DIN`, `GAIN (NC)`, `SD`, `GND`, `VIN (+5V)`
- **`J1` (`AMP_SPK_OUT`, 1×2 2.54 mm) → `J2` (`SPEAKER_40MM`, JST-XH 2-pin)**: `SPK+`, `SPK-`
- **`J3` (`OLED_SSD1306`, JST-XH 4-pin)**: `VCC (+3V3_B)`, `GND`, `SCL`, `SDA`
- **`J4` (`MIC_INMP441`, JST-XH 6-pin)**: `VDD (+3V3_A)`, `GND`, `SD`, `WS`, `SCK`, `L/R (GND)`
- **`J5` (`SERVO_SG90`, 1×3 2.54 mm)**: `5V`, `GND`, `SIG`
- **`J6` (`PWR_IN_5V`, JST-XH 2-pin)**: `5V`, `GND`

---

## Verification & Regeneration

Verified with **KiCad 10.0.4**:
- `kicad-cli sch erc --severity-all`: **0 violations**
- `kicad-cli pcb drc --schematic-parity --refill-zones --severity-all`: **0 violations**, **0 unconnected items**, **0 schematic parity issues**

To regenerate the schematic, PCB, and manufacturing outputs from scratch:

```bash
flatpak run --command=python3 org.kicad.KiCad generate_pcb.py
flatpak run --command=kicad-cli org.kicad.KiCad sch erc --severity-all --exit-code-violations piko_bot.kicad_sch
flatpak run --command=kicad-cli org.kicad.KiCad pcb drc --schematic-parity --refill-zones --severity-all --exit-code-violations piko_bot.kicad_pcb
```
