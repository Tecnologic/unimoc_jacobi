# Jacobi design notes

Design background for the Jacobi drive hardware: why the parts were chosen,
losses, cooling, the KiCad project, the PCB layout and the production data.
The short overview and the ratings are in the [README](../README.md).

The numbers come from the datasheets and rough loss and thermal estimates, not
from measurements on a test bench.

## Bridge voltage: why 36 V

The bridge uses **NCEP6080AG** (NCE, LCSC `C182469`, DFN5×6-8L), two in
parallel per switch, 12 per board. They are in stock and cost much less than
an 80 V part. From the LCSC product page (the datasheet PDF was not
reachable): 60 V, 80 A, R_DS(on) < 4.0 mΩ at 10 V (3.5 mΩ typ),
< 5.0 mΩ at 4.5 V, Qg 67 nC, Coss 680 pF, 85 W, Tj up to 150 °C.

| Battery | Max voltage | Margin to 60 V |
|---|---|---|
| 3 × 12 V lead-acid | ~44 V (charging) | 16 V: **fine** |
| 10S Li-ion | 42 V | 18 V: **fine** |
| 13S Li-ion | 54.6 V | 5 V: switching overshoot alone can use that, **no** |
| 14S Li-ion / 4 × 12 V | 58.8 V / ~58 V | **no** |

For 48 V the bridge needs 80 V FETs in the same footprint, e.g. the Infineon
**BSC040N08NS5** (80 V, 4.0 mΩ max, 121 A, marking `040N08NS`). Its R_DS(on)
is the same as the NCE part; its lower gate charge (43 nC) only shortens the
switching edges a little. The rest of the board already handles 48 V: the
LM5008 supply runs from the battery up to 95 V, and the voltage dividers reach
73.8 V full scale.

## Bridge losses

Two FETs in parallel per switch, sine current, 36 V, 20 kHz PWM, about 45 ns
switching edges (LM5109B at about 1 A into 2 × 67 nC, 1R1 gate resistors).
R_DS(on) is 4.0 mΩ max × 1.6 for Tj = 125 °C ≈ 6.4 mΩ. The factor 1.6 is
taken from the BSC040N08NS5 curve because the NCE datasheet was not
available; check it once the datasheet is in `datasheets/`.

| Phase current (peak) | Loss per FET | Loss per phase | Whole bridge |
|---|---|---|---|
| 50 A | ~1.3 W | ~5 W | ~16 W |
| 80 A | ~3 W | ~12 W | ~36 W |
| 100 A | ~4.5 W | ~18 W | ~54 W |

Conduction per FET is I_rms² × R_DS(on) / 8 (the phase current splits over two
FETs, and high and low side each conduct about half the time). Switching per
phase is ½ × V × I_avg × (t_on + t_off) × f_PWM with I_avg = 2/π × I_peak.

Using one FET per switch instead of two would save 6 FETs and about 180 mm²,
but it doubles the conduction loss at the same current (about 16 W per FET at
100 A peak). In the closed housing that comes straight off the continuous
current, so the board keeps two per switch.

## Cooling

The power board sits on an aluminium block the size of the board, which is
mounted to the floor of the G113T housing (115 × 90 mm), with thermal paste to
the block and a thermal pad to the housing.

| Step (per FET unless noted) | Rth | Note |
|---|---|---|
| Junction → case | ~1 K/W | datasheet class value |
| **Thermal vias** | **~3.3 K/W** | 38 × 0.4 mm, 25 µm plating: the largest step from FET to block |
| Solder mask + paste | ~1 K/W | 20 µm mask, 50 µm paste over about 100 mm² |
| Junction → block | **~5.5 K/W** | about 17 K at 80 A peak, about 25 K at 100 A peak |
| Block → housing (pad, whole board) | 0.05–0.1 K/W | 3–5 K at 54 W |
| **Housing → air (whole board)** | **~2–3 K/W** | 0.043 m² of housing in still air: **sets the continuous current** |

At 80 A peak the bridge loses about 36 W. In still air the housing would end up
far above any sensible temperature; it works because the peaks are short. The
block and housing hold about 600 J/K (10 mm block assumed), a time constant of
about 25 minutes, so 54 W (100 A peak) heats them by about 5 K per minute.

Continuous current for a block at ≤ 80 °C at 40 °C ambient (40 K):

| Housing to air | Allowed loss | Continuous phase current |
|---|---|---|
| Still air, ~2.5 K/W | ~16 W | ~50 A peak |
| Bolted to the frame or in airflow, ~0.5 K/W | ~80 W | ~120 A peak, so the 100 A motor limit comes first |

