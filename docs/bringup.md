# Super-Simple-SPI-CPU bring-up plan

For a board with a TTGF0p2 chip on it. Every step says what to do, what to expect and what a failure means. Steps 1 to 5 need nothing but the demo board: its microcontroller plays the part of the program memory.

**Status:** the chips are back from manufacture; no result for this design has been recorded yet. The Python steps below pass in simulation against the RTL that was manufactured (`ttgf0p2-tapeout`).

## What you need

- Tiny Tapeout demo board with a TTGF0p2 chip, and a USB cable
- Steps 6 and 7: a **23LC512** SPI RAM (3.3 V) on a breadboard or a blank Pmod, a 10 kΩ resistor and jumper wires
- Useful: a logic analyser on `uio[0]` to `uio[3]` and `uio[7]`

## Read this first

- **The QSPI Pmod cannot run programs on this chip.** The CPU sends a 16-bit address after the `0x03` read command. The flash and the PSRAMs on that Pmod expect 24 bits, so the CPU would read before they answer. Use a memory with 16-bit addresses: a 23LC512, or a microcontroller that behaves like one.
- **Fill the whole 4 KB.** The program counter is 12 bits wide and never stops, so the CPU runs all 4,096 bytes and starts again. Fill the unused part with `0x77` (`CLR CLR`). Random leftover bytes will change the output.
- **`SNZA` and `SNZS` must be in the low half of a byte.** The high-half instruction stays decoded until the next byte arrives, about 130 clocks, so there these two add again on every clock.
- **`RSH` keeps only the low 4 bits.** Shift right before you shift left.
- **SPI timing sets the top speed.** The SPI clock is half the CPU clock, and the chip samples each bit one CPU clock after asking for it: 33 ns at 30 MHz. A 23LC512 may take 25 ns of that, before the delay through the chip's own pins. Start slow.

## Steps

### 1. Select the design

