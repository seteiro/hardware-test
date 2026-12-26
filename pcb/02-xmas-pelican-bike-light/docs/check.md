# 圣诞鹈鹕夜骑彩灯板 · Christmas Pelican Bike Light

**Revision A** · 5 V USB-C ornament · two copper layers · 1.6 mm FR-4 · ENIG · green solder mask · white legend

The exposed sun is the switch. With the face in light, all six LEDs should be off. Cover the sensor to turn on the two steady lamps and alternate the four lights on the hat. Uncover it to turn everything off again.

## Manufacturing

- Use the complete [fabrication archive](../build/xmas_pelican_fab.zip) or the identical [CAM files](../build/fab/). Nine Gerbers cover two copper layers, two masks, two paste stencils, two legends and the profile. The job file includes the stackup. Use both metric Excellon files, including the four plated connector slots.
- The KiCad bounding box is approximately **131.58 × 108.18 mm**, including the 0.05 mm profile stroke. Route on the line center. The front and back pours have 0.25 mm local clearance. The minimum routed line is 0.24 mm. The 12 tented vias have 0.30 mm holes in 0.68 mm lands. Copper-to-edge DRC uses 0.50 mm.
- Each wheel has a 20 mm outside radius, a 3.4 mm nominal rim and five 3.4 mm spokes. The ten windows each use two straight flanks, a rim arc and three tangent 1.9 mm fillets. Use a 2 mm profile cutter. The handlebar and main triangle create two additional openings. The narrowest specified frame tube is 3.6 mm. A 1.30 mm inward offset of the saved profile retains one connected part and all 13 openings.
- The hanging hole is a **Ø3.20 mm non-plated through hole** at X 98.20, Y 78.70 mm in top-view board coordinates. The editable board represents it as one circular internal Edge.Cuts contour. During fabrication export the generator replaces this one contour with an equal KiCad NPTH in a transient copy. The supplied NC file contains one 3.200 mm hit and the profile Gerber omits that circle. Keep these files together to avoid double machining or omitting the hole. The hole wall is approximately 3.06 mm from the perimeter. Both copper planes, all pads, traces and vias clear a 3.11 mm radius exclusion around its center.
- J1 faces out across the tail edge at Y 111.50 mm. The footprint’s edge guide projects 0.25 mm beyond the board. A 16 mm-wide straight insertion path centered on X 90.50 mm clears the rear wheel. Confirm fit with the chosen cable overmold on the first article.
- The [component manifest](../build/components_manifest.json) uses KiCad footprint origins and top-view board coordinates in millimeters. For LDR1 and the two through-hole LEDs the origin is pin 1. The sun center is X 132.00, Y 97.00 mm.

## Pad audit

The release script reopens the saved PCB and compares the multiset of **all 67 pad-to-net assignments on 23 footprints** against a separate expected netlist. It checks pad functions and square cathode lands, footprint IDs, side, placement, rotation and installed STEP files. The [machine-readable results](../build/verification.json) include all 17 nets.

