# Christmas light driver

A replacement driver for a two-wire LED string whose two halves are wired back to back
(one half lights with one polarity, the other half with the opposite one). It plugs straight
into a 5 V USB charger, has one button that steps through the light modes, and remembers the
mode when unplugged.

**Status: designed and rule-checked, not built.** The schematic and board pass KiCad's checks
(ERC 0, DRC 0, schematic parity 0), the firmware compiles (2.3 kB of 4 kB) and its patterns match
the simulator step for step. Nothing has been tested on hardware.

![board](docs/board_top.png)

The render has no USB plug because KiCad ships no 3D model for it; it sits on the left end.
Board: 51 x 15 mm, two layers, all parts on top. Schematic: [docs/schematic.pdf](docs/schematic.pdf).

## Folders

| Folder | Contents |
| --- | --- |
| `sim/index.html` | Simulator of all 20 modes. Open it in a browser to pick the ones for the button. |
| `firmware/` | Source for the ATtiny402, `xmas.hex` ready to program, `make test` compares it with the simulator. |
| `hardware/` | KiCad 10 project. `gen/build.sh` regenerates and checks everything from the two generator scripts. |
| `fab/` | `xmas_led_driver_gerbers.zip` for JLCPCB, `tme_quickbuy.txt` for TME, `bom.csv`, `tme_order.csv`. |
| `docs/` | `boardview.html`: what to solder where. Schematic, board renders, copper layout. |

## How it works

- Two AO6608 MOSFET pairs form an H-bridge. Each pair's two gates share one microcontroller pin,
  so a pair can only connect its output to +5 V or to ground, never both: no firmware state can
  short the supply. With both pins equal the LEDs are off, which is also the state during reset
  and programming (R3, R4).
- Every millisecond half A may be lit in the first 0.5 ms and half B in the second. Brightness is
  the pulse length, so both halves appear lit at once, each at most half the time.
- R1 and R2 (1 ohm each, in parallel) set the current. Your measurement of 1 A at 4.5 V per half
  is the design point: from a 5.0 V charger the string should draw about 0.9 A at full brightness.
- The same resistors are a current sensor. Above about 1.5 A (shorted string) the outputs switch
  off and try again every second.
- The chosen mode is written to the chip's EEPROM 3 s after the last button press.

## 1. Choose the modes

Open `sim/index.html`, try the modes, tick the ones you want (any number, the order of the list
is the order on the button) and send me the `xmas-modes: ...` line from the bottom of the page.
To do it yourself: edit `MODES[]` at the top of `firmware/main.c` (names are in `patterns.h`)
and run `make` in `firmware/`. As delivered the button has: steady, slow crossfade, breathe,
waves, slow alternate, twinkle, alternate, chase, flash, combination.

## 2. Order

**Board, JLCPCB:** upload `fab/xmas_led_driver_gerbers.zip`. Two layers, 1.6 mm, any colour,
HASL. For the order number choose "Specify Position": it lands on the back, on the
`JLCJLCJLCJLC` text.

**Parts, TME:** *Your account > Quick Buy*, upload or paste `fab/tme_quickbuy.txt`.
The list is for **two drivers** (`fab/bom.csv` is per board). Stock and prices on 2026-12-06,
PLN net (VAT and shipping extra):

| Part | For | Needed | Ordered | Line |
| --- | --- | --- | --- | --- |
| ATTINY402-SSN | U1 | 2 | 2 | 3.99 |
| AO6608 | Q1, Q2 | 4 | 4 | 4.13 |
| ERJ8BQF1R0V, 1 ohm 0.5 W 1206 | R1, R2 | 4 | 4 | 3.36 |
| EEEFK1C101P, 100 uF 16 V | C1 | 2 | 2 | 3.16 |
| CC0805KKX7R7BB105, 1 uF | C2 | 2 | 3 (1 spare) | 1.10 |
| RC0805FR-07100K | R3, R4 | 4 | 10 (price break) | 0.66 |
| RC0805FR-0710K | R5 | 2 | 3 (1 spare) | 1.03 |
| RC0805FR-0710R | R6 | 2 | 3 (1 spare) | 0.69 |
| PTS645SM43SMTR92, button | SW1 | 2 | 2 | 2.49 |
| USBA-LP/SMD, USB-A plug | J1 | 2 | 2 | 6.42 |
| M20-9990346, 3-pin header | J2 | 2 | 2 | 0.91 |
| **Total** | | | | **27.94** |