Improvements, biggest first:

1. **Housing to air.** Bolt the housing to the vehicle frame or a metal plate
   with paste, or add fins or airflow. This is worth more than all other steps
   together.
2. **Thermal vias.** Filled and capped vias (VIPPO) under the drain pad, as many
   as fit: about half the 3.3 K/W. The board stays 1 oz copper; the currents are
   carried by pours on all four layers, not by thicker copper.
3. **Block to housing.** Thin paste on flat surfaces instead of the thermal pad,
   screws near the FET rows.
4. **Copper spreading.** Large drain pours under each FET on the bottom and
   inner layers.

**Keep the isolation.** The bottom copper under the high-side FETs is at
+BATT, under the low-side FETs it is the phase node, and the block conducts.
The bottom solder mask is open under the twelve FETs, so a defined insulator
has to sit in between (25 µm polyimide film or a 0.15–0.2 mm ceramic-filled
pad); thermally that is about the same as mask and paste, but the isolation is
reliable. Avoid metal-filled pastes there.

## DC link capacitors and motor inductance

Each phase has four **ceramics** (C`x`04, C`x`10–C`x`12, 10 µF 100 V X7R 2220,
twelve in total) that carry the PWM ripple, and one Nichicon **GYA1J560MCQ1GS**
(C`x`07, 56 µF, 63 V, 1.4 A rms,
[datasheet](../datasheets/GYA1J560MCQ1GS.pdf)) as bulk capacitor. R`x`15
(**1 Ω, 2 W, 2512**) in series with it damps the resonance of the ceramics with the
battery cable and keeps the ripple current out of the electrolytic. Without it the
three electrolytics would take 4.7 A each at 40 A and 40 kHz (0.9 A with it), and
connecting a 42 V battery would ring to about 60 to 70 V at the 60 V FETs with 1 to
4 µH of cable (about 55 V with it; simulated with a constant 5 µF per ceramic). All parts are
lower than or as high as before, so they still fit under the logic board.

Peak phase current at which a limit is reached, calculated for SVPWM, 42 V, the worst
modulation, 0.3–4 µH battery cable and 4–6 µF left per ceramic at 42 V (estimate):

| PWM | Rating of the electrolytic | 3 V peak to peak on +BATT |
|---|---|---|
| 16 kHz | 16 A | 14 A |
| 20 kHz | 20 A | 17 A |
| **32 kHz** | 41 A | 33 A |
| **40 kHz** | 60 A | 47 A |
| 48 kHz | 79 A | 61 A |

**The firmware must not go below 32 kHz; 40 kHz is the recommended default.** Above
about 48 kHz the switching losses limit the current instead. Below 32 kHz the ripple
comes close to the resonance with the battery cable. `dtc_f_pwm` has to follow the
real PWM frequency. To be measured on the first sample: ripple on +BATT, battery
ripple current, temperature of R`x`15.

The motor inductance hardly changes the capacitor current. It sets the phase
ripple: at most about 350 A / L[µH] peak to peak (42 V, 20 kHz, L per phase),
so 35 A at 10 µH, 17 A at 20 µH, 12 A at 30 µH. Use **20 µH per phase or more**;
10 µH is the lower limit (109 A peak at 100 A, against the 120 A trip, and
little margin for the current control).

## Current sensing

One 0.5 mΩ 3920 shunt per phase (Yezhan DSLR-M-5-0.5F, LCSC `C41382689`,
Kelvin sense pads) in the phase output, with an INA240A1 (gain 20):

| | |
|---|---|
| Range | 1.6 V / (20 × 0.5 mΩ) = **±160 A**, 10 mV/A |
| Overcurrent trip | 120–130 A, above the 100 A motor saturation |
| Offset | 25 µV max at the input = 0.05 A; calibrated at start, drift 0.25 µV/K |
| Resolution | about 0.08 A at 12 effective bits |
| Shunt loss | 1.6 W at 80 A peak, 2.5 W at 100 A peak (9 W part) |

Other combinations that were considered:

| Shunt + INA240 | Range | Why not |
|---|---|---|
| 0.4 mΩ + A1 | ±200 A | only needed for currents above 130 A, which the motors cannot use |
| 0.2 mΩ + A2 | ±160 A | same scaling, but 2.5× the offset in amps, and the A2 costs 1.60 € vs 0.25 € for a shunt |
| 0.2 mΩ + A1 | ±400 A | coarse at light load (about 0.2 A noise) |

