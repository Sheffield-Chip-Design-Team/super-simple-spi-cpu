# Tests

[cocotb](https://docs.cocotb.org/en/stable/) tests, run with Icarus Verilog 12 or earlier (version 13 rejects a parameter used above its declaration).

| Test | Checks |
|---|---|
| `test_multiplication_rom` | Ten random multiplications, run from a model SPI RAM |
| `test_spi_activity` | Chip select, clock and data all move |
| `test_midrun_reset` | A reset in the middle of a program recovers cleanly |
| `test_uio_mapping` | The direction of the bidirectional pins |

A test of all 256 multiplications is in `test.py`, commented out because it is slow. `test_alu.py` and `test_instr_decoder.py` are unit tests that `make` does not run.

```sh
pip install -r requirements.txt
make -B
```

The waveform is written to `tb.fst`. Open it with `gtkwave tb.fst tb.gtkw`, or with [Surfer](https://surfer-project.org).

To test the finished layout instead of the RTL, harden the project, copy its gate-level netlist here as `gate_level_netlist.v`, and run `make -B GATES=yes`. The `gds` workflow does this automatically.
