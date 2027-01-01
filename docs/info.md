## How it works

Aeolus is a 4-bit processor that reads its program over SPI from an external RAM. Each byte holds two 4-bit instructions, and the low half runs first. There are no jumps: a 12-bit program counter runs through 4,096 bytes and starts again.

The parts are registers A and B (4 bits, loaded from the input pins), an 8-bit accumulator (ACC), an 8-bit shift register (SF) with a flag that remembers the last bit shifted out to the right, an ALU, and the output register on `uo`.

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

The processor has no multiply instruction. This 14-byte program multiplies A by B with shifts and conditional adds:

```text
10 64 68 53 49 66 36 55 49 66 66 53 55 29
```

A fetch takes about 133 clocks, so the CPU runs about 450,000 instructions a second at 30 MHz, and the multiplier takes 1,950 clocks (65 µs).

**Writing your own program:**

- Fill the rest of the 4,096 bytes with `77` (`CLR CLR`).
- Put `SNZA` and `SNZS` in the low half of a byte. In the high half they add again on every clock until the next byte arrives.
- `RSH` keeps only the low 4 bits, so shift right before you shift left.

## How to test

1. While the design is not selected, write the program above to the RAM from address 0, and fill the rest with `77`.
2. Set A on `ui[7:4]` and B on `ui[3:0]`. Select the design, set the clock to 1 MHz, and reset it.
3. `uo` shows A × B: for A = 7 and B = 9, expect 63. Change the inputs and the answer follows on the next pass.
4. Raise the clock. The design is made for 30 MHz, but the memory may set a lower limit.

`uio[7]` is high for a clock each time an instruction runs.

The demo board's microcontroller can also play the part of the RAM, so the chip can be tested with nothing attached. The Python for that is in the bring-up plan in the [project repository](https://github.com/Sheffield-Chip-Design-Team/super-simple-spi-cpu/blob/main/docs/bringup.md).

## External hardware

A 23LC512 SPI RAM (3.3 V) or a compatible part with 16-bit addresses: chip select to `uio[0]`, data in to `uio[1]`, data out to `uio[2]`, clock to `uio[3]`. A 10 kΩ resistor from chip select to 3.3 V keeps the RAM quiet while the design is not selected.

The QSPI Pmod does not work with this design: its memories need 24-bit addresses.
