#run 100mhz clock, apply reset, assert every tick is within 1 cycle of expected
import math
import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, ReadOnly

CLK_FREQ_HZ = 100_000_000
BAUD_RATE = 115_200
NUM_TICKS = 1600


async def apply_reset(dut, cycles=4):
    dut.reset.value = 1
    for i in range(cycles):
        await RisingEdge(dut.clk)
    dut.reset.value = 0
    await RisingEdge(dut.clk)


@cocotb.test()
async def test_baud_tick_period(dut):

    clock = Clock(dut.clk, 10, unit="ns")
    cocotb.start_soon(clock.start())

    await apply_reset(dut)

    baud_rate = int(dut.BAUD_RATE.value) if hasattr(dut, "BAUD_RATE") else BAUD_RATE
    expected_period = CLK_FREQ_HZ / baud_rate

    tick_cycles = []
    cycle = 0

    max_cycles = math.ceil(2 * NUM_TICKS * expected_period)
    while len(tick_cycles) < NUM_TICKS:
        await RisingEdge(dut.clk)
        await ReadOnly()
        if dut.baud.value == 1:
            tick_cycles.append(cycle)
        cycle += 1
        assert cycle <= max_cycles, (
            f"only {len(tick_cycles)} ticks seen in {cycle} cycles, "
            f"expected one every ~{expected_period:.3f} clocks"
        )

    periods = [b - a for a, b in zip(tick_cycles, tick_cycles[1:])]
    avg_period = sum(periods) / len(periods)

    # check jitter for each individual tick (within 1 cycle of ideal period)
    for p in periods:
        assert abs(p - expected_period) <= 1.0, (
            f"tick interval of {p} clocks deviates by more than 1 clock "
            f"from expected {expected_period:.3f}"
        )

    # check average tick deviation
    assert abs(avg_period - expected_period) <= 0.05, (
        f"average tick period {avg_period:.4f} clocks is more than 0.05 clocks "
        f"away from expected {expected_period:.4f}"
    )
