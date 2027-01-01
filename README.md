<h1 align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/logo/super-simple-spi-cpu-dark.svg">
    <img src="docs/logo/super-simple-spi-cpu-light.svg" width="448" alt="Aeolus, the Super-Simple-SPI-CPU">
  </picture>
</h1>

[![Tests](../../actions/workflows/test.yaml/badge.svg)](../../actions/workflows/test.yaml) [![Datasheet](../../actions/workflows/docs.yaml/badge.svg)](../../actions/workflows/docs.yaml)

**Aeolus is a complete 4-bit processor in about 1,200 logic cells: 16 instructions, two to a byte, fetched over four wires.** It cannot multiply. So we taught it: a 14-byte program multiplies any two 4-bit numbers with shifts and adds.

Tiny Tapeout lists the chip as Super-Simple-SPI-CPU. Aeolus is the name of the processor core inside it.

<p align="center"><a href="#layout"><img src="docs/layout/all_layers.png" width="520" alt="The chip layout: coloured metal layers over rows of logic cells"></a></p>

**[Tiny Tapeout page](https://tinytapeout.com/chips/ttgf0p2/tt_um_spi_cpu_top)** · **[Datasheet](docs/info.md)** · **[Bring-up plan](docs/bringup.md)** · **[Manufactured version](../../releases/tag/ttgf0p2-tapeout)** · **[SHaRC website](https://sheffield-chip-design-team.github.io/SHaRC/projects.html)**

## At a glance

| | |
|---|---|
| Made on | Tiny Tapeout GF 0p2, project 609, GlobalFoundries 180 nm |
| Status | Manufactured, chips back. Silicon result: [not yet recorded](docs/bringup.md#results) |
| Size | 1x1 tile, 346.64 × 160.72 µm |
| Logic | 1,199 standard cells, 127 of them flip-flops, joined by 32 mm of wire |
| Clock | 30 MHz, with 7.7 ns of each 33 ns cycle to spare at the slowest corner |
| Speed | About 450,000 instructions a second: the serial memory sets the pace |
| Program | Up to 4,096 bytes in an external SPI RAM (23LC512), two instructions in each |
| Checked | Every one of the 256 multiplications is correct in simulation of the manufactured RTL |

## The multiplier, line by line

Each byte holds two instructions, and the **low half runs first**. `SF` is the shift register, and the flag remembers the last bit shifted out to the right.

| Byte | Runs | What happens |
|---|---|---|
| `10` | `LDA` `LDB` | Read A and B from the pins |
| `64` | `LDSB` `RSH` | flag = bit 0 of B |
| `68` | `SNZA` `RSH` | If set, add A; flag = bit 1 of B |
| `53` | `LDSA` `LSH` | SF = A × 2 |
| `49` | `SNZS` `LDSB` | If set, add A × 2; reload B |
| `66` `36` | `RSH` `RSH` `RSH` `LDSA` | flag = bit 2 of B; SF = A |
| `55` | `LSH` `LSH` | SF = A × 4 |
| `49` | `SNZS` `LDSB` | If set, add A × 4; reload B |
| `66` `66` | `RSH` four times | flag = bit 3 of B |
| `53` `55` | `LDSA` `LSH` `LSH` `LSH` | SF = A × 8 |
| `29` | `SNZS` `LDO` | If set, add A × 8; **show the answer** |

It takes 1,950 clocks from reset to answer, 65 µs at 30 MHz.

## Instruction set

| Code | Name | Does | Code | Name | Does |
|---|---|---|---|---|---|
| 0 | `LDA` | A = `ui[7:4]` | 8 | `SNZA` | If the flag is set, ACC += A |
| 1 | `LDB` | B = `ui[3:0]` | 9 | `SNZS` | If the flag is set, ACC += SF |
| 2 | `LDO` | Output = ACC | A | `ADD` | ACC = A + B |
| 3 | `LDSA` | SF = A | B | `SUB` | ACC = A - B |
| 4 | `LDSB` | SF = B | C | `AND` | ACC = A and B |
| 5 | `LSH` | SF = SF × 2 | D | `OR` | ACC = A or B |
| 6 | `RSH` | SF = SF ÷ 2, flag = bit lost | E | `XOR` | ACC = A xor B |
| 7 | `CLR` | ACC = 0 | F | `INV` | ACC = not A |

There are no jumps. The program runs to the end of the 4 KB and starts again, so the answer keeps up with the input pins.

## How it works

```mermaid
flowchart LR
  RAM[(SPI RAM)] <--> F[Fetch<br>12-bit program counter] -- two opcodes --> DEC[Decoder]
  DEC -. controls .-> ALU
  IN[ui: A and B] --> REG[Registers A, B] --> ALU[ALU]
  REG --> SF[Shift register<br>and flag] --> ALU
  ALU <--> ACC[Accumulator] --> O[Output: uo]
```

The datapath is the Aeolus core. Around it, `spi_wrap.v` keeps the program counter, fetches a byte, and runs its two halves one after the other. A fetch takes about 133 clocks and an instruction takes one, so nearly all the time goes on reading memory.

## Pins

| Pin | Direction | Function |
|---|---|---|
| `ui[7:4]` | in | A |
| `ui[3:0]` | in | B |
| `uo[7:0]` | out | Output register |
| `uio[0]` | out | SPI chip select |
| `uio[1]` | out | SPI data to the memory |
| `uio[2]` | in | SPI data from the memory |
| `uio[3]` | out | SPI clock, half the chip clock |
| `uio[7]` | out | High for a clock when an instruction runs |

## Known limits

Found while writing the bring-up plan, by simulating the manufactured RTL.

- **The QSPI Pmod will not work.** Its flash and RAM expect 24-bit addresses, and this CPU sends 16. Use a 23LC512, or a microcontroller that behaves like one: the [bring-up plan](docs/bringup.md) has one in 25 lines of Python.
- **Put `SNZA` and `SNZS` in the low half of a byte.** In the high half they add again on every clock until the next byte arrives.
- **`RSH` keeps only the low 4 bits.** 36 shifted right gives 2, not 18.
- **Fill unused memory with `77`** (`CLR CLR`), because the program counter runs through all of it.

`main` has moved on slightly since tapeout: `config.json`, `cpu.v`, `spi_read_byte.v` and `spi_wrap.v` differ from the manufactured version. Use the [`ttgf0p2-tapeout`](../../releases/tag/ttgf0p2-tapeout) tag to match the silicon.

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

The images are made with [`docs/layout/render_layout.py`](docs/layout/render_layout.py) (KLayout), with the project's logo added in the corner afterwards.

## Run the tests

You need Python 3 and Icarus Verilog 12 or earlier; version 13 rejects a parameter used above its declaration, which this RTL does.

```sh
pip install -r test/requirements.txt
cd test
make -B
```

The tests run ten random multiplications, watch the SPI bus, reset the CPU in the middle of a program and check the pin directions.

## Credits

James Ashie Kotey, Bowen Shi and Mohammad Eissa, SHaRC. The Aeolus CPU core is by James Ashie Kotey and K Arjunan.

## Use it

Licensed under [Apache-2.0](LICENSE): free to use, change and build on, commercially too. Keep the licence and copyright notices, **credit SHaRC, and tell us what you made** on [LinkedIn](https://www.linkedin.com/company/sharc-sheffield/) or [Instagram](https://www.instagram.com/sharc_sheffield/). We would love to see it.

---

Part of **[SHaRC](https://sheffield-chip-design-team.github.io/SHaRC/)** (Sheffield Hardware and Reconfigurable Computing), the University of Sheffield's student-led chip design group. Made with [Tiny Tapeout](https://tinytapeout.com). · [Website](https://sheffield-chip-design-team.github.io/SHaRC/) · [LinkedIn](https://www.linkedin.com/company/sharc-sheffield/) · [Instagram](https://www.instagram.com/sharc_sheffield/)
