<!---

This file is used to generate your project datasheet. Please fill in the information below and delete any unused
sections.

You can also include images in this folder and reference them in the markdown. Each image must be less than
512 kb in size, and the combined size of all images must be less than 1 MB.
-->

## How it works

This is a bring-up version of a reprogrammable protocol emulator. It contains
a fixed UART transmitter, used to check the full flow from RTL to GDS. The
programmable engine will replace it.

The transmitter sends one byte at a time at 115200 baud, with 8 data bits, no
parity and 1 stop bit. With a 50 MHz clock, each bit lasts 434 clock cycles.

The `send` input passes through a two-flop synchronizer and a rising-edge
detector, so each rising edge sends one byte. The byte on `ui_in` is loaded
into a shift register along with its start and stop bits, then shifted out on
`uio[0]`, least significant bit first. `busy` stays high until the stop bit
ends. Any `send` edge that arrives while `busy` is high is ignored.

## How to test

1. Set the clock to 50 MHz and reset the design.
2. Connect a 3.3 V serial receiver to `uio[0]`, set to 115200 baud, 8N1.
3. Put a byte on `ui_in[7:0]`, for example `0x41` for the letter "A".
4. Raise `uio[1]` (`send`), keeping `ui_in` steady until `busy` (`uo[0]`)
   goes high.
5. The receiver should show the byte. Wait for `busy` to go low, lower
   `send`, and repeat.

The simulation tests are in the `test` folder. Run them with `make -B`.

## External hardware

A 3.3 V USB-to-serial adapter or a logic analyzer, to see the UART output.
Connect the adapter's RX to `uio[0]`, and connect the grounds together.