| Part | Value or type | Pad assignments |
|---|---|---|
| J1 | GCT USB4125, power only | A5 CC1, B5 CC2, A9 and B9 +5V, A12 and B12 GND, all four SH slots GND |
| R1 | 5.1 kΩ | 1 CC1, 2 GND |
| R2 | 5.1 kΩ | 1 CC2, 2 GND |
| C1 | 10 µF | 1 +5V, 2 GND |
| C2 | 100 nF | 1 +5V, 2 GND |
| LDR1 | 7 × 6 mm photoresistor | 1 +5V, 2 SUN_NODE |
| R3 | 100 kΩ | 1 SUN_NODE, 2 GND |
| U1A | 74HC132D | 1 and 2 SUN_NODE, 3 NIGHT_EN |
| U1B | 74HC132D | 4 and 5 NIGHT_EN, 6 NIGHT_EN_N |
| U1C | 74HC132D | 9 NIGHT_EN, 10 RC_OSC, 8 OSC_A |
| U1D | 74HC132D | 12 NIGHT_EN, 13 OSC_A, 11 OSC_B |
| U1 power | 74HC132D | 14 +5V, 7 GND |
| Q1 | AO3401 P-channel | 1 gate NIGHT_EN_N, 2 source +5V, 3 drain LAMP_5V |
| R4 | 220 kΩ | 1 OSC_A, 2 RC_OSC |
| C3 | 2.2 µF | 1 RC_OSC, 2 GND |
| D1 | Cool white, 5 mm | 1 K D1_K, 2 A LAMP_5V |
| R5 | 150 Ω | 1 D1_K, 2 GND |
| D2 | Deep red, 5 mm | 1 K D2_K, 2 A LAMP_5V |
| R6 | 220 Ω | 1 D2_K, 2 GND |
| D3 | Red, phase A | 1 K OSC_A, 2 A D3_A |
| R7 | 680 Ω | 1 D3_A, 2 +5V |
| D4 | Green, phase B | 1 K OSC_B, 2 A D4_A |
| R8 | 510 Ω | 1 D4_A, 2 +5V |
| D5 | Warm white, phase A | 1 K OSC_A, 2 A D5_A |
| R9 | 510 Ω | 1 D5_A, 2 +5V |
| D6 | Red pom-pom, phase B | 1 K OSC_B, 2 A D6_A |
| R10 | 680 Ω | 1 D6_A, 2 +5V |