## Schematic

- **MCU: STM32H743VIT6** (LQFP100, 2 MB flash, LCSC `C114409`) on the
  `controller` sheet, connected by net labels. Pin plan and open points:
  [h743_logic_board.md](h743_logic_board.md).
- **Analog front end** (`analog` sheet), simple RC filters at the MCU:
  - Ia/Ib/Ic: 220R / 2n2 RC from the INA240 outputs (R717–R719, C713–C715)
  - Va/Vb/Vc: 220R / 2n2 RC (R720–R722, C716–C718)
  - Vdc: 4k7 / 10n RC (R705/C704)
  - +12P (gate driver supply): 4k7 / 10n RC (R723/C719)
  - bridge NTC: pull-up R703 with C701, then a 4k7 / 10n RC (R704/C703)

  The filter values are a first guess.
- **Voltage sensing on the power board.** The dividers for the phase voltages
  and Vdc (47k / 2k2 0.1 %, with 1 nF; R101–R108, C101–C104) sit on the power
  board and go to the logic board over a third 2×5 connector, J110 → J111
  (VSENSE).
- **Gate driver supply sense.** A 10k / 2k2 divider (R109/R110, C105) on +12P
  at the drivers goes over pin 3 of the PWM connector (J103 → J101) to PC5. No
  12 V is routed to the analog part.
- **Power board present.** J110 pin 9 is GND on the power board; on the logic
  board it is pulled up (R612, 10k) to PE4 (`PWR_DET`, low = present).
- **Bridge NTC** TH101 has its low side on the power board GND; only the high
  side goes through J104 pin 8. J104 pin 10 is GND.
- **USB-C**: HRO TYPE-C-31-M-12 (LCSC `C165948`, 16 pins, USB 2.0), 5k1 on
  CC1/CC2 (R613/R614) as a device. SBU not connected.
- **PWM_EN through an optocoupler.** The enable input is a TLP291 (U1102) on
  the `interfaces` sheet that pulls PE15 high. J501 (`Enable`, 4-pin JST PH)
  carries, from pin 1: `+BATT_LOGIC` (battery +), the LM5008 supply (VIN),
  `PWM_EN_IN` (opto LED +, **12–40 V**) and `PWM_EN_RTN` (opto LED return,
  battery −). The LED path is 10k (R1115) with 10n (C1108) across the LED and a
  1N4148W (D1105) against reverse polarity. The output has a 510R collector
  resistor, a 10k pulldown (R1116) and 10n (C1109). `PWM_EN_RTN` is not
  connected to `GNDD`, so the enable line is isolated and its current stays in
  its own wire pair, which keeps noise out on a cart with four drives. Keep the
  LED side clear of copper from the output side under U1102 (5 mm creepage).
  On the bench bridge pins 1–2, put battery + on pin 3 and battery − on pin 4.
  On the cart switch pin 2 (logic) and pin 3 (phases).
- **`+BATT_LOGIC`** is the logic board supply net (J101 pin 1, J501 pin 1). It
  stays a separate net from `+BATT` on the power board.
- **No aux bridge.** The EESM excitation and brake chopper are out of scope for
  this board; a separate module will do that.

## KiCad project

The logic board and the power board are combined in a single **KiCad 10** project:
[`jacobi.kicad_pro`](../jacobi.kicad_pro). The rules for schematic and PCB
changes are in [`AGENTS.md`](../AGENTS.md).

| File | Content |
|---|---|
| [`jacobi.kicad_sch`](../jacobi.kicad_sch) | Root sheet with the two board sheets |
| [`logic.kicad_sch`](../logic.kicad_sch) | Logic board: sub-sheets [`power_supply`](../power_supply.kicad_sch) and [`controller`](../controller.kicad_sch); `controller` has the sub-sheets [`interfaces`](../interfaces.kicad_sch) and [`analog`](../analog.kicad_sch) |
| [`power.kicad_sch`](../power.kicad_sch) | Power board: sub-sheet [`phase`](../phase.kicad_sch), used three times for phase A/B/C |
| [`jacobi.kicad_pcb`](../jacobi.kicad_pcb) | Both boards side by side: logic board on the left, power board on the right |
| [`footprints/jacobi.pretty`](../footprints/jacobi.pretty) | Project footprint library: enclosure RND 455-00370, the Kelvin footprint of the phase shunt `R_Shunt_Yezhan_DSLR-5_3920_Kelvin`, and `LFPAK56_ThermalVias-1` and `C_2220_5650Metric`, which KiCad 10 no longer ships |

