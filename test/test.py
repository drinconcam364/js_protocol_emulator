# SPDX-License-Identifier: Apache-2.0
"""Bring-up tests for the fixed UART transmitter. Top-level pins only, so the
same file also runs on the gate-level netlist.

Pins: ui_in = byte, uio_in[1] = send (rising edge), uio[0] = TX, uo_out[0] = busy
"""
import random

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import ClockCycles, FallingEdge

CLK_NS = 20              # 50 MHz, matches clock_hz in info.yaml
BIT = 434                # 50e6 / 115200 = 434.03
TX, SEND = 0, 1          # uio bit numbers
FRAME = 10 * BIT


def bit(sig, n):
    """One bit of a bus. Fails loudly on X or Z."""
    ch = str(sig.value)[::-1][n]
    assert ch in "01", f"{sig._name}[{n}] is {ch}"
    return int(ch)


async def reset(dut):
    cocotb.start_soon(Clock(dut.clk, CLK_NS, unit="ns").start())
    dut.ena.value = 1
    dut.ui_in.value = 0
    dut.uio_in.value = 0
    dut.rst_n.value = 0
    await ClockCycles(dut.clk, 10)
    await FallingEdge(dut.clk)      # drive and sample mid-cycle, away from the active edge
    assert bit(dut.uio_oe, TX) == 0, "TX must be an input during reset (spec property 6)"
    dut.rst_n.value = 1
    await ClockCycles(dut.clk, 5, rising=False)
    assert bit(dut.uio_out, TX) == 1, "TX must idle high"
    assert bit(dut.uio_oe, TX) == 1, "TX must be driven once out of reset"
    assert bit(dut.uo_out, 0) == 0, "must not be busy after reset"


async def send(dut, byte):
    dut.ui_in.value = byte
    dut.uio_in.value = 1 << SEND
    await ClockCycles(dut.clk, 4, rising=False)
    dut.uio_in.value = 0


async def receive(dut, timeout=20):
    """Check every clock of one frame and return the byte."""
    for _ in range(timeout):
        if bit(dut.uio_out, TX) == 0:
            break
        await FallingEdge(dut.clk)
    else:
        assert False, "no start bit"
    levels = []
    for n in range(10):
        first = bit(dut.uio_out, TX)
        for k in range(BIT):
            assert bit(dut.uio_out, TX) == first, f"bit {n} changed after {k} clocks, want {BIT}"
            if n * BIT + k < FRAME - 1:      # busy covers the whole stop bit
                assert bit(dut.uo_out, 0) == 1, f"busy dropped during bit {n}"
            await FallingEdge(dut.clk)
        levels.append(first)
    assert levels[0] == 0, "start bit must be 0"
    assert levels[9] == 1, "stop bit must be 1"
    return sum(b << i for i, b in enumerate(levels[1:9]))    # LSB first


async def transfer(dut, byte):
    """Listen first, then send, so the start edge is never missed."""
    rx = cocotb.start_soon(receive(dut))
    await send(dut, byte)
    return await rx


async def wait_idle(dut):
    for _ in range(FRAME + 50):
        if bit(dut.uo_out, 0) == 0:
            return
        await FallingEdge(dut.clk)
    assert False, "busy never cleared"


@cocotb.test()
async def test_idle(dut):
    """The line stays high and not busy when nothing is sent."""
    await reset(dut)
    for _ in range(3 * BIT):
        assert bit(dut.uio_out, TX) == 1
        assert bit(dut.uo_out, 0) == 0, "went busy while idle"
        await FallingEdge(dut.clk)


@cocotb.test()
async def test_bytes(dut):
    """Fixed corner cases, then random bytes. Every bit is exactly BIT clocks."""
    await reset(dut)
    rng = random.Random(1)
    for byte in [0x00, 0xFF, 0x55, 0xAA, 0x01, 0x80] + [rng.randrange(256) for _ in range(6)]:
        got = await transfer(dut, byte)
        assert got == byte, f"sent {byte:#04x}, got {got:#04x}"
        await wait_idle(dut)


@cocotb.test()
async def test_data_is_latched(dut):
    """Changing ui_in or pulsing send mid-frame must not disturb the frame."""
    await reset(dut)
    rx = cocotb.start_soon(receive(dut))
    await send(dut, 0xA5)
    await ClockCycles(dut.clk, 3 * BIT, rising=False)
    await send(dut, 0x5A)
    assert await rx == 0xA5
    await wait_idle(dut)
    for _ in range(2 * BIT):
        assert bit(dut.uio_out, TX) == 1, "a send during busy must be dropped"
        await FallingEdge(dut.clk)


@cocotb.test()
async def test_reset_mid_frame(dut):
    """Reset in the middle of a frame returns to idle, and the next byte is clean."""
    await reset(dut)
    await send(dut, 0x00)
    await ClockCycles(dut.clk, 4 * BIT + 7, rising=False)
    dut.rst_n.value = 0
    await ClockCycles(dut.clk, 3, rising=False)
    dut.rst_n.value = 1
    await ClockCycles(dut.clk, 5, rising=False)
    assert bit(dut.uio_out, TX) == 1 and bit(dut.uo_out, 0) == 0
    assert await transfer(dut, 0xC3) == 0xC3


@cocotb.test()
async def test_send_held_high(dut):
    """Holding send high sends one byte, not a stream."""
    await reset(dut)
    rx = cocotb.start_soon(receive(dut))
    dut.ui_in.value = 0x3C
    dut.uio_in.value = 1 << SEND
    assert await rx == 0x3C
    for _ in range(2 * BIT):
        assert bit(dut.uio_out, TX) == 1, "send is edge-triggered"
        await FallingEdge(dut.clk)