Fit 0805 resistors at 1% and at least 0.125 W. Use nonpolar 0805 ceramic capacitors rated for at least 10 V and check C3 effective capacitance at bias. Place D1 and D2 flat edges on the square cathode pads. D3–D6 use pad 1 at the closed end of the silk bracket for the cathode. Large dots supplement the library indicators for U1 and Q1 pin 1. U1B drives [Q1](https://www.aosmd.com/res/datasheets/AO3401.pdf) directly. Optional R11 is omitted. C2 sits beside pin 14 with a short return to the ground plane shared by pin 7.

## Operation and calculated limits

| State | NIGHT_EN | NIGHT_EN_N | OSC_A | OSC_B | Emitting LEDs |
|---|---|---|---|---|---|
| Light | Low | High | High | High | None |
| Dark, A | High | Low | Low | High | D1, D2, D3, D5 |
| Dark, B | High | Low | High | Low | D1, D2, D4, D6 |

The divider follows `Vsun = 5 × 100k / (100k + Rldr)`. At 10 kΩ the input is 4.55 V. At 1 MΩ it is 0.455 V. Specify a sensor with more than 1 MΩ dark resistance, 5.08 mm formed lead pitch and leads suitable for 0.8 mm holes. A short opaque sleeve around the sensor can reject reflections. Its nearest LED is about 30 mm away, leaving room for a finger or cap.

Use the **Toshiba 74HC132D in SOIC-14** for the timing estimate. The [Toshiba data sheet, section 12.1](https://www.mouser.com/datasheet/2/408/74HC132D_datasheet_en_20201110-980971.pdf#page=4) gives typical rising and falling thresholds of 2.70 V and 1.60 V at 4.5 V. Scaling these ratios to 5 V gives approximately 3.00 V and 1.78 V. Thus darkness sets near 181 kΩ and light resets near 67 kΩ. Different vendors can have significantly different hysteresis, as shown in the [Nexperia transfer characteristics](https://assets.nexperia.com/documents/data-sheet/74HC_HCT132.pdf#page=7).

In daylight pin 9 is low, pin 8 holds C3 charged through R4 and pin 12 holds pin 11 high. With both cathode buses high, the hat LEDs have essentially no forward bias. Q1 has approximately zero gate-to-source voltage. In darkness the gate falls to ground, giving approximately −5 V gate-to-source voltage. Both steady lights are then powered and the two remaining NAND gates alternate the hat lights.

- At a nominal 5 V, D1 draws `(5 − 3.2) / 150 = 12.0 mA`. D2 draws `(5 − 2.0) / 220 = 13.6 mA`. The series resistors dissipate approximately 22 and 41 mW.
- Each active phase sinks one red LED and one InGaN green or white LED. With 0.30 V at the low output, red at 2.0 V draws 3.97 mA and green or white at 2.8 V draws 3.73 mA. An active output therefore sinks about 7.70 mA. The two steady lamps and one active pair draw about 33.3 mA combined.
- To stay below 10 mA per sink, qualify red parts with at least 1.95 V and green and white parts with at least 2.80 V forward drop near 5 mA across the intended temperature range. At 5.25 V, 1% low resistors and a conservative zero low-state voltage, the upper estimate including RC feedback is `3.30/673.2 + 2.45/504.9 + 5.25/217800 = 9.78 mA`. The data sheet specifies output-low voltage at smaller loads. Check actual low levels and current on the assembled board.
- The time constant is `220 kΩ × 2.2 µF = 0.484 s`. With the above thresholds, an assumed high of 5 V and loaded low of 0.30 V, `tH = RC ln[(5 − 1.778)/(5 − 3)] = 0.231 s` and `tL = RC ln[(3 − 0.30)/(1.778 − 0.30)] = 0.292 s`. The predicted rate is **1.91 Hz**. Schmitt thresholds, output loading and ceramic capacitor bias affect the actual rate. The estimate is not a production guarantee.

## Verification record

KiCad 10.0.6 ran locally. The project check and the standalone check both returned **exit code 0**. The standalone test started in a newly created empty temporary directory with only `xmas_pelican_bike_light.kicad_pcb`. There was no adjacent project, library table or rule file. The release script ran the following command there, using the installed KiCad executable.

```sh
kicad-cli pcb drc --refill-zones --save-board --severity-all --all-track-errors --format json --exit-code-violations -o drc.json xmas_pelican_bike_light.kicad_pcb
```

| Test | Recorded result |
|---|---|
| [Standalone report](../build/drc.json) | 2026-12-24 21:57:13 local time, `violations = []`, `unconnected_items = []` |
| [Project report](../build/project-drc.json) | 0 errors, 0 warnings, 0 exclusions, 0 unrouted connections |
| [Input identity and checks](../build/verification.json) | SHA-256 of the PCB copied into the empty directory, command, return code and pad map |
| Ground-backed artwork | All 45 decorative F.Mask openings fit within the filled F.Cu ground plane with a further 0.03 mm expansion |
| CAM working copy | DRC passed after transferring the bare hanging hole to the separate NPTH tool |
| [Binary 3D assembly](../build/xmas_pelican.glb) | 23 named component nodes with matching nonempty STEP-derived meshes and 31 total meshes, including both silkscreens and masks |

The installed STEP models represent the unpowered assembly. All four 0805 LED models use the generic package, so the manifest determines the emission colors. Visual inspection of the [front](../build/top.png), [back](../build/bottom.png) and [oblique view](../build/iso.png) confirmed the ten open windows, scalloped brim, accessible medallion, connector orientation and pin-one marks. KiCad’s renderer rounds its output to a tile grid. The script renders with a transparent border, checks that the entire nontransparent region fits, then trims only that border with macOS sips. All three releases are 2000 × 1600 RGBA.

## Rebuild and first-article checks

From the project directory, use KiCad 10’s bundled Python with the standard KiCad footprint and STEP libraries installed. The tested environment has Shapely 2.0.7 and Pillow 11.3.0 available to that interpreter. Run without Python optimization so that the release assertions execute.

```sh
/Applications/KiCad/KiCad.app/Contents/Frameworks/Python.framework/Versions/Current/bin/python3 -B tools/release.py
```

The script regenerates the layout, runs both DRC checks, verifies the reopened board, exports the CAM set and GLB, and renders all three PNGs. KiCad may issue new object UUIDs and timestamps on each build. Use the regenerated verification file for the current input hash.

The checks above are digital. No physical board has been assembled or measured. For a first article, use a current-limited 5 V supply, try both USB-C orientations, verify that the two CC pins have separate pull-downs, then cover and uncover the sensor. Confirm steady front and rear lighting, correct alternating pairs, no visible emission under illumination, stable behavior near reflective surfaces and acceptable output-low levels on pins 8 and 11. Measure the blink period at pin 8 and check the fit of the chosen optical sleeve and hanging cord.

A clean rebuild starting from only the five scripts in `tools/` finished with exit code 0 and reproduced the component manifest and all board audit results. This macOS build of the headless pcbnew Python module prints a wxApp initialization diagnostic when the board object is created. The two CLI DRC reports contain no warnings.
