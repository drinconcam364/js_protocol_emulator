# SPDX-FileCopyrightText: © 2026 Danilo Rincon Camacho
# SPDX-License-Identifier: Apache-2.0
"""SRAM bring-up tests. They use only the chip's pins, so they also run on gates.

ui_in[7:6]: 00 read, 01 set address, 10 set low byte, 11 set high byte and write
ui_in[0]:   which half of the read word is on uo_out (0 low, 1 high)
"""
import random

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge

READ, ADDR, LOW, WRITE = range(4)


async def command(dut, cmd, value=0):
    """Hold one command across one rising edge. Pins change on falling edges."""
    dut.ui_in.value = cmd << 6
    dut.uio_in.value = value
    await FallingEdge(dut.clk)


async def start(dut):
    cocotb.start_soon(Clock(dut.clk, 20, unit="ns").start())
    dut.ena.value = 1
    dut.ui_in.value = 0
    dut.uio_in.value = 0
    dut.rst_n.value = 0
    for _ in range(5):
        await FallingEdge(dut.clk)
    dut.rst_n.value = 1


async def write_word(dut, addr, word):
    await command(dut, ADDR, addr)
    await command(dut, LOW, word & 0xFF)
    await command(dut, WRITE, word >> 8)


async def output_word(dut):
    """Read both halves of uo_out. Sends two read commands."""
    await command(dut, READ)
    low = dut.uo_out.value.to_unsigned()
    dut.ui_in.value = READ << 6 | 1
    await FallingEdge(dut.clk)
    return dut.uo_out.value.to_unsigned() << 8 | low


async def read_word(dut, addr):
    await command(dut, ADDR, addr)
    await command(dut, READ)          # this edge sets en; the next edge reads
    return await output_word(dut)


@cocotb.test()
async def test_all_addresses(dut):
    """A different word at every address catches stuck or swapped address bits."""
    await start(dut)
    words = random.Random(1).sample(range(0x10000), 256)
    for addr, word in enumerate(words):
        await write_word(dut, addr, word)
    for addr, word in enumerate(words):
        got = await read_word(dut, addr)
        assert got == word, f"address {addr:#04x}: read {got:#06x}, expected {word:#06x}"


@cocotb.test()
async def test_data_bits(dut):
    """Walk a single 1, then a single 0, through all 16 data bits."""
    await start(dut)
    for i in range(16):
        for word in (1 << i, 0xFFFF ^ 1 << i):
            await write_word(dut, 0x5A, word)
            got = await read_word(dut, 0x5A)
            assert got == word, f"read {got:#06x}, expected {word:#06x}"


@cocotb.test()
async def test_output_holds_during_write(dut):
    await start(dut)
    await write_word(dut, 0x10, 0x1234)
    assert await read_word(dut, 0x10) == 0x1234
    await write_word(dut, 0x20, 0xABCD)
    await command(dut, ADDR, 0x20)    # the write reaches the SRAM on this edge
    assert dut.uo_out.value.to_unsigned() == 0x34
    assert await read_word(dut, 0x20) == 0xABCD


@cocotb.test()
async def test_no_write_during_reset(dut):
    await start(dut)
    await write_word(dut, 0x00, 0x0123)
    await write_word(dut, 0xAA, 0x5678)
    dut.rst_n.value = 0
    await write_word(dut, 0xAA, 0xFFFF)
    await command(dut, READ)
    dut.rst_n.value = 1
    assert await read_word(dut, 0xAA) == 0x5678
    assert await read_word(dut, 0x00) == 0x0123


@cocotb.test()
async def test_uio_pins_are_inputs(dut):
    await start(dut)
    await FallingEdge(dut.clk)
    assert dut.uio_oe.value.to_unsigned() == 0
