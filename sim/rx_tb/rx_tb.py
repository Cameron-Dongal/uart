import random

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, ReadOnly
from cocotbext.uart import UartSource

CLK_PERIOD_NS = 10
CLK_FREQ_HZ = 100_000_000
BAUD_RATE = 115_200
TICK_PERIOD = CLK_FREQ_HZ // BAUD_RATE
FRAME_BITS = 10

OS_TICK_NUM = CLK_FREQ_HZ
OS_TICK_DEN = BAUD_RATE * 16

TEST_BYTES = [0x00, 0xFF, 0x55, 0xA5]


async def apply_reset(dut, cycles=4):
    dut.reset.value = 1
    for _ in range(cycles):
        await RisingEdge(dut.clk)
    dut.reset.value = 0
    await RisingEdge(dut.clk)


async def os_tick_driver(dut):
    acc = 0
    while True:
        acc += OS_TICK_DEN
        if acc >= OS_TICK_NUM:
            acc -= OS_TICK_NUM
            dut.os_tick.value = 1
            await RisingEdge(dut.clk)
            dut.os_tick.value = 0
        else:
            await RisingEdge(dut.clk)


async def setup_dut(dut):
    cocotb.start_soon(Clock(dut.clk, CLK_PERIOD_NS, unit="ns").start())
    cocotb.start_soon(os_tick_driver(dut))
    dut.rxd.value = 1
    dut.os_tick.value = 0
    await apply_reset(dut)


async def read_bytes(dut, count):
    received = []
    max_cycles = (count + 2) * FRAME_BITS * TICK_PERIOD
    for _ in range(max_cycles):
        await RisingEdge(dut.clk)
        await ReadOnly()
        assert dut.framing_error.value == 0, "unexpected framing_error"
        if dut.rx_valid.value == 1:
            received.append(int(dut.rx_data.value))
            if len(received) == count:
                await RisingEdge(dut.clk)
                return received
    raise AssertionError(f"timed out waiting for {count} bytes, got {received}")


async def drive_bit(dut, value):
    dut.rxd.value = value
    for _ in range(TICK_PERIOD):
        await RisingEdge(dut.clk)


@cocotb.test()
async def test_idle_after_reset(dut):
    await setup_dut(dut)
    for _ in range(2 * TICK_PERIOD):
        await RisingEdge(dut.clk)
        await ReadOnly()
        assert dut.rx_valid.value == 0, "rx_valid must stay low while idle"
        assert dut.framing_error.value == 0, "framing_error must stay low while idle"


@cocotb.test()
async def test_rx_decode(dut):
    await setup_dut(dut)
    source = UartSource(dut.rxd, baud=BAUD_RATE, bits=8)

    for byte in TEST_BYTES:
        await source.write([byte])
        rx = await read_bytes(dut, 1)
        assert rx == [byte], f"expected 0x{byte:02X}, got 0x{rx[0]:02X}"

    rng = random.Random(0)
    data = [rng.randint(0, 255) for _ in range(10)]
    await source.write(data)
    rx = await read_bytes(dut, len(data))
    assert rx == data, f"expected {data}, got {rx}"


@cocotb.test()
async def test_baud_offset(dut):
    await setup_dut(dut)
    rng = random.Random(1)
    data = [rng.randint(0, 255) for _ in range(10)]

    for factor in (1.02, 0.98):
        await apply_reset(dut)
        baud = int(BAUD_RATE * factor)
        source = UartSource(dut.rxd, baud=baud, bits=8)
        await source.write(data)
        rx = await read_bytes(dut, len(data))
        await source.wait()
        assert rx == data, f"baud {baud}: expected {data}, got {rx}"


@cocotb.test()
async def test_glitch_rejection(dut):
    await setup_dut(dut)

    #short low pulse (<.5 bit long)
    dut.rxd.value = 0
    for _ in range(100):
        await RisingEdge(dut.clk)
    dut.rxd.value = 1

    for _ in range(2 * TICK_PERIOD):
        await RisingEdge(dut.clk)
        await ReadOnly()
        assert dut.rx_valid.value == 0, "glitch must not emit a byte"
        assert dut.framing_error.value == 0, "glitch must not flag a framing error"


@cocotb.test()
async def test_framing_error(dut):
    await setup_dut(dut)

    async def send_bad_frame():
        await drive_bit(dut, 0)
        for i in range(8):
            await drive_bit(dut, (0xA5 >> i) & 1)
        await drive_bit(dut, 0)
        await drive_bit(dut, 1)

    cocotb.start_soon(send_bad_frame())

    saw_error = False
    for _ in range(2 * FRAME_BITS * TICK_PERIOD):
        await RisingEdge(dut.clk)
        await ReadOnly()
        assert dut.rx_valid.value == 0, "bad-stop frame must not emit a byte"
        if dut.framing_error.value == 1:
            saw_error = True
            break

    assert saw_error, "expected framing_error pulse"