Since both boards are in one PCB file, the net names are kept apart by the
schematic hierarchy (`/logic/...`, `/power/...`). The board-to-board connectors
(J101/J102/J111 on the logic board, J103/J104/J110 on the power board) are **not** joined
electrically in the schematic, so each board keeps its own nets.

## PCB manufacturing

The board is made by JLCPCB: 4 layers, **1 oz copper** on all layers (outer and
inner), standard process. The design rules in `jacobi.kicad_pro` follow the
[JLCPCB 4-layer capabilities](https://jlcpcb.com/capabilities/pcb-capabilities):

| Rule | Value |
|---|---|
| Min track width / clearance | 0.1 mm / 0.1 mm (the layout uses 0.2 mm / 0.2 mm or more) |
| Min via (diameter / drill) | 0.45 mm / 0.2 mm, annular ring 0.125 mm (the layout uses 0.6 / 0.3 mm and 0.8 / 0.4 mm) |
| Min copper to board edge | 0.3 mm (board setup: 0.5 mm) |
| Min hole to hole / hole clearance | 0.25 mm |
| Min silk text | 1.0 mm high, 0.15 mm line |

Net classes set the routing defaults (the high-current nets use pours, the track
width is only for stubs and pad entries):

| Class | Track / clearance / via | Nets |
|---|---|---|
| Power | 1.0 / 0.25 / 0.8 ⌀ 0.4 mm | +BATT, GNDPWR, phase and switch nodes |
| GateDrive | 0.5 / 0.2 / 0.6 ⌀ 0.3 mm | +12P, gate, HO/LO/HS/VSS, bootstrap |
| Dig Supply | 0.4 / 0.2 / 0.6 ⌀ 0.3 mm | +12V, +3V3, +1V2, +BATT_LOGIC, GNDD, buck nodes |
| Analog Supply | 0.4 / 0.2 / 0.6 ⌀ 0.3 mm | +3.3VA, +3.3VADC, GNDA, GND |
| Analog | 0.2 / 0.2 / 0.45 ⌀ 0.2 mm | current and voltage sense, temperature, ADC inputs |
| USB | 0.2 / 0.2 mm, pair gap 0.15 mm | USB_DP, USB_DM (impedance not yet checked) |
| Default | 0.15 / 0.15 / 0.45 ⌀ 0.2 mm | everything else |

## PCB layout (rev 0.3)

Both boards are placed and routed (STM32H743 logic board, three-phase power
board). DRC with schematic parity has no errors and no open connections.
Pictures: [logic board](logic_board.png), [its four layers](logic_board_layers.png),
[power board](power_board.png), [its four layers](power_board_layers.png).

**Mechanics.** The logic board sits on top of the power board (104.05 mm apart
in x in the PCB file). The three M3 standoffs go through H104/H105/H107 (power)
and H102/H101/H103 (logic); H106 and the four housing pads of N101 screw the
power board to the cooling block. The three 2×5 pairs J101/J103, J102/J104 and
J111/J110 lie exactly on top of each other (J101 at (187.37, 102.02)). All
parts of the logic board are on the top side; only the three board-to-board
headers are on the bottom.

**Power board, layers.**

| Layer | Use |
|---|---|
| Top | parts; per phase from top to bottom: GNDPWR source strip, switch node pour, +BATT drain strip; phase output pour from the shunt to the terminal; analog ground around the INA240s and dividers |
| Inner 1 | GNDPWR plane (analog `GND` plane right of x = 345 mm); the low-side gate pairs LO/VSS run in it |
| Inner 2 | +BATT plane with one switch node island per phase and the phase output pours; the high-side gate pairs HO/HS run in the switch node islands |
| Bottom | no parts: switch node islands under the low-side FETs, +BATT under the high-side FETs, phase output pours, GNDPWR elsewhere |

- Commutation loop per phase: C`x`04 (2220) in the centre column between the
  FET columns, +BATT pad on the drain strip, GNDPWR pad on a tongue of the
  source strip, the GNDPWR plane 0.2 mm below.
- Via fields (0.8 / 0.4 mm): about 15 per low-side FET source, 21 from each
  switch node to the shunt, 12 to 14 from the shunt to the phase terminal, 4 to 8
  per electrolytic capacitor pad. Pours of the power nets are 0.5 mm apart.
- Gate drive: 0.5 mm tracks with 45° corners, each gate resistor next to its
  gate pin, the gate/source pair of a FET on the same layer. The Kelvin net ties of the
  high-side sources (R`x`04, R`x`10) sit on the source pins; those of the
  low side (R`x`06, R`x`08) sit at the end of the source strip and at the
  commutation capacitor, because the gate track blocks the way to the pins.
- The second low-side FET of each phase has its gate parts in the centre
  column below the mounting holes H105/H106, which block the direct way.
- INA240: above its shunt, inputs facing it, the sense pair runs under the
  shunt and the amplifier. I_A, I_C and VSENSE_A pass
  beside the phase output pours (Inner 2, bottom), so the analog ground plane
  on Inner 1 has no tracks.
- The PWM inputs and the +12P trunk on the left are routed by hand; the scripts
  take them from `scripts/layout/owner_tracks.json`. The +12P trunk is 1 mm
  wide where the clearance allows it, like +12V on the logic board.
- The bottom solder mask is open under the twelve FETs (bare, tinned drain
  copper towards the cooling block). An insulating pad has to sit in between.

**Logic board, layers.** Top: parts and most signals. Inner 1: GNDD plane,
GNDA island under the analog front end, the LDO and the analog connectors
(joined only through FB502). Inner 2: +3V3 plane, +3.3VADC island. Bottom:
signals, the board-to-board headers, MCU decoupling. Ground pours on top and
bottom, tied to the planes by stitching vias so that no piece is left as an
island. Under the input side of the optocoupler U1102 (J501 pins 3/4, R1115,
C1108, D1105) all four layers are free of pours (rule area `PWM_EN isolation`).

- The function groups sit together: 12 V buck (LM5008) top left behind J501,
  3.3 V buck right of the mounting hole, the +3.3VADC regulator below it next
  to J601, CAN between J1103 and J1104, the PWM series resistors R606–R611
  on the top side next to J101.
- Both buck converters are routed with pours. Input capacitor, IC and diode
  form the hot loop: at the LM5008, C501 and D501 sit directly below the IC
  (VIN pad under pin 8, cathode under pin 1, both grounds next to each other,
  about 6 × 5 mm); at the LMR12010, C504 is left of the IC and D505 below it.
  Switch node, +12V and +3V3 are pours up to the inductors and output
  capacitors.
- +12V runs as a 1 mm trunk from the buck to J101 (the gate driver supply of
  the power board); the short branches to small pads are 0.5 mm.
- Each MCU supply pin pair has its 100 nF capacitor on the top side right at
  the pins.
- Edge connectors: left J501 (enable / battery), J1103 (CAN in), J1104 (CAN
  out), J602 (USB-C); right J601 (accelerator / brake, next to the +3.3VADC
  LDO), J701 (motor temperature), J1101 (Hall).
- Each analog input has its RC at the MCU pin: pins 32 to 36 above the MCU,
  pins 15 to 25 right of it. The 20 MHz oscillator sits below that, on GNDD.
- The status LEDs (RUN, ERROR, FW, PWM) sit at the bottom edge next to the
  board marking, 6 mm apart, each with its name below it.

**How it is made.** The layout is generated: `scripts/layout/build.py` places
the parts, draws the pours, via fields and the gate drive, and routes the
small signals with the grid router in `scripts/layout/router.py` (0.1 mm
grid, 45° tracks). `power.py` and `logic.py` hold the positions. To change the
layout, change the script and run it again (KiCad 10 Python with numpy, scipy
and Pillow; the paths at the top of `build.py` point to a working copy), or
edit the PCB in KiCad and accept that the script no longer reproduces it.

**Silkscreen.** Designators only (1.0 mm); values and order numbers are on
the fabrication layer. A designator stands right next to its part only where
it cannot be read as belonging to a neighbour (in line with the part, nothing
closer). Dense groups get a framed block of their designators beside them, in
the same arrangement as the parts: the RC rows right of the MCU, the RC
columns above it, the 12 V regulator, the Hall filters and two of the voltage
dividers. On the power board every FET is labelled the same way: its two gate
resistors in line with their rows, the FET name upright on the outer side of
its column. Net ties carry no designator. Each connector carries its
designator and function (`J501 ENABLE`, `J1103 CAN IN`, ...). Both boards are
marked `UNIMOC JACOBI` / `rev 0.4` in two lines. Pictures:
[logic](logic_silkscreen.png), [power](power_silkscreen.png).

The bottom side of the logic board names every pin of the external connectors
at the pin itself (BATT+, VIN LOGIC, PWM EN±, CAN GND/L/H, DCC/ACC, NTC,
HALL A–C, +5V, SWD), so the harness can be soldered and checked from below
([picture](logic_board_bottom.png)). The board-to-board headers are not
labelled there. The schematic order number `Part#` is copied into each
footprint (hidden) for the BOM.

**Before ordering, check on the bench or in KiCad:**

- The bottom of the power board carries bare drain copper under the FETs
  (+BATT and the switch nodes), gate signals in vias (tented) and the THT pins
  of the terminals J105–J109 stick out. The cooling block needs the insulating
  pad and clearance for those pins.
- The height under the logic board (pin header and socket give about 11 mm)
  against the electrolytic capacitors (10.5 mm) and the terminal screws.
- The 3D fit in the housing and the direction of the edge connectors.
- The `Part#` order numbers of Q`x`01–Q`x`04 and R`x`03–R`x`10
  on the power board are still empty.

## Changes in rev 0.4

- **Terminals J105–J109 (XFCN TT34086077-0910):** the rev 0.3 footprint had two
  pins 5 mm apart on the centre line. The part is a U-shaped strip with **four**
  pins, 5 mm apart along the strip and 7.4 mm across it (8.6 mm outside minus
  the 1.2 mm strip, front view of `datasheets/screw_terminal_m3.pdf`). The
  footprint now has four pads Ø 2.6 mm, drill 1.9 mm, at (±2.5, ±3.7) mm. Rev 0.3
  boards: cut the legs of one flank and solder the terminal with two legs.
- **Terminals turned by 90° and moved outwards.** The pins stand out 1.5 mm below
  the board, and the aluminium block (67 × 79.5 mm, right edge 32 mm from H106,
  so x = 292.55 to 359.55) lies against it; the inner pins would have shorted
  +BATT, GNDPWR and the phases to the block. Now pin to block is at least 1.05 mm
  (J105, J109) and 1.45 mm (J106–J108), solder pad to block 0.35 mm and 0.75 mm.
  The insulating pad has to reach past the block edge on the battery side.
  The courtyard of the footprint is the body plus 0.25 mm, because J107 sits
  between J104 and J110.
- The tracks and pours around the terminals (+12P, PWM_AH, PWM_AL, PWM_CH, PWM_CL,
  I_C, VSENSE_A) follow; [`fix_terminals.py`](../scripts/layout/fix_terminals.py)
  did this on the routed board, because `build.py` would drop the wiring fixed by hand.
- **Signal tracks moved out of the large pours** (same script). J105: PWM_AL,
  PWM_AH and +12P (0.8 mm there) pass between the pins on Inner 1, so the bottom
  +BATT pour reaches all four pins. J109: +12P runs on the top (0.6 to 0.8 mm), the
  bottom GNDPWR pour is whole. Analog part: no track on Inner 1 any more; I_A and
  I_C run on Inner 2 and VSENSE_A on the bottom, beside the phase pours
  and not across them. The gate pairs LO/VSS (Inner 1) and HO/HS (Inner 2) stay:
  they need the short, tightly coupled loop, and the switch node pour on the bottom
  is whole.
- **Switch nodes** ([`fix_switch_nodes.py`](../scripts/layout/fix_switch_nodes.py),
  run once after `fix_terminals.py`): the gate parts R`x`09 and R`x`13 stand upright,
  so the switch node pour on the top runs through between the two FET pairs
  (narrowest point 1.1 mm; most of the current uses the bottom and Inner 2). The
  LO/VSS pair on Inner 1 moved up by 1.26 mm, which makes room for more vias at the
  high-side source pins (Q`x`01: 10 instead of 2, Q`x`03: 12 instead of 2). Calculated DC
  resistance to the shunt (1 oz, 80 °C), phase A: Q201 1.26 → 1.04 mΩ, Q203
  0.66 → 0.57 mΩ.
- **+3.3VA** to U202 runs on the top; on the bottom only bridges of 1.6 to 8.7 mm
  below the sense lines of the shunts and below I_B are left.
- **Battery to phase path** ([`fix_power_path.py`](../scripts/layout/fix_power_path.py),
  run once after `fix_switch_nodes.py`): +BATT has a second bus on the bottom, left
  of the FETs, in parallel to the plane on Inner 2. Calculated from J105 over
  high-side FET (without R_DS(on)) and shunt (without 0.5 mΩ) to the terminal,
  1 oz, 80 °C: phase A 1.48 → 1.39 mΩ, B 2.43 → 1.76 mΩ, C 4.05 → 2.50 mΩ. The
  insulating pad on the block now also covers this +BATT area.
- **Shunts in line with the terminals:** J106 and J108 moved to their shunts, R301
  (with U302 and C305) moved up 3.35 mm to J107. Offset 0.3 / 0 / 0 mm.
- **DC link** ([`fix_dc_link.py`](../scripts/layout/fix_dc_link.py), run once after
  `fix_power_path.py`): C209/C309/C409 are replaced by nine 2220 ceramics, and the
  other three electrolytics are damped by 1 Ω each, see
  [DC link capacitors](#dc-link-capacitors-and-motor-inductance). Same pattern in every
  phase, repeated at 26.4 mm: electrolytic, resistor centred below it, C`x`10 and
  C`x`11 side by side below that, vias in rows. The third ceramic C`x`12 stands between
  the FETs right below C`x`04, turned round so that both +BATT pads meet at the high-side
  drains. Battery to phase now 1.43 / 1.79 / 2.52 mΩ (A / B / C). Commutation loop
  (filament model with FET leads and capacitor body) 3.98 → 3.73 nH in phase B and
  3.89 → 3.61 nH in phase C; phase A is not calculated.
- **H106** stays where it is but has the smaller land of H104/H107 (M3 screw with an
  ISO 14580 head, **no large washer**). C304 and C312 sit 0.3 mm higher than in the
  other phases to clear it.
- **The FETs stay where they are**, see
  [Power stage variants](#power-stage-variants-evaluated) for the alternatives.
- **Licence marking** ([`fix_licence.py`](../scripts/layout/fix_licence.py), run once
  after `fix_dc_link.py`): open source hardware gear, `CERN-OHL-P-2.0` and the
  repository address on both boards, on top. Only the address of the power board is on
  the bottom, left of the aluminium block, because the top has no room for it.
- **USB socket J602** ([`fix_usb.py`](../scripts/layout/fix_usb.py), run once after
  `fix_licence.py`) moved 1.06 mm outwards. It now stands 0.49 mm over the board edge as
  the [drawing](../datasheets/ubs-c-connector.pdf) asks for (pegs 5.79 mm from the edge);
  before it ended 0.57 mm inside the board, where a thick plug can hit the board. Its
  silkscreen is cut at the edge, so DRC reports the footprint as different from the library.
- **Still to do before ordering:** check the remaining footprints (AGENTS.md) and
  write the production data again with `scripts/layout/export.py`.
  `production/jlcpcb/` is still rev 0.3.

## Power stage variants evaluated

Compared in December 2026, in case the measurements on rev 0.3 call for another
layout. **Built: variant 1.** The numbers come from simplified half bridges (plain
rectangular pours, 1 oz, 20 °C, one phase of 26.4 mm, without gate wiring and terminals), so
they only serve to compare the variants with each other. The real board is higher: 3.6 to 3.7 nH
for variant 1. "HS path" is +BATT to high-side FET to shunt, "LS path" is shunt to
low-side FET to GNDPWR, both without the FETs. The loop is for both FET pairs switching
together, in brackets each pair alone (left / right).

| | Variant | Ceramics at the FETs | Loop | HS path | LS path |
|---|---|---|---|---|---|
| **1** | FETs as they are, two ceramics upright in the centre column | 2 | 1.92 nH (2.8 / 3.0) | 0.68 mΩ | 0.56 mΩ |
| 2 | FET columns closed up (11.6 mm pitch), ceramics left of them beside the electrolytics | 2 | 2.07 nH (2.1 / 3.0) | not calculated | not calculated |
| 3 | FETs turned, high side left, low side right, phase as a vertical strip between them | 1 | 2.80 nH (3.3 / 4.1) | 0.44 mΩ | 1.65 mΩ |
| 4 | FETs as they are, three ceramics lying across the centre column | 3 | 2.11 nH (3.0 / 3.6) | 0.74 mΩ | 0.58 mΩ |
| 5a | High side left, low side right, drain and source facing three lying ceramics; phase on Inner 1, GNDPWR on Inner 2 | 3 | **1.57 nH** (2.1 / 2.2) | 1.62 mΩ | 1.30 mΩ |
| 5b | as 5a, phase on the bottom only, GNDPWR on Inner 1 | 3 | 2.09 nH (2.6 / 2.7) | 1.74 mΩ | 1.23 mΩ |
| 5c | as 5b, phase also on Inner 2 between the FET rows | 3 | 2.81 nH (3.4 / 3.7) | 1.75 mΩ | 1.23 mΩ |

With one ceramic variant 1 has 2.30 nH, the fair comparison for variant 3.

- **Variant 2** needs H105 and H106 out of the centre column: the gap between the columns
  is 8.4 mm and each hole takes 7 mm. The right FET pair is fed from one side only.
- **Variant 3** has the phase strip where the ceramics should be, so only one fits per
  phase. It needs H105 and H106 moved as well.
- **Variant 4** puts three ceramics in one row and fits between the holes as they are, but the
  four gate resistors in the centre column (R`x`07, R`x`09, R`x`13, R`x`14) have to move.
- **Variant 5** fits between the holes too. The thermal vias of the high-side FETs are
  at +BATT and block the phase on every other layer, only strips between the FET rows
  are left. That costs roughly 2 W more per phase at 50 A. The whole power stage has to be
  laid out again.

**New places for the holes**, if a variant needs them (checked for parts on both boards,
not laid out): H105 at about (347, 81), together with H101 on the logic board at about
(243, 81); H106 at about (347, 105). The old holes are 27 and 21 mm away, enough to drill and tap the block
again. The copper there is the analog `GND`, so the holes must be isolated, or the
block would connect `GND` and `GNDPWR`. Both screws would then sit beside the FETs
instead of between them, with less pressure on the left column.

**What to measure on rev 0.3, and what it would mean.** Rev 0.3 still has the old capacitors
and pours, so compare trends, not absolute values.

| Finding | Look at |
|---|---|
| Drain-source overshoot too close to 60 V, and slower gate drive costs too much loss | variant 5a, the only one with a clearly smaller loop |
| Copper between battery, FETs and shunt too hot | stay with variant 1, add copper; variants 3 and 5 have more resistance |
| Left and right FET of a pair differ in temperature or waveform | keep the ceramics between the columns (1 or 5a), not variant 2 or 3 |
| FETs in the middle badly pressed onto the block | keep H105 and H106 between the columns |

## 3D models

Every part has a 3D model, so `kicad-cli pcb export step jacobi.kicad_pcb`
gives a STEP of both boards for mechanical CAD. Library parts use the KiCad
STEP models (`${KICAD10_3DMODEL_DIR}`, no WRL). The terminals J105–J109, the
shunts R`x`01, the FETs Q`x`01–Q`x`04, the USB socket J602, the inductor L502, the
oscillator X601 and the optocoupler U1102 use the models in
`3dmodels/jacobi.3dshapes/` (`${KIPRJMOD}`), drawn from the datasheets with
`python3 scripts/3d/models.py` (cadquery). On Arch the library models are a package of their
own, `kicad-library-3d`. The FETs are drawn as the real
DFN5X6-8L package, not as the LFPAK56 the footprint is named after. Mounting
holes, net ties and the solder jumper have no model.

N101 (the enclosure outline RND 455-00370) carries the enclosure and the
10 mm aluminium block between power board and enclosure floor
(`mechanical/KühlerUNIMOC10mmAlu.dxf`, 67 × 80 mm, three M3 holes on H104,
H105, H107). Stack: enclosure inner floor, block, power board, so the board
bottom is 10 mm above the inner floor. The four enclosure holes of N101 are
outside the block; the bosses there end 7.75 mm below the board. To export
only the boards, switch off the two models of N101 (footprint properties,
3D models, "Show").

## Production data

[`production/jlcpcb/`](../production/jlcpcb) has one folder per board with the
Gerber and drill files as a zip for the JLCPCB upload and the placement file
(`*_cpl.csv`). Order as 4 layers, 1.6 mm, 1 oz outer and inner copper, vias
tented. `python3 scripts/layout/export.py` splits `jacobi.kicad_pcb` into the
two boards and writes these files again.

## Folders

| Folder | Content |
|---|---|
| [`datasheets/`](../datasheets) | Component datasheets |
| [`docs/`](.) | These notes, board pictures, [H743 logic board concept](h743_logic_board.md) |
| [`scripts/layout/`](../scripts/layout) | The scripts that generate the PCB layout and the production data |
| [`3dmodels/jacobi.3dshapes/`](../3dmodels/jacobi.3dshapes) | STEP models drawn from the datasheets for parts without a KiCad library model (M3 terminal, 3920 shunt, NCEP6080AG DFN5x6), written by [`scripts/3d/models.py`](../scripts/3d/models.py) |
| [`mechanical/`](../mechanical) | DXF exports of the power board, the cooler drawing, [`enclosure/`](../mechanical/enclosure) with STEP and DXF views of the RND 455-00370 |
| [`production/`](../production) | Production data for JLCPCB |
