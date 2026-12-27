import random

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import RisingEdge, ReadOnly
from cocotbext.uart import UartSink

CLK_PERIOD_NS = 10                       # 100 mhz board clock
CLK_FREQ_HZ = 100_000_000
BAUD_RATE = 115_200
TICK_PERIOD = CLK_FREQ_HZ // BAUD_RATE  #868 clocks per bit period
FRAME_BITS = 10                         # [start][data x 8][stop]


TEST_BYTES = [0x00, 0xFF, 0x55, 0xA5]


async def apply_reset(dut, cycles=4):
    dut.reset.value = 1
    for _ in range(cycles):
        await RisingEdge(dut.clk)
    dut.reset.value = 0
    await RisingEdge(dut.clk)


async def tick_driver(dut):
    while True:
        dut.tick.value = 0
        for _ in range(TICK_PERIOD - 1):
            await RisingEdge(dut.clk)
        dut.tick.value = 1
        await RisingEdge(dut.clk)


async def send_byte(dut, data):
    dut.tx_data.value = data
    dut.tx_valid.value = 1
    while True:
        await RisingEdge(dut.clk)
        if dut.tx_ready.value == 1:
            break
    dut.tx_valid.value = 0


async def setup_dut(dut):
    cocotb.start_soon(Clock(dut.clk, CLK_PERIOD_NS, unit="ns").start())
    cocotb.start_soon(tick_driver(dut))
    dut.tx_valid.value = 0
    dut.tx_data.value = 0
    await apply_reset(dut)


@cocotb.test()
async def test_idle_after_reset(dut):
    await setup_dut(dut)
    for _ in range(2 * TICK_PERIOD):
        await RisingEdge(dut.clk)
        await ReadOnly()
        assert dut.txd.value == 1, "txd must stay high while idle"
        assert dut.tx_ready.value == 1, "tx_ready must stay high while idle"


@cocotb.test()
async def test_single_byte_decode(dut):
    await setup_dut(dut)
    sink = UartSink(dut.txd, baud=BAUD_RATE, bits=8)

    for byte in TEST_BYTES:
        await send_byte(dut, byte)
        rx = await sink.read(1)
        assert rx[0] == byte, f"expected 0x{byte:02X}, got 0x{rx[0]:02X}"


@cocotb.test()
async def test_bit_timing(dut):

    await setup_dut(dut)
    await send_byte(dut, 0x55) #0101_0101

    #wait for start bit
    while True:
        await RisingEdge(dut.clk)
        await ReadOnly()
        if dut.txd.value == 0:
            break
    #start bit and data bits
    prev_val = 0
    clocks = 0
    widths = []
    while len(widths) < 9:
        await RisingEdge(dut.clk)
        await ReadOnly()
        clocks += 1
        cur_val = int(dut.txd.value)
        if cur_val != prev_val:
            widths.append(clocks)
            clocks = 0
            prev_val = cur_val

    for bit, width in enumerate(widths):
        assert width == TICK_PERIOD, f"bit {bit} width was {width}, expected {TICK_PERIOD}"

    #stop bit
    for c in range(1, TICK_PERIOD):
        await RisingEdge(dut.clk)
        await ReadOnly()
        assert dut.txd.value == 1, f"STOP bit dropped early at clock {c}"


@cocotb.test()
async def test_back_to_back_random(dut):
    await setup_dut(dut)
    sink = UartSink(dut.txd, baud=BAUD_RATE, bits=8)

    rng = random.Random(0)
    data = [rng.randint(0, 255) for _ in range(10)]

    async def drive_stream():
        for byte in data:
            dut.tx_data.value = byte
            dut.tx_valid.value = 1
            while True:
                await RisingEdge(dut.clk)
                if dut.tx_ready.value == 1:
                    break
        dut.tx_valid.value = 0

    cocotb.start_soon(drive_stream())

    while True:
        await RisingEdge(dut.clk)
        await ReadOnly()
        if dut.txd.value == 0:
            break

    frame_len = FRAME_BITS * TICK_PERIOD
    for frame in range(1, len(data)):
        for _ in range(frame_len - 1):
            await RisingEdge(dut.clk)
        await ReadOnly()
        assert dut.txd.value == 1, f"frame {frame - 1} STOP bit missing"

        await RisingEdge(dut.clk)
        await ReadOnly()
        assert dut.txd.value == 0, f"gap detected before frame {frame} START bit"

    rx = [int((await sink.read(1))[0]) for _ in range(len(data))]
    assert rx == data, f"expected {data}, got {rx}"


@cocotb.test()
async def test_new_byte_on_STOP_end(dut):
    await setup_dut(dut)
    sink = UartSink(dut.txd, baud=BAUD_RATE, bits=8)

    first = 0xA5
    second = 0x3C
    third = 0x5A

    await send_byte(dut, first)

    while True:
        await RisingEdge(dut.clk)
        await ReadOnly()
        if dut.txd.value == 0:
            break

    for _ in range(FRAME_BITS * TICK_PERIOD - 1):
        await RisingEdge(dut.clk)

    #second byte on exact end clockedge of STOP
    dut.tx_data.value = second
    dut.tx_valid.value = 1
    await RisingEdge(dut.clk)
    assert dut.tick.value == 1, "expected to hit the exact STOP-end tick"
    assert dut.tx_ready.value == 1, "expected tx_ready == 1 at STOP end"
    dut.tx_valid.value = 0

    for c in range(TICK_PERIOD - 1):
        await RisingEdge(dut.clk)
        await ReadOnly()
        assert dut.txd.value == 1, f"expected idle gap at clock {c}"

    await RisingEdge(dut.clk)
    await ReadOnly()
    assert dut.txd.value == 0, "second byte should start after one 1-bit gap"

    await RisingEdge(dut.clk)
    await send_byte(dut, third)

    rx = [int((await sink.read(1))[0]) for _ in range(3)]
    assert rx == [first, second, third], f"expected {[hex(b) for b in (first, second, third)]}, got {[hex(b) for b in rx]}"
    