The header is only for programming; wires soldered into the three holes do the same job.
An Omron B3S-1000 fits the button's pads too.

**Programmer:** your MPLAB PICkit 4 does the job (step 4), so nothing more to buy.

## 3. Assemble

Open `docs/boardview.html`: it shows every part in its place, in soldering order, with its
direction, and lets you tick off the steps. In short, low parts first, tall parts last:

1. **J1 (USB plug) first, then check polarity.** Plug the board into the charger and measure
   between the two big pads of C1: the pad next to the `+` mark must be +5 V. The plug's pin
   order comes from KiCad's footprint for this part and has not been checked on a real one.
2. Q1, Q2 and U1 (pin 1 at the small triangle), then R1 to R6 and C2.
3. SW1, then C1 (stripe on the can is minus; the `+` mark is on the board), then J2.
4. The string's two wires go into the `LED` holes, either way round. A drop of hot glue takes
   the strain off the joints.

| Ref | Value | Ref | Value |
| --- | --- | --- | --- |
| R1, R2 | 1 ohm (1206) | R5 | 10 k |
| R3, R4 | 100 k | R6 | 10 ohm |
| C1 | 100 uF | C2 | 1 uF |

## 4. Program

The chip is programmed over UPDI, one wire, on header J2. From the square pad: `5V`, GND, `UPDI`.

**With the MPLAB PICkit 4** (pin 1 is at the triangle on its case):

| PICkit 4 | J2 |
| --- | --- |
| pin 2, VTG | `5V` |
| pin 3, GND | GND |
| pin 4, data | `UPDI` |

The three pins are in the same order as J2. Pin 2 only measures the board's voltage, so plug the
board into the charger while programming. Then, with avrdude 7.3 or newer (`brew install avrdude`):

```
avrdude -c pickit4_updi -p t402 -x mode=avr      # once: puts the PICkit 4 into AVR mode
cd firmware
make flash-pickit4
```

`-x mode=pic` puts the PICkit back for PIC work. Microchip's MPLAB X IPE also works, without
avrdude: device ATtiny402, tool PICkit 4, load `firmware/xmas.hex`, Program.

**With a USB-serial adapter instead:** GND to GND, RX to UPDI, TX to UPDI through a 4.7 k
resistor, VCC to `5V` with the board not in the charger; then `make flash PORT=/dev/cu.usbserial-XXXX`
(avrdude 7.1 or newer).

No fuses need changing. The string can stay connected; the outputs are off while programming.
None of this has been run yet: there is no board and avrdude is not installed on this machine.

## 5. Use and tune

Plug into a USB charger rated 1 A or more. Press the button to step through the modes.

- **Dimmer or cooler:** leave R2 off the board (1 ohm instead of 0.5 ohm), or lower `GAMMA_K`
  in `firmware/main.c` (5040 is full, 2520 is half).
- **Outputs cut out and retry every second:** the string draws more than about 1.5 A. Check for
  a short; if the string is simply hungrier than measured, raise the resistance (R1 only).

## Assumptions and limits

- The string has two wires and its halves are anti-parallel, as you described. 1 A at 4.5 V per
  half is taken as full brightness. The 0.9 A figure also assumes a typical LED voltage curve;
  the real current depends on your string and on the charger's voltage (4.75 to 5.25 V).
- Pulses shorter than 25 us (the very dimmest levels) are not checked for over-current.
- The charger's data lines are not used. A dedicated charger supplies its full current anyway;
  a computer port may limit to 0.5 A.
- LED colours are unknown to me, so the simulator has a colour selector; it only changes the picture.
