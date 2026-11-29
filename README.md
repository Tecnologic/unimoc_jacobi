# Jacobi

36 V / 45 A (battery side, 100 A peak phase current) motor controller of the
[unimoc](https://github.com/Tecnologic/unimoc) project, with optimised cooling.
Jacobi is the hardware: an STM32H743 logic board on top of a three-phase power
board, in one KiCad 10 project ([`jacobi.kicad_pro`](jacobi.kicad_pro)). The
firmware lives in the unimoc repository.

| | |
|---|---|
| Board directory (firmware) | `boards/unimoc/jacobi/` |
| Board name | `unimoc_jacobi` |
| Cyphal node name | `org.unimoc.jacobi` |

![Power board](docs/power_board.png)

Design details (part choice, losses, cooling, current sensing, layout,
production data): [docs/design.md](docs/design.md).

## Ratings and limits

Taken from the datasheets and rough loss and thermal estimates, not from bench
measurements.

| | Rating | Limited by |
|---|---|---|
| Battery | **3 × 12 V lead-acid (36 V)**, up to 44 V while charging; Li-ion up to 10S (42 V) | 60 V FETs (NCEP6080AG) |
| Enable input (J501 pin 3 against pin 4) | **12–40 V**, switched battery voltage, optocoupler-isolated | input resistor R1115 |
| Battery current | **~45 A** (1600 W at 36 V) for minutes in still air; continuous only with better cooling | housing to air |
| Phase current, peak | **100 A** for seconds | motor saturation, FET losses |
| Phase current, continuous | **~50 A peak** in still air; bolted to a frame or in airflow, the 100 A motor limit comes first | housing to air (about 2.5 K/W) |
| Overcurrent trip | **120–130 A** | current sensing range ±160 A |
| Not suitable for | 48 V systems (13S/14S Li-ion, 4 × 12 V lead-acid) | 60 V FET rating; 80 V FETs fit the same footprint |

## Motors

| Motor | Saturation (peak phase current) | Fit |
|---|---|---|
| 60 mm stator motors | ~100 A | up to the rating |
| Hoverboard hub motors | ~55 A | about a third of the current range, fine resolution |
| MY1020 1600 W, 36 V (kids' quad) | not published, estimated 80–100 A | runs today at 80 A peak |

The MY1020 has no published saturation data. It can be measured with the
controller: lock the rotor, run a DC current on the d or q axis in steps
(0, 20, 40 … 120 A) and measure L = V / (di/dt) with a small voltage pulse.
Saturation starts where L falls by 20–30 %; above that the motor gives little
extra torque and mostly heat.

## License

The hardware design (schematics, layout, footprints, production data and the
enclosure) is released under the CERN Open Hardware Licence Version 2 -
Permissive (CERN-OHL-P-2.0), see [`LICENSE`](LICENSE). The firmware in the
unimoc repository is Apache-2.0. Datasheets in `datasheets/` belong to their
manufacturers and are not covered.

Use it, copy it, build it into your own product, commercial or not; you owe
nothing back.

## Contributing

Improvements and fixes are very welcome as a pull request, even a rough one.
Read [`AGENTS.md`](AGENTS.md) first: it has the rules for schematic sheets,
refactors and the generated PCB layout.