Confirm the factory test counts on the 7-segment display, then open the REPL (the [Commander app](https://commander.tinytapeout.com/) has one) and paste:

```python
from ttboard.mode import RPMode

tt.shuttle.tt_um_spi_cpu_top.enable()              # project 609
tt.mode = RPMode.ASIC_RP_CONTROL                   # the RP2 drives the inputs
tt.clock_project_stop()

CS, MOSI, MISO, SCK = 0, 1, 2, 3                   # uio pins

def reset():
    tt.uio_oe_pico.value = 1 << MISO               # drive MISO, nothing else
    tt.uio_in.value = 0
    tt.reset_project(True)
    for _ in range(4):
        tt.clock_project_once()
    tt.reset_project(False)

reset()
pins = int(tt.uio_out.value)
print("CS =", pins >> CS & 1, "SCK =", pins >> SCK & 1)
assert pins >> CS & 1 == 1 and pins >> SCK & 1 == 0   # the bus is idle in reset
```

**Expect** `CS = 1 SCK = 0`. **If not:** the design is not selected, or it is not coming out of reset.

### 2. Watch the first instruction fetch

`SoftRAM` answers the CPU's reads from Python, one clock at a time.

```python
class SoftRAM:
    def __init__(self, program):
        self.program = program
        self.log = []
        self.n = self.shift = self.last = 0

    def clock(self):
        tt.clock_project_once()
        p = int(tt.uio_out.value)
        sck = p >> SCK & 1
        if p >> CS & 1:                            # not selected
            self.n = self.shift = 0
        elif sck and not self.last:                # SCK rose: take a bit
            if self.n < 24:
                self.shift = self.shift << 1 | (p >> MOSI & 1)
            self.n += 1
            if self.n == 24:
                self.log.append((self.shift >> 16, self.shift & 0xFFFF))
        elif self.last and not sck and self.n >= 24:   # SCK fell: give a bit
            a = self.shift & 0xFFFF
            byte = self.program[a] if a < len(self.program) else 0x77
            tt.uio_in.value = (byte >> (31 - self.n) & 1) << MISO if self.n < 32 else 0
        self.last = sck

def run(program, a, b, clocks):
    tt.ui_in.value = a << 4 | b
    reset()
    ram = SoftRAM(program)
    for _ in range(clocks):
        ram.clock()
    return int(tt.uo_out.value), ram

out, ram = run(b"", 0, 0, 420)
print("(command, address) =", ram.log)
assert ram.log[:4] == [(3, 0), (3, 0), (3, 1), (3, 1)]
```

**Expect** `[(3, 0), (3, 0), (3, 1), (3, 1), ...]`: the read command, then the address. Each byte really is read twice, and the second read is ignored. That is how the taped-out design works, not a fault. **If the list is empty:** look at CS and SCK with a logic analyser while the loop runs.

### 3. Every ALU instruction

```python
LDA_LDB = 0x10                                     # the low half runs first
TESTS = [("ADD", 0x2A, 14), ("SUB", 0x2B, 4), ("AND", 0x2C, 1),
         ("OR", 0x2D, 13), ("XOR", 0x2E, 12), ("INV", 0x2F, 6)]
for name, code, want in TESTS:                     # each is <op> then LDO
    got, ram = run(bytes([LDA_LDB, code]), 9, 5, 560)
    print("A = 9, B = 5,", name, "->", got)
    assert got == want
got, ram = run(bytes([LDA_LDB, 0x2B]), 5, 9, 560)
print("A = 5, B = 9, SUB ->", hex(got))
assert got == 0xFC                                 # -4 in two's complement
```

**Expect** 14, 4, 1, 13, 12, 6 and `0xfc`. **If `SUB` comes out as `0xfc` first and 4 second,** A and B are swapped in your wiring: A is `ui[7:4]`, B is `ui[3:0]`.

### 4. The multiplier

The program the chip was designed around: 4 bits by 4 bits, in software.

```python
MULTIPLY = bytes([0x10, 0x64, 0x68, 0x53, 0x49, 0x66, 0x36,
                  0x55, 0x49, 0x66, 0x66, 0x53, 0x55, 0x29])
for a, b in [(0, 0), (1, 1), (3, 4), (7, 9), (12, 10), (15, 15)]:
    got, ram = run(MULTIPLY, a, b, 2000)
    print(a, "x", b, "=", got)
    assert got == a * b
```

**Expect** six correct products. Each takes about 1,950 clocks. To test all 256 pairs, loop over `range(16)` twice and leave it running.

### 5. Confirm the two programming limits

Shows that the silicon does what the RTL says, so the notes above stay true for anyone writing programs.

```python
flag = [0x10, 0x64]                                # load A and B, shift B right: flag = B[0] = 1
low, ram = run(bytes(flag + [0x27, 0x28]), 9, 5, 900)      # CLR, LDO, SNZA (low half), LDO
high, ram = run(bytes(flag + [0x87, 0x22]), 9, 5, 900)     # CLR, SNZA (high half), LDO
print("SNZA in the low half =", low, " high half =", high)
assert low == 9 and high != 9
```

**Expect** 9 for the low half and a wrong total for the high half.

### 6. A real memory

Take the board out of USB power, then wire the 23LC512: CS (pin 1) to `uio[0]`, SO (2) to `uio[2]`, SI (5) to `uio[1]`, SCK (6) to `uio[3]`, HOLD (7) and VCC (8) to 3.3 V, VSS (4) to GND. Add the 10 kΩ resistor from CS to 3.3 V: it keeps the memory quiet while nothing drives CS. The RAM forgets when power goes, so load it every time.

```python
import time

def load(program):
    tt.clock_project_stop()
    tt.shuttle.disable()                           # the CPU lets go of the SPI pins
    tt.uio_in.value = 1 << CS
    tt.uio_oe_pico.value = 1 << CS | 1 << MOSI | 1 << SCK
    tt.uio_in.value = 0
    image = bytes([0x02, 0, 0]) + program + b"\x77" * (4096 - len(program))
    for byte in image:                             # WRITE, address 0, then the data
        for i in range(7, -1, -1):
            d = (byte >> i & 1) << MOSI
            tt.uio_in.value = d
            tt.uio_in.value = d | 1 << SCK
    tt.uio_in.value = 0
    tt.uio_in.value = 1 << CS
    tt.uio_oe_pico.value = 0                       # hand the pins back
    tt.shuttle.tt_um_spi_cpu_top.enable()

def product(a, b, hz):
    tt.ui_in.value = a << 4 | b
    tt.reset_project(True)
    tt.clock_project_PWM(hz)
    time.sleep_ms(1)
    tt.reset_project(False)
    time.sleep_ms(1 + 2200000 // hz)               # 1,950 clocks to the answer
    return int(tt.uo_out.value)

load(MULTIPLY)
tt.uio_oe_pico.value = 0                           # the memory drives MISO now
for a, b in [(3, 4), (7, 9), (15, 15)]:
    got = product(a, b, 1000000)
    print("1 MHz:", a, "x", b, "=", got)
    assert got == a * b
```

**Expect** correct products at 1 MHz. **If step 4 passed and this fails,** the fault is in the wiring or the load, not the CPU. Read address 0 back with the RP2 first.

### 7. How fast will it go?

```python
for mhz in (2, 5, 10, 15, 20, 25, 30):
    good = sum(product(a, b, mhz * 1000000) == a * b for a, b in [(3, 4), (7, 9), (15, 15)])
    print("clock =", mhz, "MHz:", good, "of 3 correct")
```

**Expect** 3 of 3 at the low end. The layout itself closed timing at 30 MHz with 7.7 ns to spare at the slow corner, but the memory's response time may stop you nearer 20 MHz. The highest passing clock is the most useful number in this plan: write it down.

## Results

Fill this in on the day, one row per board, and open a pull request.

| Date | Board and chip | Who | 1 | 2 | 3 | 4 | 5 | 6 | 7: highest clock | Notes |
|---|---|---|---|---|---|---|---|---|---|---|
| | | | | | | | | | | |
