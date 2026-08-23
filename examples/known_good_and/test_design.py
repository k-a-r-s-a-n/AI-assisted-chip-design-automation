import cocotb
from cocotb.triggers import Timer


@cocotb.test()
async def test_and_gate(dut):
    """Independent testbench for a 2-input AND gate (design)."""
    cases = [(0, 0, 0), (0, 1, 0), (1, 0, 0), (1, 1, 1)]
    for a, b, expected in cases:
        dut.a.value = a
        dut.b.value = b
        await Timer(1, units="ns")
        assert int(dut.y.value) == expected, (
            f"a={a} b={b} expected={expected} got={int(dut.y.value)}"
        )