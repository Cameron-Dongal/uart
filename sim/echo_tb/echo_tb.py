import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge
from cocotbext.uart import UartSource, UartSink
import random

CLK_PERIOD_NS = 10
BAUD_RATE = 115_200
NUM_BYTES = 4
TEST_BYTES = [random.randint(0,0xFF) for _ in range(NUM_BYTES)]


@cocotb.test()
async def test_echo(dut):
    
    cocotb.start_soon(Clock(dut.clk, CLK_PERIOD_NS, unit="ns").start())
    dut.rxd.value = 1
    dut.reset.value = 1
    for _ in range(4):
        await RisingEdge(dut.clk)
    dut.reset.value = 0

    source = UartSource(dut.rxd, baud=BAUD_RATE, bits=8)
    sink = UartSink(dut.txd, baud=BAUD_RATE, bits=8)

    await source.write(TEST_BYTES)
    rx = [int((await sink.read(1))[0]) for _ in TEST_BYTES]
    assert rx == TEST_BYTES, f"expected {TEST_BYTES}, got {rx}"
    dut._log.info(f"TEST_BYTES are: {[hex(b) for b in TEST_BYTES]}")
    dut._log.info(f"recieved bytes: {[hex(b) for b in rx]}")
    assert dut.led_data.value == TEST_BYTES[-1]
    assert dut.led_overflow.value == 0
    assert dut.led_framing_error.value == 0
