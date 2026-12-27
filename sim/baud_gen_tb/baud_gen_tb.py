#run 100mhz clock, apply reset, assert every tick is within 1 cycle of expected
import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, ReadOnly

CLK_FREQ_HZ = 100_000_000  
BAUD_RATE = 115_200       
NUM_TICKS = 1600      

EXPECTED_PERIOD = CLK_FREQ_HZ // BAUD_RATE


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

    tick_cycles = []
    cycle = 0

    max_cycles = 2 * NUM_TICKS * EXPECTED_PERIOD
    while len(tick_cycles) < NUM_TICKS:
        await RisingEdge(dut.clk)
        await ReadOnly()
        if dut.baud.value == 1:
            tick_cycles.append(cycle)
        cycle += 1
        assert cycle <= max_cycles, f"only {len(tick_cycles)} ticks seen in {cycle} cycles, expected one every ~{EXPECTED_PERIOD} clocks"
        


    periods = [b - a for a, b in zip(tick_cycles, tick_cycles[1:])]
    avg_period = sum(periods) / len(periods)

    #check jitter for each individual tick
    for p in periods:
        assert abs(p - EXPECTED_PERIOD) <= 1, f"tick interval of {p} clocks deviates by more than 1 clock from expected {EXPECTED_PERIOD}"
        

    #check average tick deviation
    assert abs(avg_period - EXPECTED_PERIOD) <= 0.5, f"average tick period {avg_period:.3f} clocks is more than 0.5 clocks away from expected {EXPECTED_PERIOD}"
