![](../../workflows/gds/badge.svg) ![](../../workflows/docs/badge.svg) ![](../../workflows/test/badge.svg) ![](../../workflows/fpga/badge.svg)

# Super-Simple-SPI CPU
Authors: James Ashie Kotey, Bowen Shi, and Mohammad Eissa

This repository contains a tiny **4‑bit microcoded CPU** designed for **TinyTapeout (GF180MCU)** that fetches its program over **SPI** from external memory (e.g. an RP2040 emulating 23LC512‑style RAM). The demo configuration runs a microcoded **4×4‑bit → 8‑bit multiplier**, mapping the TinyTapeout pins as:

- `ui_in[7:4]`  → operand **A** (4‑bit)
- `ui_in[3:0]`  → operand **B** (4‑bit)
- `uo_out[7:0]` → O Register (8-bits)

At a glance, this project showcases:

- A compact **single-cycle datapath** (register file, ALU, shift register, accumulator)
- An instruction stream fetched from **external SPI memory**
- A complete **TinyTapeout‑ready top level** with tests and simulation setup

---

## Layout

The layout submitted to Tiny Tapeout ([`tinytapeout-gf-0p2`](https://github.com/TinyTapeout/tinytapeout-gf-0p2/tree/main/projects/tt_um_spi_cpu_top), built from commit `3aeeb62`), 346.64 × 160.72 µm (1x1 tile) in GF180MCU:

<p align="center"><img src="docs/layout/all_layers.png" width="640" alt="Full layout, all metal layers"></p>

Cells grey, Metal1 light grey, Metal2 orange, Metal3 red, Metal4 purple, vias white.

| Cells | Metal1 | Metal2 |
|---|---|---|
| <img src="docs/layout/layer_cells.png" width="260" alt="Cells"> | <img src="docs/layout/layer_M1.png" width="260" alt="Metal1"> | <img src="docs/layout/layer_M2.png" width="260" alt="Metal2"> |
| **Metal3** | **Metal4** | **Vias** |
| <img src="docs/layout/layer_M3.png" width="260" alt="Metal3"> | <img src="docs/layout/layer_M4.png" width="260" alt="Metal4"> | <img src="docs/layout/vias.png" width="260" alt="Vias"> |

Metal4 is the top metal in this layout. GF180MCU has no Metal0. The vias image shows Via1 to Via3 together, each drawn up
to 0.26 µm wider per side, because a via is too small to see at this scale.

### Power network

VPWR red, VGND blue. The Metal4 straps run vertically and feed the Metal1 rails of the cell rows through via stacks.

<p align="center"><img src="docs/layout/power.png" width="640" alt="Power network"></p>

The images are made with [`docs/layout/render_layout.py`](docs/layout/render_layout.py) (KLayout).

## Quick start - running the Tests

- Clone the repo and install the simulation dependencies (Python, cocotb, Icarus Verilog).
- From the `test/` directory, run:

  ```sh
  cd test
  make -B results.xml
  ```

  This compiles the design, runs cocotb tests (including a full 4×4 multiplier sweep), and produces a `tb.fst` waveform for inspection.

- On real TinyTapeout hardware, connect the SPI pins to an RP2040 or similar microcontroller that emulates a simple 0x03‑READ‑only SPI RAM and loads the microcode.

---

## Full documentation

For full details on:

- Block diagram and module descriptions
- Instruction set and microcode layout
- Testbench structure and cocotb tests
- Expected external hardware setup (RP2040 SPI RAM emulation)
- Licensing (CERN‑OHL‑S‑2.0)

please [Read the documentation for project](docs/info.md)


Acknowledgements
Aeolus CPU Core designed by James Ashie Kotey and K Arjunan

---

Part of **[SHaRC](https://sheffield-chip-design-team.github.io/SHaRC/)**, the University of Sheffield's student-led chip design group.
